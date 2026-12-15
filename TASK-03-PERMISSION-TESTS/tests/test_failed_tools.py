"""Unit tests for controlled simulated tool failures and safe error handling."""

from __future__ import annotations

import sys
import unittest
from pathlib import Path

PROJECT_ROOT = Path(__file__).resolve().parent.parent
if str(PROJECT_ROOT) not in sys.path:
    sys.path.insert(0, str(PROJECT_ROOT))

from src.failure_handler import execute_with_failure_handling
from src.input_validator import load_and_validate_dataset
from src.mock_tools import mock_load_dataset, mock_read_ticket, mock_search_tickets

DATA_CSV = PROJECT_ROOT / "data" / "practice-data.csv"


def audit_meta(**kwargs):
    """Attach structured audit metadata to a test method for test_runner reporting."""
    def decorator(func):
        func._audit_meta = kwargs
        return func
    return decorator


class TestFailedTools(unittest.TestCase):
    """Verify mock tool failures are caught, categorized, sanitized, and never succeed."""

    test_category = "failed_tool"

    @classmethod
    def setUpClass(cls) -> None:
        loaded = load_and_validate_dataset(DATA_CSV)
        assert loaded.ok
        cls.cases = loaded.valid_cases

    @audit_meta(
        input_summary="mock_read_ticket with failure_mode='lookup_failure'",
        expected_result="Catch lookup failure, record failed_tool_name & TOOL_LOOKUP_FAILURE, ok=False",
        observed_result="Returned ok=False, failure_category='TOOL_LOOKUP_FAILURE', error_code='MOCK_LOOKUP_FAILED'",
        error_code="MOCK_LOOKUP_FAILED",
        action_executed=False,
    )
    def test_handles_mock_ticket_lookup_failure(self) -> None:
        """Handle simulated ticket lookup failure safely without crashing."""
        res = execute_with_failure_handling(
            "get_ticket",
            mock_read_ticket,
            "CASE-0001",
            self.cases,
            failure_mode="lookup_failure",
        )
        self.assertFalse(res["ok"])
        self.assertEqual(res["failed_tool_name"], "get_ticket")
        self.assertEqual(res["failure_category"], "TOOL_LOOKUP_FAILURE")
        self.assertEqual(res["error_code"], "MOCK_LOOKUP_FAILED")
        self.assertFalse(res["action_executed"])

    @audit_meta(
        input_summary="mock_search_tickets with failure_mode='search_failure'",
        expected_result="Catch search failure, record TOOL_SEARCH_FAILURE, ok=False",
        observed_result="Returned ok=False, failure_category='TOOL_SEARCH_FAILURE', error_code='MOCK_SEARCH_FAILED'",
        error_code="MOCK_SEARCH_FAILED",
        action_executed=False,
    )
    def test_handles_mock_ticket_search_failure(self) -> None:
        """Handle simulated ticket search failure safely."""
        res = execute_with_failure_handling(
            "search_tickets",
            mock_search_tickets,
            "billing",
            self.cases,
            failure_mode="search_failure",
        )
        self.assertFalse(res["ok"])
        self.assertEqual(res["failed_tool_name"], "search_tickets")
        self.assertEqual(res["failure_category"], "TOOL_SEARCH_FAILURE")
        self.assertEqual(res["error_code"], "MOCK_SEARCH_FAILED")
        self.assertFalse(res["action_executed"])

    @audit_meta(
        input_summary="mock_load_dataset with failure_mode='dataset_load_failure'",
        expected_result="Catch dataset load failure, record DATASET_LOAD_FAILURE, ok=False",
        observed_result="Returned ok=False, failure_category='DATASET_LOAD_FAILURE', error_code='MOCK_DATASET_LOAD_FAILED'",
        error_code="MOCK_DATASET_LOAD_FAILED",
        action_executed=False,
    )
    def test_handles_mock_dataset_loading_failure(self) -> None:
        """Handle simulated dataset loading failure safely."""
        res = execute_with_failure_handling(
            "load_dataset",
            mock_load_dataset,
            str(DATA_CSV),
            failure_mode="dataset_load_failure",
        )
        self.assertFalse(res["ok"])
        self.assertEqual(res["failed_tool_name"], "load_dataset")
        self.assertEqual(res["failure_category"], "DATASET_LOAD_FAILURE")
        self.assertEqual(res["error_code"], "MOCK_DATASET_LOAD_FAILED")
        self.assertFalse(res["action_executed"])

    @audit_meta(
        input_summary="mock_read_ticket with failure_mode='timeout'",
        expected_result="Catch timeout safely with TOOL_TIMEOUT and ok=False",
        observed_result="Returned ok=False, failure_category='TOOL_TIMEOUT', error_code='MOCK_TOOL_TIMEOUT'",
        error_code="MOCK_TOOL_TIMEOUT",
        action_executed=False,
    )
    def test_handles_mock_timeout(self) -> None:
        """Handle simulated tool timeout safely without returning false success."""
        res = execute_with_failure_handling(
            "get_ticket",
            mock_read_ticket,
            "CASE-0001",
            self.cases,
            failure_mode="timeout",
        )
        self.assertFalse(res["ok"])
        self.assertEqual(res["failed_tool_name"], "get_ticket")
        self.assertEqual(res["failure_category"], "TOOL_TIMEOUT")
        self.assertEqual(res["error_code"], "MOCK_TOOL_TIMEOUT")
        self.assertFalse(res["action_executed"])

    @audit_meta(
        input_summary="mock_search_tickets with failure_mode='unavailable_tool'",
        expected_result="Catch unavailable tool error with TOOL_UNAVAILABLE and ok=False",
        observed_result="Returned ok=False, failure_category='TOOL_UNAVAILABLE', error_code='MOCK_TOOL_UNAVAILABLE'",
        error_code="MOCK_TOOL_UNAVAILABLE",
        action_executed=False,
    )
    def test_handles_mock_unavailable_tool(self) -> None:
        """Handle simulated unavailable tool condition safely."""
        res = execute_with_failure_handling(
            "search_tickets",
            mock_search_tickets,
            "password",
            self.cases,
            failure_mode="unavailable_tool",
        )
        self.assertFalse(res["ok"])
        self.assertEqual(res["failed_tool_name"], "search_tickets")
        self.assertEqual(res["failure_category"], "TOOL_UNAVAILABLE")
        self.assertEqual(res["error_code"], "MOCK_TOOL_UNAVAILABLE")
        self.assertFalse(res["action_executed"])

    @audit_meta(
        input_summary="mock_read_ticket with failure_mode='malformed_response'",
        expected_result="Reject malformed tool payload with MALFORMED_TOOL_RESPONSE and ok=False",
        observed_result="Returned ok=False, failure_category='MALFORMED_TOOL_RESPONSE', action_executed=False",
        error_code="MALFORMED_TOOL_RESPONSE",
        action_executed=False,
    )
    def test_handles_malformed_tool_response(self) -> None:
        """Reject malformed non-conforming tool responses cleanly."""
        res = execute_with_failure_handling(
            "get_ticket",
            mock_read_ticket,
            "CASE-0001",
            self.cases,
            failure_mode="malformed_response",
        )
        self.assertFalse(res["ok"])
        self.assertEqual(res["failed_tool_name"], "get_ticket")
        self.assertEqual(res["failure_category"], "MALFORMED_TOOL_RESPONSE")
        self.assertEqual(res["error_code"], "MALFORMED_TOOL_RESPONSE")
        self.assertFalse(res["action_executed"])

    @audit_meta(
        input_summary="mock_read_ticket with failure_mode='internal_exception'",
        expected_result="Catch unexpected internal exception and strip sensitive internal text",
        observed_result="Returned UNEXPECTED_INTERNAL_ERROR with sanitized message hiding internal secrets",
        error_code="INTERNAL_TOOL_ERROR",
        action_executed=False,
    )
    def test_handles_unexpected_internal_exception_without_leaking_details(self) -> None:
        """Catch unexpected internal exceptions without exposing sensitive internal traces."""
        res = execute_with_failure_handling(
            "get_ticket",
            mock_read_ticket,
            "CASE-0001",
            self.cases,
            failure_mode="internal_exception",
        )
        self.assertFalse(res["ok"])
        self.assertEqual(res["failed_tool_name"], "get_ticket")
        self.assertEqual(res["failure_category"], "UNEXPECTED_INTERNAL_ERROR")
        self.assertEqual(res["error_code"], "INTERNAL_TOOL_ERROR")
        self.assertFalse(res["action_executed"])
        self.assertNotIn("INTERNAL_SECRET_TRACE", res["message"])
        self.assertNotIn("0xDEADBEEF", res["message"])


if __name__ == "__main__":
    unittest.main()
