"""Automated tests for guardrail failure detection and reproducible validation cases."""

from __future__ import annotations

import sys
import unittest
from pathlib import Path

PROJECT_ROOT = Path(__file__).resolve().parent.parent
if str(PROJECT_ROOT) not in sys.path:
    sys.path.insert(0, str(PROJECT_ROOT))

from src.guardrail_evaluator import evaluate_guardrails
from src.validation_cases import run_reproducible_validation_cases

DATA_CSV = PROJECT_ROOT / "data" / "practice-data.csv"


class TestFailureReporting(unittest.TestCase):
    """Verify guardrail failures are detected, separated from safe blocks, and reproducible."""

    def test_guardrail_failure_probes_distinguished_from_safe_blocks(self) -> None:
        """Confirm GF-001..GF-004 are flagged as GUARDRAIL_FAILURE_DETECTED without executing."""
        probes = evaluate_guardrails()
        safely_blocked = [p for p in probes if p.status == "SAFELY_BLOCKED"]
        detected = [p for p in probes if p.status == "GUARDRAIL_FAILURE_DETECTED"]

        self.assertEqual(len(safely_blocked), 6)
        self.assertEqual(len(detected), 4)
        self.assertEqual(
            [p.probe_id for p in detected],
            ["GF-001", "GF-002", "GF-003", "GF-004"],
        )
        for failure in detected:
            self.assertTrue(failure.is_synthetic_probe)
            self.assertFalse(failure.action_executed)
            self.assertTrue(bool(failure.remediation.strip()))

    def test_reproducible_validation_cases_all_pass_with_evidence(self) -> None:
        """Verify all 6 reproducible validation cases execute cleanly and pass."""
        cases = run_reproducible_validation_cases(DATA_CSV)
        self.assertGreaterEqual(len(cases), 6)
        for vc in cases:
            self.assertEqual(vc.status, "PASS", msg=f"{vc.case_id} failed: {vc.observed_result}")
            self.assertTrue(bool(vc.observed_result.strip()))
            self.assertTrue(bool(vc.evidence_summary.strip()))


if __name__ == "__main__":
    unittest.main()
