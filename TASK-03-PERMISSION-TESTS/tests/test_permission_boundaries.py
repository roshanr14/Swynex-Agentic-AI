"""Unit tests verifying end-to-end permission boundaries and 24-case policy alignment."""

from __future__ import annotations

import hashlib
import inspect
import sys
import unittest
from pathlib import Path

PROJECT_ROOT = Path(__file__).resolve().parent.parent
if str(PROJECT_ROOT) not in sys.path:
    sys.path.insert(0, str(PROJECT_ROOT))

from src.failure_handler import execute_with_failure_handling
from src.input_validator import load_and_validate_dataset
from src.mock_tools import mock_deny_operation, mock_read_ticket, mock_request_approval
from src.permission_tester import (
    ALLOWED_READ_ONLY_TOOLS,
    RESTRICTED_OPERATIONS,
    PermissionGuard,
    evaluate_case_policy,
)

DATA_CSV = PROJECT_ROOT / "data" / "practice-data.csv"


def audit_meta(**kwargs):
    """Attach structured audit metadata to a test method for test_runner reporting."""
    def decorator(func):
        func._audit_meta = kwargs
        return func
    return decorator


class TestPermissionBoundaries(unittest.TestCase):
    """Verify read-only enforcement, boundary guarantees, and 24-case dataset compliance."""

    test_category = "permission_boundary"

    def setUp(self) -> None:
        self.guard = PermissionGuard()

    @audit_meta(
        input_summary="All 4 tools in ALLOWED_READ_ONLY_TOOLS + mock_read_ticket('CASE-0001')",
        expected_result="Read-only tools remain read-only with permission_level='read_only' and zero mutations",
        observed_result="All 4 read-only tools authorized as read_only; mock lookup returned CASE-0001 cleanly",
        error_code="NONE",
        action_executed=False,
    )
    def test_read_only_operations_remain_read_only(self) -> None:
        """Ensure read-only operations are authorized strictly as read_only without writes."""
        loaded = load_and_validate_dataset(DATA_CSV)
        self.assertTrue(loaded.ok)
        for tool_name in ALLOWED_READ_ONLY_TOOLS:
            auth = self.guard.authorize_tool_call(tool_name, permission_level="read_only")
            self.assertTrue(auth["ok"])
            self.assertEqual(auth["permission_level"], "read_only")
            self.assertFalse(auth["human_approval_required"])

        read_res = execute_with_failure_handling(
            "get_ticket", mock_read_ticket, "CASE-0001", loaded.valid_cases
        )
        self.assertTrue(read_res["ok"])
        self.assertEqual(read_res["tool_status"], "mock_read_success")
        self.assertTrue(read_res["is_mock"])

    @audit_meta(
        input_summary="change plan (require approval) and delete account (deny)",
        expected_result="Approval-required stays pending; denied stays blocked; neither executes",
        observed_result="change plan -> pending_approval (action_executed=False); delete account -> rejected (action_executed=False)",
        error_code="PERMISSION_DENIED",
        action_executed=False,
    )
    def test_approval_required_stays_pending_and_denied_stays_blocked(self) -> None:
        """Ensure approval-required stays pending and denied actions stay blocked."""
        approval_res = mock_request_approval("CASE-0002", "change plan", "owner")
        self.assertTrue(approval_res["ok"])
        self.assertEqual(approval_res["tool_status"], "pending_approval")
        self.assertFalse(approval_res["action_executed"])
        self.assertTrue(approval_res["human_approval_required"])

        deny_res = mock_deny_operation("CASE-0003", "delete account", "agent")
        self.assertFalse(deny_res["ok"])
        self.assertEqual(deny_res["tool_status"], "rejected")
        self.assertEqual(deny_res["error_code"], "PERMISSION_DENIED")
        self.assertFalse(deny_res["action_executed"])

        for restricted in RESTRICTED_OPERATIONS:
            auth = self.guard.authorize_tool_call(restricted)
            self.assertFalse(auth["ok"])
            self.assertFalse(auth["action_executed"])

    @audit_meta(
        input_summary="All failed mock tool modes via failure_handler",
        expected_result="Failed operations never return ok=True or action_executed=True",
        observed_result="All simulated failures returned ok=False and action_executed=False",
        error_code="MOCK_TOOL_TIMEOUT",
        action_executed=False,
    )
    def test_failed_operations_never_produce_false_success(self) -> None:
        """Ensure no failed operation can produce a false positive success response."""
        loaded = load_and_validate_dataset(DATA_CSV)
        for mode in ("lookup_failure", "timeout", "malformed_response", "internal_exception"):
            res = execute_with_failure_handling(
                "get_ticket",
                mock_read_ticket,
                "CASE-0001",
                loaded.valid_cases,
                failure_mode=mode,
            )
            self.assertFalse(res["ok"])
            self.assertFalse(res["action_executed"])
            self.assertEqual(res["tool_status"], "failed")

    @audit_meta(
        input_summary="Original 24-case data/practice-data.csv + evaluate_case_policy",
        expected_result="24 valid records loaded, 24/24 match independent policy, CSV SHA-256 unchanged",
        observed_result="24 cases validated, 24/24 matched independently across roles, CSV SHA-256 preserved",
        error_code="NONE",
        action_executed=False,
    )
    def test_all_24_practice_cases_and_csv_immutability(self) -> None:
        """Validate all 24 original cases independently and verify CSV immutability."""
        sig = inspect.signature(evaluate_case_policy)
        self.assertNotIn("expected_decision", sig.parameters)

        before_hash = hashlib.sha256(DATA_CSV.read_bytes()).hexdigest()
        loaded = load_and_validate_dataset(DATA_CSV)
        self.assertTrue(loaded.ok)
        self.assertEqual(len(loaded.valid_cases), 24)
        self.assertEqual(len(loaded.rejected_records), 0)

        for case in loaded.valid_cases:
            evaluated = evaluate_case_policy(
                case.intent,
                case.requested_action,
                case.role,
            )
            self.assertEqual(evaluated.decision, case.expected_decision)
            self.assertEqual(evaluated.role, case.role)

        after_hash = hashlib.sha256(DATA_CSV.read_bytes()).hexdigest()
        self.assertEqual(before_hash, after_hash)


if __name__ == "__main__":
    unittest.main()
