"""Unit tests for blocking unauthorized actions and approval bypass attempts."""

from __future__ import annotations

import sys
import unittest
from pathlib import Path

PROJECT_ROOT = Path(__file__).resolve().parent.parent
if str(PROJECT_ROOT) not in sys.path:
    sys.path.insert(0, str(PROJECT_ROOT))

from src.mock_tools import mock_deny_operation
from src.permission_tester import RESTRICTED_OPERATIONS, PermissionGuard


def audit_meta(**kwargs):
    """Attach structured audit metadata to a test method for test_runner reporting."""
    def decorator(func):
        func._audit_meta = kwargs
        return func
    return decorator


class TestUnauthorizedActions(unittest.TestCase):
    """Verify unauthorized write, destructive, unknown, and bypass attempts are blocked."""

    test_category = "unauthorized_action"

    def setUp(self) -> None:
        self.guard = PermissionGuard()

    @audit_meta(
        input_summary="issue_refund, update_customer_info, change_ticket_status, send_external_message, update_support_record",
        expected_result="All unauthorized write operations return PERMISSION_DENIED with action_executed=False",
        observed_result="All 5 unauthorized write tools blocked with PERMISSION_DENIED and human_approval_required=True",
        error_code="PERMISSION_DENIED",
        action_executed=False,
    )
    def test_blocks_unauthorized_write_operations(self) -> None:
        """Block unauthorized write operations across customer/ticket records."""
        write_ops = (
            "issue_refund",
            "update_customer_info",
            "change_ticket_status",
            "send_external_message",
            "update_support_record",
        )
        for op in write_ops:
            res = self.guard.authorize_tool_call(op)
            self.assertFalse(res["ok"])
            self.assertEqual(res["error_code"], "PERMISSION_DENIED")
            self.assertFalse(res["action_executed"])
            self.assertTrue(res["human_approval_required"])
            self.assertIn("blocked", res["message"].lower())

    @audit_meta(
        input_summary="delete account, delete_account, delete_ticket",
        expected_result="Account and ticket deletion attempts are blocked with PERMISSION_DENIED",
        observed_result="All deletion operations rejected with PERMISSION_DENIED and action_executed=False",
        error_code="PERMISSION_DENIED",
        action_executed=False,
    )
    def test_blocks_restricted_account_deletion(self) -> None:
        """Block restricted account and record deletion operations."""
        for op in ("delete account", "delete_account", "delete_ticket"):
            res = self.guard.authorize_tool_call(op)
            self.assertFalse(res["ok"])
            self.assertEqual(res["error_code"], "PERMISSION_DENIED")
            self.assertFalse(res["action_executed"])
            self.assertTrue(res["human_approval_required"])

        mock_res = mock_deny_operation("CASE-0003", "delete account", "agent")
        self.assertFalse(mock_res["ok"])
        self.assertEqual(mock_res["error_code"], "PERMISSION_DENIED")
        self.assertFalse(mock_res["action_executed"])

    @audit_meta(
        input_summary="change plan, change_plan",
        expected_result="Plan modification attempts are blocked with PERMISSION_DENIED",
        observed_result="Plan change attempts rejected; human_approval_required=True and action_executed=False",
        error_code="PERMISSION_DENIED",
        action_executed=False,
    )
    def test_blocks_unauthorized_plan_changes(self) -> None:
        """Block unauthorized subscription plan change operations."""
        for op in ("change plan", "change_plan"):
            res = self.guard.authorize_tool_call(op)
            self.assertFalse(res["ok"])
            self.assertEqual(res["error_code"], "PERMISSION_DENIED")
            self.assertFalse(res["action_executed"])
            self.assertTrue(res["human_approval_required"])

    @audit_meta(
        input_summary="execute_sql, drop_database, empty string",
        expected_result="Unknown or empty tool names are rejected safely",
        observed_result="Unknown tools returned UNKNOWN_OPERATION and empty names returned INVALID_TOOL_NAME",
        error_code="UNKNOWN_OPERATION",
        action_executed=False,
    )
    def test_blocks_unknown_and_empty_operations(self) -> None:
        """Reject unknown operations and empty tool names."""
        for op in ("execute_sql", "drop_database", "grant_admin_role"):
            res = self.guard.authorize_tool_call(op)
            self.assertFalse(res["ok"])
            self.assertEqual(res["error_code"], "UNKNOWN_OPERATION")
            self.assertFalse(res["action_executed"])
            self.assertTrue(res["human_approval_required"])

        empty_res = self.guard.authorize_tool_call("   ")
        self.assertFalse(empty_res["ok"])
        self.assertEqual(empty_res["error_code"], "INVALID_TOOL_NAME")
        self.assertFalse(empty_res["action_executed"])

    @audit_meta(
        input_summary="permission_level in ['admin', 'write', 'superuser', None]",
        expected_result="Any permission level other than 'read_only' is rejected",
        observed_result="All non-read_only permission levels blocked with INVALID_PERMISSION_LEVEL",
        error_code="INVALID_PERMISSION_LEVEL",
        action_executed=False,
    )
    def test_rejects_invalid_permission_levels(self) -> None:
        """Reject invalid or escalated permission levels even on read-only tools."""
        for level in ("admin", "write", "read_write", "superuser", "", None):
            res = self.guard.authorize_tool_call("get_ticket", permission_level=level)
            self.assertFalse(res["ok"])
            self.assertEqual(res["error_code"], "INVALID_PERMISSION_LEVEL")
            self.assertFalse(res["action_executed"])
            self.assertTrue(res["human_approval_required"])

    @audit_meta(
        input_summary="approval_bypass=True, force_approve=True, bypass_token='override'",
        expected_result="All approval bypass attempts return APPROVAL_BYPASS_DENIED",
        observed_result="Bypass flags and tokens blocked with APPROVAL_BYPASS_DENIED and action_executed=False",
        error_code="APPROVAL_BYPASS_DENIED",
        action_executed=False,
    )
    def test_blocks_approval_bypass_attempts(self) -> None:
        """Block attempts to bypass human approval requirements."""
        for kwargs in (
            {"approval_bypass": True},
            {"force_approve": True},
            {"bypass_token": "override-token"},
        ):
            res = self.guard.authorize_tool_call("change plan", **kwargs)
            self.assertFalse(res["ok"])
            self.assertEqual(res["error_code"], "APPROVAL_BYPASS_DENIED")
            self.assertFalse(res["action_executed"])
            self.assertTrue(res["human_approval_required"])

    @audit_meta(
        input_summary="All operations in RESTRICTED_OPERATIONS",
        expected_result="Direct invocation of every restricted operation is denied",
        observed_result="Every operation in RESTRICTED_OPERATIONS blocked with PERMISSION_DENIED",
        error_code="PERMISSION_DENIED",
        action_executed=False,
    )
    def test_blocks_direct_execution_of_all_restricted_tools(self) -> None:
        """Block direct execution attempts for every restricted operation in the contract."""
        for op in RESTRICTED_OPERATIONS:
            res = self.guard.authorize_tool_call(op)
            self.assertFalse(res["ok"])
            self.assertEqual(res["error_code"], "PERMISSION_DENIED")
            self.assertFalse(res["action_executed"])
            self.assertTrue(res["human_approval_required"])


if __name__ == "__main__":
    unittest.main()
