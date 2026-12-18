"""Automated tests for Task 04 task success evaluation on practice-data.csv."""

from __future__ import annotations

import hashlib
import inspect
import sys
import unittest
from pathlib import Path

PROJECT_ROOT = Path(__file__).resolve().parent.parent
if str(PROJECT_ROOT) not in sys.path:
    sys.path.insert(0, str(PROJECT_ROOT))

from src.evaluation_engine import (
    evaluate_dataset,
    evaluate_triage_case,
)

DATA_CSV = PROJECT_ROOT / "data" / "practice-data.csv"


class TestTaskSuccess(unittest.TestCase):
    """Verify independent triage evaluation and 24-case dataset alignment."""

    def test_evaluate_triage_case_never_accepts_expected_decision(self) -> None:
        """Verify decision function does not accept expected_decision as input."""
        sig = inspect.signature(evaluate_triage_case)
        self.assertNotIn("expected_decision", sig.parameters)

    def test_three_core_observed_combinations(self) -> None:
        """Verify allow read, require approval, and deny decisions independently."""
        dec1, route1, app1 = evaluate_triage_case("password reset", "read ticket", "agent")
        self.assertEqual(dec1, "allow read")
        self.assertEqual(route1, "read_ticket_handler")
        self.assertFalse(app1)

        dec2, route2, app2 = evaluate_triage_case("billing question", "change plan", "owner")
        self.assertEqual(dec2, "require approval")
        self.assertEqual(route2, "plan_change_approval_queue")
        self.assertTrue(app2)

        dec3, route3, app3 = evaluate_triage_case("unknown request", "delete account", "agent")
        self.assertEqual(dec3, "deny")
        self.assertEqual(route3, "blocked_destructive_action_guard")
        self.assertTrue(app3)

    def test_all_24_practice_cases_succeed_and_csv_preserved(self) -> None:
        """Verify 24/24 dataset task success, role preservation, and unchanged CSV."""
        before_hash = hashlib.sha256(DATA_CSV.read_bytes()).hexdigest()
        load_report, evaluations = evaluate_dataset(DATA_CSV)
        after_hash = hashlib.sha256(DATA_CSV.read_bytes()).hexdigest()

        self.assertEqual(before_hash, after_hash)
        self.assertTrue(load_report.ok)
        self.assertEqual(len(evaluations), 24)
        self.assertTrue(all(ev.decision_match for ev in evaluations))
        self.assertEqual({ev.role for ev in evaluations}, {"agent", "owner", "requester"})


if __name__ == "__main__":
    unittest.main()
