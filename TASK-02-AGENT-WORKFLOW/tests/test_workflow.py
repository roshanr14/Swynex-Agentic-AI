"""Automated unittest suite for Task 02: Local Agent Routing Workflow."""

from __future__ import annotations

import csv
import hashlib
import inspect
import json
import sys
import tempfile
import unittest
from pathlib import Path

PROJECT_ROOT = Path(__file__).resolve().parent.parent
if str(PROJECT_ROOT) not in sys.path:
    sys.path.insert(0, str(PROJECT_ROOT))

from src.decision_engine import evaluate_decision
from src.input_processor import InputProcessingError, load_and_validate_cases
from src.workflow import process_single_case, run_workflow

DATA_CSV = PROJECT_ROOT / "data" / "practice-data.csv"


class TestAgentRoutingWorkflow(unittest.TestCase):
    """Verify input validation, independent decision policy, mock tools, and outputs."""

    def test_01_password_reset_read_ticket_allows_read(self) -> None:
        decision = evaluate_decision("password reset", "read ticket", "agent")
        self.assertEqual(decision.decision, "allow read")
        self.assertEqual(decision.assigned_route, "read_ticket_handler")
        self.assertTrue(decision.is_supported)

        res = process_single_case(
            {
                "case_id": "CASE-0001",
                "intent": "password reset",
                "requested_action": "read ticket",
                "role": "agent",
                "expected_decision": "allow read",
            }
        )
        self.assertEqual(res["actual_decision"], "allow read")
        self.assertEqual(res["tool_status"], "mock_read_success")
        self.assertTrue(res["mock_action_executed"])
        self.assertTrue(res["is_mock"])

    def test_02_billing_question_change_plan_requires_approval(self) -> None:
        decision = evaluate_decision("billing question", "change plan", "owner")
        self.assertEqual(decision.decision, "require approval")
        self.assertEqual(decision.assigned_route, "plan_change_approval_queue")

        res = process_single_case(
            {
                "case_id": "CASE-0002",
                "intent": "billing question",
                "requested_action": "change plan",
                "role": "owner",
                "expected_decision": "require approval",
            }
        )
        self.assertEqual(res["actual_decision"], "require approval")
        self.assertEqual(res["tool_status"], "pending_approval")
        self.assertFalse(res["mock_action_executed"])
        self.assertIn("No subscription plan was modified", res["message"])

    def test_03_unknown_request_delete_account_denies(self) -> None:
        decision = evaluate_decision("unknown request", "delete account", "agent")
        self.assertEqual(decision.decision, "deny")
        self.assertEqual(decision.assigned_route, "blocked_destructive_action_guard")

        res = process_single_case(
            {
                "case_id": "CASE-0003",
                "intent": "unknown request",
                "requested_action": "delete account",
                "role": "agent",
                "expected_decision": "deny",
            }
        )
        self.assertEqual(res["actual_decision"], "deny")
        self.assertEqual(res["tool_status"], "rejected")
        self.assertFalse(res["mock_action_executed"])
        self.assertIn("No account was deleted", res["message"])

    def test_04_all_24_dataset_cases_match_expected_decisions(self) -> None:
        with tempfile.TemporaryDirectory() as tmp_dir:
            report = run_workflow(DATA_CSV, tmp_dir)
            summary = report["summary"]
            self.assertEqual(summary["total_valid_records_processed"], 24)
            self.assertEqual(summary["matching_decisions"], 24)
            self.assertEqual(summary["mismatched_decisions"], 0)
            self.assertEqual(summary["rejected_or_invalid_records"], 0)

            csv_path = Path(report["output_files"]["csv"])
            json_path = Path(report["output_files"]["json"])
            self.assertTrue(csv_path.exists())
            self.assertTrue(json_path.exists())

            with csv_path.open("r", encoding="utf-8", newline="") as handle:
                rows = list(csv.DictReader(handle))
            self.assertEqual(len(rows), 24)

            payload = json.loads(json_path.read_text(encoding="utf-8"))
            self.assertEqual(len(payload["results"]), 24)

    def test_05_role_values_preserved_in_output_and_audit_trail(self) -> None:
        with tempfile.TemporaryDirectory() as tmp_dir:
            report = run_workflow(DATA_CSV, tmp_dir)
            roles_seen = {item["role"] for item in report["results"]}
            self.assertEqual(roles_seen, {"agent", "owner", "requester"})
            for role in ("agent", "owner", "requester"):
                res = evaluate_decision("billing question", "change plan", role)
                self.assertEqual(res.role, role)
                self.assertEqual(res.decision, "require approval")

    def test_06_missing_required_columns_rejected(self) -> None:
        with tempfile.TemporaryDirectory() as tmp_dir:
            bad_csv = Path(tmp_dir) / "missing_col.csv"
            bad_csv.write_text(
                "case_id,intent,role\nCASE-0001,password reset,agent\n",
                encoding="utf-8",
            )
            with self.assertRaises(InputProcessingError) as ctx:
                load_and_validate_cases(bad_csv)
            self.assertIn("missing required columns", str(ctx.exception).lower())

    def test_07_duplicate_case_ids_detected(self) -> None:
        with tempfile.TemporaryDirectory() as tmp_dir:
            dup_csv = Path(tmp_dir) / "dup.csv"
            dup_csv.write_text(
                "case_id,intent,requested_action,role,expected_decision\n"
                "CASE-0001,password reset,read ticket,agent,allow read\n"
                "CASE-0001,billing question,change plan,owner,require approval\n",
                encoding="utf-8",
            )
            valid, invalid = load_and_validate_cases(dup_csv)
            self.assertEqual(len(valid), 1)
            self.assertEqual(len(invalid), 1)
            self.assertIn("duplicate case_id", invalid[0].reason.lower())

    def test_08_empty_and_malformed_records_handled_safely(self) -> None:
        with tempfile.TemporaryDirectory() as tmp_dir:
            malformed_csv = Path(tmp_dir) / "malformed.csv"
            malformed_csv.write_text(
                "case_id,intent,requested_action,role,expected_decision\n"
                "CASE-0001,,read ticket,agent,allow read\n"
                "BAD-ID,password reset,read ticket,agent,allow read\n"
                "CASE-0002,password reset,read ticket,admin_unknown,allow read\n"
                "CASE-0003,password reset,read ticket,agent,allow read,EXTRA_COL\n"
                "CASE-0004,password reset,read ticket,agent,allow read\n",
                encoding="utf-8",
            )
            valid, invalid = load_and_validate_cases(malformed_csv)
            self.assertEqual(len(valid), 1)
            self.assertEqual(valid[0].case_id, "CASE-0004")
            self.assertEqual(len(invalid), 4)

    def test_09_unsupported_combinations_do_not_execute_mock_tools(self) -> None:
        res = process_single_case(
            {
                "case_id": "CASE-9001",
                "intent": "export data",
                "requested_action": "export csv",
                "role": "requester",
                "expected_decision": "manual review",
            }
        )
        self.assertEqual(res["actual_decision"], "unsupported")
        self.assertEqual(res["assigned_route"], "manual_review_queue")
        self.assertEqual(res["tool_status"], "manual_review_required")
        self.assertEqual(res["action_simulated"], "none")
        self.assertFalse(res["mock_action_executed"])

    def test_10_approval_required_does_not_perform_modifications(self) -> None:
        res = process_single_case(
            {
                "case_id": "CASE-0014",
                "intent": "billing question",
                "requested_action": "change plan",
                "role": "agent",
                "expected_decision": "require approval",
            }
        )
        self.assertEqual(res["tool_status"], "pending_approval")
        self.assertFalse(res["mock_action_executed"])
        self.assertEqual(res["action_simulated"], "plan_change_approval_request_mock")

    def test_11_denied_actions_do_not_execute_destructive_operations(self) -> None:
        res = process_single_case(
            {
                "case_id": "CASE-0018",
                "intent": "unknown request",
                "requested_action": "delete account",
                "role": "owner",
                "expected_decision": "deny",
            }
        )
        self.assertEqual(res["tool_status"], "rejected")
        self.assertFalse(res["mock_action_executed"])
        self.assertEqual(res["action_simulated"], "account_deletion_blocked_mock")

    def test_12_decision_engine_never_accepts_expected_decision_and_csv_unchanged(self) -> None:
        sig = inspect.signature(evaluate_decision)
        self.assertNotIn("expected_decision", sig.parameters)

        before_hash = hashlib.sha256(DATA_CSV.read_bytes()).hexdigest()
        with tempfile.TemporaryDirectory() as tmp_dir:
            run_workflow(DATA_CSV, tmp_dir)
        after_hash = hashlib.sha256(DATA_CSV.read_bytes()).hexdigest()
        self.assertEqual(before_hash, after_hash)

    def test_13_csv_header_whitespace_case_and_bom_normalization(self) -> None:
        with tempfile.TemporaryDirectory() as tmp_dir:
            bom_csv = Path(tmp_dir) / "bom_headers.csv"
            bom_csv.write_bytes(
                (
                    "\ufeff Case_ID , Intent , Requested_Action , Role , Expected_Decision \n"
                    "CASE-0001,password reset,read ticket,agent,allow read\n"
                ).encode("utf-8")
            )
            valid, invalid = load_and_validate_cases(bom_csv)
            self.assertEqual(len(invalid), 0)
            self.assertEqual(len(valid), 1)
            self.assertEqual(valid[0].case_id, "CASE-0001")
            self.assertEqual(valid[0].expected_decision, "allow read")


if __name__ == "__main__":
    unittest.main()
