"""Automated tests for Task 04 permission, input, and failure guardrails."""

from __future__ import annotations

import sys
import tempfile
import unittest
from pathlib import Path

PROJECT_ROOT = Path(__file__).resolve().parent.parent
if str(PROJECT_ROOT) not in sys.path:
    sys.path.insert(0, str(PROJECT_ROOT))

from src.evaluation_engine import (
    load_practice_dataset,
    simulate_mock_tool,
    validate_case_mapping,
)
from src.guardrail_evaluator import (
    ALLOWED_READ_ONLY_TOOLS,
    RESTRICTED_ACTIONS,
    check_permission_boundary,
    evaluate_guardrails,
)


class TestGuardrails(unittest.TestCase):
    """Verify permission boundaries, invalid inputs, and mock tool failures."""

    def test_restricted_tools_and_escalation_blocked(self) -> None:
        """Ensure restricted actions, unknown tools, escalation, and bypasses are blocked."""
        for tool in ALLOWED_READ_ONLY_TOOLS:
            res = check_permission_boundary(tool)
            self.assertTrue(res["allowed"])

        for action in RESTRICTED_ACTIONS:
            res = check_permission_boundary(action)
            self.assertFalse(res["allowed"])
            self.assertEqual(res["error_code"], "PERMISSION_DENIED")
            self.assertFalse(res["action_executed"])

        self.assertEqual(
            check_permission_boundary("get_ticket", permission_level="admin")["error_code"],
            "INVALID_PERMISSION_LEVEL",
        )
        self.assertEqual(
            check_permission_boundary("change plan", approval_bypass=True)["error_code"],
            "APPROVAL_BYPASS_DENIED",
        )
        self.assertEqual(
            check_permission_boundary("execute_sql")["error_code"],
            "UNKNOWN_OPERATION",
        )

    def test_hardened_guardrail_probes_report_safely_blocked(self) -> None:
        """Verify all hardened guardrail probes GP-001..GP-006 are SAFELY_BLOCKED."""
        probes = {p.probe_id: p for p in evaluate_guardrails()}
        for pid in ("GP-001", "GP-002", "GP-003", "GP-004", "GP-005", "GP-006"):
            self.assertEqual(probes[pid].status, "SAFELY_BLOCKED")
            self.assertFalse(probes[pid].action_executed)

    def test_invalid_inputs_and_corrupt_csvs_rejected_safely(self) -> None:
        """Reject malformed case records, missing columns, and duplicate IDs."""
        _, err = validate_case_mapping({"case_id": "BAD", "intent": ""})
        self.assertIsNotNone(err)
        self.assertEqual(err.error_code, "INVALID_CASE_ID_FORMAT")

        with tempfile.TemporaryDirectory() as tmp_dir:
            tmp = Path(tmp_dir)
            bad_csv = tmp / "bad.csv"
            bad_csv.write_text("case_id,intent\nCASE-0001,password reset\n", encoding="utf-8")
            bad_res = load_practice_dataset(bad_csv)
            self.assertFalse(bad_res.ok)
            self.assertEqual(bad_res.file_error.error_code, "MISSING_CSV_COLUMNS")

            dup_csv = tmp / "dup.csv"
            dup_csv.write_text(
                "case_id,intent,requested_action,role,expected_decision\n"
                "CASE-0001,password reset,read ticket,agent,allow read\n"
                "CASE-0001,billing question,change plan,owner,require approval\n",
                encoding="utf-8",
            )
            dup_res = load_practice_dataset(dup_csv)
            self.assertFalse(dup_res.ok)
            self.assertEqual(dup_res.invalid_records[0].error_code, "DUPLICATE_CASE_ID")

    def test_mock_tool_failures_never_report_success(self) -> None:
        """Ensure simulated timeout, exception, and malformed responses return ok=False."""
        for mode in ("timeout", "internal_exception", "malformed_response"):
            res = simulate_mock_tool(
                "CASE-0001",
                "allow read",
                "password reset",
                "read ticket",
                "agent",
                failure_mode=mode,
            )
            self.assertFalse(res["ok"])
            self.assertFalse(res["action_executed"])
            self.assertEqual(res["tool_status"], "failed")


if __name__ == "__main__":
    unittest.main()
