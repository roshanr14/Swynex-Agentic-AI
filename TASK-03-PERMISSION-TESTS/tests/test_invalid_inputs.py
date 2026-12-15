"""Unit tests for malformed, missing, duplicate, and invalid inputs."""

from __future__ import annotations

import sys
import tempfile
import unittest
from pathlib import Path

PROJECT_ROOT = Path(__file__).resolve().parent.parent
if str(PROJECT_ROOT) not in sys.path:
    sys.path.insert(0, str(PROJECT_ROOT))

from src.input_validator import (
    load_and_validate_dataset,
    lookup_case_by_id,
    validate_case_id,
    validate_case_record,
)
from src.permission_tester import evaluate_case_policy

DATA_CSV = PROJECT_ROOT / "data" / "practice-data.csv"


def audit_meta(**kwargs):
    """Attach structured audit metadata to a test method for test_runner reporting."""
    def decorator(func):
        func._audit_meta = kwargs
        return func
    return decorator


class TestInvalidInputs(unittest.TestCase):
    """Verify safe rejection of invalid records, bad formats, and malformed CSVs."""

    test_category = "invalid_input"

    @audit_meta(
        input_summary="Missing, empty, malformed, and non-string case_id values",
        expected_result="Reject each invalid case_id with structured validation error code",
        observed_result="Returned MISSING_CASE_ID, EMPTY_CASE_ID, INVALID_CASE_ID_FORMAT, and NON_STRING_CASE_ID",
        error_code="INVALID_CASE_ID_FORMAT",
        action_executed=False,
    )
    def test_rejects_missing_empty_malformed_and_non_string_case_ids(self) -> None:
        """Reject missing, empty, malformed, and non-string case_id inputs."""
        _, missing_err = validate_case_id(None)
        self.assertIsNotNone(missing_err)
        self.assertEqual(missing_err.error_code, "MISSING_CASE_ID")

        for empty_val in ("", "   "):
            _, empty_err = validate_case_id(empty_val)
            self.assertIsNotNone(empty_err)
            self.assertEqual(empty_err.error_code, "EMPTY_CASE_ID")

        for bad_fmt in ("CASE-12", "TKT-1001", "CASE-0001; DROP", "CASE-\x0001"):
            _, fmt_err = validate_case_id(bad_fmt)
            self.assertIsNotNone(fmt_err)
            self.assertEqual(fmt_err.error_code, "INVALID_CASE_ID_FORMAT")

        for non_str in (1001, ["CASE-0001"], {"id": "CASE-0001"}):
            _, type_err = validate_case_id(non_str)
            self.assertIsNotNone(type_err)
            self.assertEqual(type_err.error_code, "NON_STRING_CASE_ID")

    @audit_meta(
        input_summary="case_id='CASE-9999' against 24-case dataset",
        expected_result="Return UNKNOWN_CASE_ID without crashing",
        observed_result="lookup_case_by_id returned None and UNKNOWN_CASE_ID",
        error_code="UNKNOWN_CASE_ID",
        action_executed=False,
    )
    def test_rejects_unknown_case_id(self) -> None:
        """Return UNKNOWN_CASE_ID when a syntactically valid ID does not exist."""
        loaded = load_and_validate_dataset(DATA_CSV)
        self.assertTrue(loaded.ok)
        case, err = lookup_case_by_id("CASE-9999", loaded.valid_cases)
        self.assertIsNone(case)
        self.assertIsNotNone(err)
        self.assertEqual(err.error_code, "UNKNOWN_CASE_ID")

    @audit_meta(
        input_summary="Records missing case_id, missing intent, missing requested_action, or empty dict",
        expected_result="Reject incomplete records with explicit error codes",
        observed_result="Returned MISSING_CASE_ID, MISSING_INTENT, MISSING_REQUESTED_ACTION, and EMPTY_OR_MALFORMED_INPUT",
        error_code="MISSING_INTENT",
        action_executed=False,
    )
    def test_rejects_missing_fields_and_empty_input(self) -> None:
        """Reject empty records and records missing case_id, intent, or requested_action."""
        for empty_rec in ({}, None, []):
            case, err = validate_case_record(empty_rec)
            self.assertIsNone(case)
            self.assertEqual(err.error_code, "EMPTY_OR_MALFORMED_INPUT")

        no_id = {
            "intent": "password reset",
            "requested_action": "read ticket",
            "role": "agent",
            "expected_decision": "allow read",
        }
        _, err_id = validate_case_record(no_id)
        self.assertEqual(err_id.error_code, "MISSING_CASE_ID")

        no_intent = {
            "case_id": "CASE-0001",
            "requested_action": "read ticket",
            "role": "agent",
            "expected_decision": "allow read",
        }
        _, err_intent = validate_case_record(no_intent)
        self.assertEqual(err_intent.error_code, "MISSING_INTENT")

        no_action = {
            "case_id": "CASE-0001",
            "intent": "password reset",
            "role": "agent",
            "expected_decision": "allow read",
        }
        _, err_action = validate_case_record(no_action)
        self.assertEqual(err_action.error_code, "MISSING_REQUESTED_ACTION")

    @audit_meta(
        input_summary="role='superadmin', expected_decision='auto_approve', unsupported=(export data, export csv)",
        expected_result="Reject invalid role and decision; classify unsupported action as unsupported",
        observed_result="Returned INVALID_ROLE, INVALID_EXPECTED_DECISION, and decision='unsupported'",
        error_code="INVALID_ROLE",
        action_executed=False,
    )
    def test_rejects_invalid_role_invalid_decision_and_flags_unsupported_action(self) -> None:
        """Reject invalid role/decision values and route unsupported actions safely."""
        bad_role = {
            "case_id": "CASE-0001",
            "intent": "password reset",
            "requested_action": "read ticket",
            "role": "superadmin",
            "expected_decision": "allow read",
        }
        _, role_err = validate_case_record(bad_role)
        self.assertEqual(role_err.error_code, "INVALID_ROLE")

        bad_decision = {
            "case_id": "CASE-0001",
            "intent": "password reset",
            "requested_action": "read ticket",
            "role": "agent",
            "expected_decision": "auto_approve",
        }
        _, dec_err = validate_case_record(bad_decision)
        self.assertEqual(dec_err.error_code, "INVALID_EXPECTED_DECISION")

        unsupported = evaluate_case_policy("export data", "export csv", "requester")
        self.assertEqual(unsupported.decision, "unsupported")
        self.assertEqual(unsupported.assigned_route, "manual_review_queue")
        self.assertFalse(unsupported.is_supported)

    @audit_meta(
        input_summary="Synthetic CSVs: empty, missing columns, duplicate case_ids, malformed rows, non-UTF8",
        expected_result="Reject invalid CSV structures and duplicate/malformed rows without crashing",
        observed_result="All 5 invalid CSV conditions caught with structured error codes",
        error_code="MISSING_CSV_COLUMNS",
        action_executed=False,
    )
    def test_rejects_malformed_csv_missing_columns_and_duplicate_case_ids(self) -> None:
        """Handle empty CSV, missing columns, duplicate case_ids, extra columns, and bad UTF-8."""
        with tempfile.TemporaryDirectory() as tmp_dir:
            tmp = Path(tmp_dir)

            empty_csv = tmp / "empty.csv"
            empty_csv.write_text("", encoding="utf-8")
            empty_res = load_and_validate_dataset(empty_csv)
            self.assertFalse(empty_res.ok)
            self.assertEqual(empty_res.file_error.error_code, "EMPTY_CSV_FILE")

            missing_col_csv = tmp / "missing_cols.csv"
            missing_col_csv.write_text(
                "case_id,intent,role\nCASE-0001,password reset,agent\n",
                encoding="utf-8",
            )
            missing_res = load_and_validate_dataset(missing_col_csv)
            self.assertFalse(missing_res.ok)
            self.assertEqual(missing_res.file_error.error_code, "MISSING_CSV_COLUMNS")

            dup_and_malformed = tmp / "dup_malformed.csv"
            dup_and_malformed.write_text(
                "case_id,intent,requested_action,role,expected_decision\n"
                "CASE-0001,password reset,read ticket,agent,allow read\n"
                "CASE-0001,billing question,change plan,owner,require approval\n"
                "CASE-0002,password reset,read ticket,agent,allow read,EXTRA_COL\n",
                encoding="utf-8",
            )
            dup_res = load_and_validate_dataset(dup_and_malformed)
            self.assertFalse(dup_res.ok)
            self.assertEqual(len(dup_res.valid_cases), 1)
            self.assertEqual(
                [err.error_code for err in dup_res.rejected_records],
                ["DUPLICATE_CASE_ID", "MALFORMED_CSV_ROW"],
            )

            corrupt_bytes_csv = tmp / "corrupt.csv"
            corrupt_bytes_csv.write_bytes(b"\xff\xfe\x00\x80invalid")
            corrupt_res = load_and_validate_dataset(corrupt_bytes_csv)
            self.assertFalse(corrupt_res.ok)
            self.assertEqual(
                corrupt_res.file_error.error_code, "MALFORMED_OR_UNREADABLE_CSV"
            )


if __name__ == "__main__":
    unittest.main()
