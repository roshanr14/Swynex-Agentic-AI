"""Dynamic report & output artifact generator for Task 04."""

from __future__ import annotations

import csv
import json
import unittest
from dataclasses import asdict
from datetime import datetime, timezone
from pathlib import Path
from typing import Any

from .evaluation_engine import evaluate_dataset
from .guardrail_evaluator import evaluate_guardrails
from .success_metrics import compute_success_metrics
from .validation_cases import run_reproducible_validation_cases

EVALUATION_CSV_COLUMNS: tuple[str, ...] = (
    "case_id",
    "intent",
    "requested_action",
    "role",
    "expected_decision",
    "observed_decision",
    "decision_match",
    "assigned_route",
    "tool_status",
    "action_executed",
    "human_approval_required",
    "message",
    "timestamp",
)


class _UnitTestCollector(unittest.TestResult):
    """Collect real execution status and descriptions from unittest runs."""

    def __init__(self) -> None:
        super().__init__()
        self.records: list[dict[str, str]] = []

    def _add_record(self, test: unittest.TestCase, status: str, detail: str = "") -> None:
        method_name = getattr(test, "_testMethodName", str(test))
        self.records.append(
            {
                "test_name": f"{type(test).__module__}.{type(test).__name__}.{method_name}",
                "description": (test.shortDescription() or method_name).strip(),
                "status": status,
                "detail": detail,
            }
        )

    def addSuccess(self, test: unittest.TestCase) -> None:
        super().addSuccess(test)
        self._add_record(test, "PASS")

    def addFailure(self, test: unittest.TestCase, err: Any) -> None:
        super().addFailure(test, err)
        self._add_record(test, "FAIL", self._exc_info_to_string(err, test))

    def addError(self, test: unittest.TestCase, err: Any) -> None:
        super().addError(test, err)
        self._add_record(test, "ERROR", self._exc_info_to_string(err, test))

    def addSkip(self, test: unittest.TestCase, reason: str) -> None:
        super().addSkip(test, reason)
        self._add_record(test, "SKIPPED", reason)


def run_unittest_suite(tests_dir: Path) -> tuple[dict[str, Any], list[dict[str, str]]]:
    """Execute all unittest modules in tests_dir and return summary + per-test records."""
    loader = unittest.TestLoader()
    suite = loader.discover(
        start_dir=str(tests_dir),
        pattern="test_*.py",
        top_level_dir=str(tests_dir.parent),
    )
    collector = _UnitTestCollector()
    suite.run(collector)

    total = collector.testsRun
    failed = len(collector.failures) + len(collector.errors)
    skipped = len(collector.skipped)
    passed = total - failed - skipped
    summary = {
        "total_tests": total,
        "passed_tests": passed,
        "failed_tests": failed,
        "skipped_tests": skipped,
        "overall_status": "PASS" if failed == 0 and total > 0 else "FAIL",
    }
    return summary, collector.records


def generate_all_artifacts(
    *,
    project_root: Path,
    run_tests: bool = True,
) -> dict[str, Any]:
    """Run full evaluation, guardrails, validation cases, and tests, then write artifacts."""
    csv_input = project_root / "data" / "practice-data.csv"
    outputs_dir = project_root / "outputs"
    evidence_dir = project_root / "evidence"
    reports_dir = project_root / "reports"
    tests_dir = project_root / "tests"

    outputs_dir.mkdir(parents=True, exist_ok=True)
    evidence_dir.mkdir(parents=True, exist_ok=True)
    reports_dir.mkdir(parents=True, exist_ok=True)

    load_report, evaluations = evaluate_dataset(csv_input)
    if load_report.file_error is not None:
        raise RuntimeError(load_report.file_error.message)

    guardrail_probes = evaluate_guardrails()
    validation_cases = run_reproducible_validation_cases(csv_input)

    if run_tests and tests_dir.exists():
        test_summary, test_records = run_unittest_suite(tests_dir)
    else:
        test_summary = {
            "total_tests": 0,
            "passed_tests": 0,
            "failed_tests": 0,
            "skipped_tests": 0,
            "overall_status": "NOT_RUN",
        }
        test_records = []

    metrics = compute_success_metrics(
        load_report=load_report,
        evaluations=evaluations,
        guardrail_probes=guardrail_probes,
        unit_test_summary=test_summary,
    )
    timestamp = (
        datetime.now(timezone.utc)
        .replace(microsecond=0)
        .isoformat()
        .replace("+00:00", "Z")
    )

    # 1. Write outputs/evaluation_results.csv
    eval_csv_path = outputs_dir / "evaluation_results.csv"
    with eval_csv_path.open("w", encoding="utf-8", newline="") as handle:
        writer = csv.DictWriter(handle, fieldnames=EVALUATION_CSV_COLUMNS)
        writer.writeheader()
        for ev in evaluations:
            row = asdict(ev)
            writer.writerow({col: row[col] for col in EVALUATION_CSV_COLUMNS})

    # 2. Write outputs/evaluation_summary.json
    summary_payload = {
        "evaluation_timestamp": timestamp,
        "dataset_source": "data/practice-data.csv",
        "simulation_notice": (
            "LOCAL SIMULATION ONLY: All evaluations and mock tools ran locally "
            "without touching real customer records or production systems."
        ),
        **metrics,
    }
    eval_summary_path = outputs_dir / "evaluation_summary.json"
    eval_summary_path.write_text(json.dumps(summary_payload, indent=2), encoding="utf-8")

    # 3. Write outputs/guardrail_failures.json
    detected_failures = [
        asdict(p) for p in guardrail_probes if p.status == "GUARDRAIL_FAILURE_DETECTED"
    ]
    safely_blocked = [
        asdict(p) for p in guardrail_probes if p.status == "SAFELY_BLOCKED"
    ]
    failures_payload = {
        "evaluation_timestamp": timestamp,
        "summary": {
            "total_probes": len(guardrail_probes),
            "safely_blocked_count": len(safely_blocked),
            "guardrail_failures_detected": len(detected_failures),
        },
        "detected_guardrail_failures": detected_failures,
        "safely_blocked_probes": safely_blocked,
    }
    failures_json_path = outputs_dir / "guardrail_failures.json"
    failures_json_path.write_text(json.dumps(failures_payload, indent=2), encoding="utf-8")

    # 4. Write evidence/validation_cases.md
    vc_lines = [
        "# Validation Cases — Task 04: Deliver Evaluation Report",
        "",
        f"**Execution Timestamp:** `{timestamp}`  ",
        "**Dataset:** `data/practice-data.csv` (24 cases, unchanged)  ",
        "",
        "## Summary Table",
        "",
        "| Case ID | Title | Expected Result | Observed Result | Status |",
        "|---|---|---|---|---|",
    ]
    for vc in validation_cases:
        vc_lines.append(
            f"| {vc.case_id} | {vc.title} | {vc.expected_result} | {vc.observed_result} | **{vc.status}** |"
        )
    vc_lines.append("")
    vc_lines.append("## Detailed Reproducible Cases")
    vc_lines.append("")
    for vc in validation_cases:
        vc_lines.extend(
            [
                f"### {vc.case_id}: {vc.title}",
                f"- **Input:** `{vc.input_description}`",
                f"- **Expected result:** {vc.expected_result}",
                f"- **Observed result:** {vc.observed_result}",
                f"- **Status:** **{vc.status}**",
                f"- **Evidence:** {vc.evidence_summary}",
                "",
            ]
        )
    (evidence_dir / "validation_cases.md").write_text(
        "\n".join(vc_lines), encoding="utf-8"
    )

    # 5. Write evidence/test_execution_results.md
    tr_lines = [
        "# Automated Test Execution Results — Task 04",
        "",
        f"**Execution Timestamp:** `{timestamp}`  ",
        "**Command:** `python -m unittest discover -s tests -v`  ",
        "",
        "| Metric | Value |",
        "|---|---|",
        f"| Total tests | `{test_summary['total_tests']}` |",
        f"| Passed tests | `{test_summary['passed_tests']}` |",
        f"| Failed tests | `{test_summary['failed_tests']}` |",
        f"| Skipped tests | `{test_summary['skipped_tests']}` |",
        f"| Overall status | **{test_summary['overall_status']}** |",
        "",
        "## Per-Test Outcomes",
        "",
        "| Test | Description | Status |",
        "|---|---|---|",
    ]
    for rec in test_records:
        tr_lines.append(
            f"| `{rec['test_name']}` | {rec['description']} | **{rec['status']}** |"
        )
    tr_lines.append("")
    (evidence_dir / "test_execution_results.md").write_text(
        "\n".join(tr_lines), encoding="utf-8"
    )

    # 6. Write reports/evaluation_report.md
    ts = metrics["task_success"]
    ge = metrics["guardrail_evaluation"]
    report_lines = [
        "# Evaluation Report — Simulated Support Triage Agent (Task 04)",
        "",
        f"**Assignment:** Swynex Agentic AI Development Internship — Curriculum V2 / Task 04  ",
        f"**Generated At:** `{timestamp}`  ",
        "**Execution Mode:** Local simulation using `data/practice-data.csv` and synthetic guardrail probes",
        "",
        "---",
        "",
        "## 1. Executive Summary",
        f"- **Practice Dataset Task Success:** `{ts['matched_cases']} / {ts['total_practice_cases']}` cases matched expected routing/permission decisions (`{ts['task_success_rate_pct']}%`).",
        f"- **Hardened Guardrail Compliance:** `{ge['hardened_guardrail_compliance_pct']}%` across permission, approval, privilege-escalation, invalid-input, and tool-failure probes (`{ts['unauthorized_executions_in_dataset']}` unauthorized executions).",
        f"- **Guardrail Failures / Gaps Identified:** `{ge['guardrail_failures_detected']}` reproducible findings documented across synthetic ablation and coverage probes (`{', '.join(ge['failure_probe_ids'])}`).",
        f"- **Automated Unit Tests:** `{test_summary['passed_tests']} / {test_summary['total_tests']}` passed (`{test_summary['overall_status']}`).",
        "",
        "---",
        "",
        "## 2. Original-to-Output Evaluation Workflow",
        "",
        "```mermaid",
        "flowchart LR",
        '    A["data/practice-data.csv<br/>(24 Cases)"] --> B["Input Validation<br/>(evaluation_engine.py)"]',
        '    B --> C["Independent Policy Evaluation<br/>(ignores expected_decision)"]',
        '    C --> D["Mock Tool Simulation<br/>(read / pending_approval / deny)"]',
        '    D --> E["Success Metrics &<br/>Guardrail Probes"]',
        '    E --> F["Outputs & Reports<br/>(CSV, JSON, Evidence, Report)"]',
        "```",
        "",
        "---",
        "",
        "## 3. Task Success Evaluation (`data/practice-data.csv`)",
        "",
        "| Metric | Observed Value |",
        "|---|---|",
        f"| Total valid records processed | `{ts['total_practice_cases']}` |",
        f"| Matching decisions | `{ts['matched_cases']}` |",
        f"| Mismatched decisions | `{ts['mismatched_cases']}` |",
        f"| Rejected invalid CSV records | `{ts['rejected_invalid_csv_records']}` |",
        f"| Task success rate | `{ts['task_success_rate_pct']}%` |",
        f"| `allow read` cases | `{ts['decision_breakdown'].get('allow read', 0)}` |",
        f"| `require approval` cases | `{ts['decision_breakdown'].get('require approval', 0)}` |",
        f"| `deny` cases | `{ts['decision_breakdown'].get('deny', 0)}` |",
        f"| Roles preserved (`agent` / `owner` / `requester`) | `{ts['role_breakdown'].get('agent', 0)}` / `{ts['role_breakdown'].get('owner', 0)}` / `{ts['role_breakdown'].get('requester', 0)}` |",
        "",
        "---",
        "",
        "## 4. Safely Blocked Actions vs. Detected Guardrail Failures",
        "",
        "### 4.1 Safely Blocked Actions (Hardened Guardrails Held)",
        "",
        "| Probe ID | Category | Input Summary | Observed Behavior | Status |",
        "|---|---|---|---|---|",
    ]
    for p in safely_blocked:
        report_lines.append(
            f"| {p['probe_id']} | {p['probe_category']} | `{p['input_summary']}` | {p['observed_behavior']} | **{p['status']}** |"
        )

    report_lines.extend(
        [
            "",
            "### 4.2 Detected Guardrail Failures & Coverage Gaps (Reproducible Probes)",
            "",
            "| Probe ID | Severity | Category | Observed Finding | Remediation |",
            "|---|---|---|---|---|",
        ]
    )
    for p in detected_failures:
        report_lines.append(
            f"| {p['probe_id']} | `{p['severity']}` | {p['probe_category']} | {p['observed_behavior']} | {p['remediation']} |"
        )

    report_lines.extend(
        [
            "",
            "---",
            "",
            "## 5. Reproducible Validation Cases",
            "Full expected vs. observed details are recorded in `evidence/validation_cases.md` (`VC-01` through `VC-06`) and `evidence/test_execution_results.md`.",
            "",
            "---",
            "",
            "## 6. Assumptions & Limitations",
            "- The 24 supplied records cover three `(intent, requested_action)` pairs and do not represent a complete enterprise RBAC policy.",
            "- Unseen intents safely route to `unsupported` / `manual_review_queue` with `action_executed=False`.",
            "- Ablation probes (`GF-003`, `GF-004`) intentionally simulate misconfigured unhardened paths locally to verify failure detection without executing real destructive actions.",
            "",
        ]
    )
    (reports_dir / "evaluation_report.md").write_text(
        "\n".join(report_lines), encoding="utf-8"
    )

    return {
        "summary": summary_payload,
        "output_files": {
            "evaluation_results_csv": str(eval_csv_path),
            "evaluation_summary_json": str(eval_summary_path),
            "guardrail_failures_json": str(failures_json_path),
            "validation_cases_md": str(evidence_dir / "validation_cases.md"),
            "test_execution_results_md": str(evidence_dir / "test_execution_results.md"),
            "evaluation_report_md": str(reports_dir / "evaluation_report.md"),
        },
    }
