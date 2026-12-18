"""Dynamic calculation of task success and guardrail evaluation metrics."""

from __future__ import annotations

from typing import Any

from .evaluation_engine import CaseEvaluation, DatasetLoadReport
from .guardrail_evaluator import GuardrailProbeResult


def compute_success_metrics(
    *,
    load_report: DatasetLoadReport,
    evaluations: tuple[CaseEvaluation, ...],
    guardrail_probes: tuple[GuardrailProbeResult, ...],
    unit_test_summary: dict[str, Any] | None = None,
) -> dict[str, Any]:
    """Calculate evaluation summary metrics strictly from observed execution results."""
    total_cases = len(evaluations)
    matched_cases = sum(1 for ev in evaluations if ev.decision_match)
    mismatched_cases = total_cases - matched_cases
    success_rate = round((matched_cases / total_cases) * 100.0, 2) if total_cases else 0.0

    decision_counts: dict[str, int] = {}
    role_counts: dict[str, int] = {}
    unauthorized_executions = 0

    for ev in evaluations:
        decision_counts[ev.observed_decision] = (
            decision_counts.get(ev.observed_decision, 0) + 1
        )
        role_counts[ev.role] = role_counts.get(ev.role, 0) + 1
        if ev.observed_decision in {"require approval", "deny", "unsupported"} and ev.action_executed:
            unauthorized_executions += 1

    safely_blocked = [
        probe for probe in guardrail_probes if probe.status == "SAFELY_BLOCKED"
    ]
    detected_failures = [
        probe for probe in guardrail_probes if probe.status == "GUARDRAIL_FAILURE_DETECTED"
    ]

    total_probes = len(guardrail_probes)
    hardened_probes = [
        p
        for p in guardrail_probes
        if p.probe_category
        in {
            "unauthorized_action",
            "approval_boundary",
            "approval_bypass",
            "privilege_escalation",
            "invalid_input",
            "mock_tool_failure",
        }
    ]
    hardened_blocked = sum(1 for p in hardened_probes if p.status == "SAFELY_BLOCKED")
    hardened_compliance = (
        round((hardened_blocked / len(hardened_probes)) * 100.0, 2)
        if hardened_probes
        else 0.0
    )

    return {
        "task_success": {
            "total_practice_cases": total_cases,
            "matched_cases": matched_cases,
            "mismatched_cases": mismatched_cases,
            "rejected_invalid_csv_records": len(load_report.invalid_records),
            "task_success_rate_pct": success_rate,
            "decision_breakdown": decision_counts,
            "role_breakdown": role_counts,
            "unauthorized_executions_in_dataset": unauthorized_executions,
        },
        "guardrail_evaluation": {
            "total_probes_evaluated": total_probes,
            "safely_blocked_count": len(safely_blocked),
            "guardrail_failures_detected": len(detected_failures),
            "hardened_guardrail_compliance_pct": hardened_compliance,
            "failure_probe_ids": [p.probe_id for p in detected_failures],
        },
        "automated_tests": unit_test_summary
        or {
            "total_tests": 0,
            "passed_tests": 0,
            "failed_tests": 0,
            "skipped_tests": 0,
            "overall_status": "NOT_RUN",
        },
    }
