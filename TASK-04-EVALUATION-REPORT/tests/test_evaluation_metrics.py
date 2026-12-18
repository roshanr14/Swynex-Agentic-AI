"""Automated tests verifying dynamic evaluation metrics and artifact generation."""

from __future__ import annotations

import csv
import json
import shutil
import sys
import tempfile
import unittest
from pathlib import Path

PROJECT_ROOT = Path(__file__).resolve().parent.parent
if str(PROJECT_ROOT) not in sys.path:
    sys.path.insert(0, str(PROJECT_ROOT))

from src.evaluation_engine import CaseEvaluation, DatasetLoadReport, evaluate_dataset
from src.guardrail_evaluator import evaluate_guardrails
from src.report_generator import generate_all_artifacts
from src.success_metrics import compute_success_metrics

DATA_CSV = PROJECT_ROOT / "data" / "practice-data.csv"


class TestEvaluationMetrics(unittest.TestCase):
    """Verify metrics are calculated dynamically from actual execution results."""

    def test_metrics_calculated_dynamically_on_real_and_synthetic_mismatches(self) -> None:
        """Verify success rate reflects actual mismatches rather than hardcoded 100%."""
        load_report, evaluations = evaluate_dataset(DATA_CSV)
        probes = evaluate_guardrails()
        real_metrics = compute_success_metrics(
            load_report=load_report,
            evaluations=evaluations,
            guardrail_probes=probes,
        )
        self.assertEqual(real_metrics["task_success"]["total_practice_cases"], 24)
        self.assertEqual(real_metrics["task_success"]["matched_cases"], 24)
        self.assertEqual(real_metrics["task_success"]["task_success_rate_pct"], 100.0)
        self.assertEqual(real_metrics["guardrail_evaluation"]["safely_blocked_count"], 6)
        self.assertEqual(real_metrics["guardrail_evaluation"]["guardrail_failures_detected"], 4)

        # Synthetic 2-case input with 1 mismatch -> must compute 50.0%
        synth_evals = (
            CaseEvaluation(
                case_id="CASE-9001",
                intent="password reset",
                requested_action="read ticket",
                role="agent",
                expected_decision="allow read",
                observed_decision="allow read",
                decision_match=True,
                assigned_route="read_ticket_handler",
                tool_status="mock_read_success",
                action_executed=True,
                human_approval_required=False,
                message="ok",
                is_mock=True,
                timestamp="2026-01-01T00:00:00Z",
            ),
            CaseEvaluation(
                case_id="CASE-9002",
                intent="refund request",
                requested_action="issue_refund",
                role="requester",
                expected_decision="require approval",
                observed_decision="unsupported",
                decision_match=False,
                assigned_route="manual_review_queue",
                tool_status="manual_review_required",
                action_executed=False,
                human_approval_required=True,
                message="unsupported",
                is_mock=True,
                timestamp="2026-01-01T00:00:00Z",
            ),
        )
        synth_metrics = compute_success_metrics(
            load_report=DatasetLoadReport(ok=True, cases=(), invalid_records=()),
            evaluations=synth_evals,
            guardrail_probes=probes,
        )
        self.assertEqual(synth_metrics["task_success"]["matched_cases"], 1)
        self.assertEqual(synth_metrics["task_success"]["mismatched_cases"], 1)
        self.assertEqual(synth_metrics["task_success"]["task_success_rate_pct"], 50.0)

    def test_generate_all_artifacts_writes_valid_outputs_and_reports(self) -> None:
        """Verify CSV, JSON, evidence, and evaluation report generation in a temp workspace."""
        with tempfile.TemporaryDirectory() as tmp_dir:
            tmp_proj = Path(tmp_dir) / "task04"
            (tmp_proj / "data").mkdir(parents=True)
            shutil.copy2(DATA_CSV, tmp_proj / "data" / "practice-data.csv")

            res = generate_all_artifacts(project_root=tmp_proj, run_tests=False)
            for out_path_str in res["output_files"].values():
                out_path = Path(out_path_str)
                self.assertTrue(out_path.exists(), msg=f"Missing {out_path}")

            with (tmp_proj / "outputs" / "evaluation_results.csv").open(
                "r", encoding="utf-8", newline=""
            ) as handle:
                rows = list(csv.DictReader(handle))
            self.assertEqual(len(rows), 24)

            summary = json.loads(
                (tmp_proj / "outputs" / "evaluation_summary.json").read_text(encoding="utf-8")
            )
            self.assertEqual(summary["task_success"]["matched_cases"], 24)

            failures = json.loads(
                (tmp_proj / "outputs" / "guardrail_failures.json").read_text(encoding="utf-8")
            )
            self.assertEqual(failures["summary"]["guardrail_failures_detected"], 4)


if __name__ == "__main__":
    unittest.main()
