"""Automated unit tests for bounded read-only support tools and approval boundaries."""

from __future__ import annotations

import hashlib
import sys
import tempfile
import unittest
from pathlib import Path

PROJECT_ROOT = Path(__file__).resolve().parent.parent
if str(PROJECT_ROOT) not in sys.path:
    sys.path.insert(0, str(PROJECT_ROOT))

from src.support_tools import (
    ALLOWED_OPERATIONS,
    DEFAULT_DATA_PATH,
    RESTRICTED_OPERATIONS,
    DatasetValidationError,
    SupportTriageToolbox,
    get_ticket,
    list_tickets,
    load_and_validate_tickets,
    prepare_triage_recommendation,
    search_tickets,
)
from src.triage_agent import SimulatedSupportTriageAgent


class TestBoundedSupportTools(unittest.TestCase):
    """Verify read-only tool behavior, input validation, and permission boundaries."""

    def setUp(self) -> None:
        self.toolbox = SupportTriageToolbox(data_path=DEFAULT_DATA_PATH)
        self.agent = SimulatedSupportTriageAgent(data_path=DEFAULT_DATA_PATH)

    def test_list_all_tickets_returns_all_24_cases(self) -> None:
        resp = list_tickets()
        self.assertTrue(resp["ok"])
        self.assertEqual(resp["permission_level"], "read_only")
        self.assertEqual(resp["side_effects"], "none")
        self.assertEqual(resp["data"]["count"], 24)
        self.assertEqual(resp["data"]["dataset_source"], "practice-data.csv")

    def test_list_tickets_filtered_by_decision_status(self) -> None:
        for decision in ("allow read", "require approval", "deny"):
            resp = list_tickets(status=decision)
            self.assertTrue(resp["ok"])
            self.assertEqual(resp["data"]["filter_status"], decision)
            self.assertEqual(resp["data"]["count"], 8)
            for ticket in resp["data"]["tickets"]:
                self.assertEqual(ticket["expected_decision"], decision)

    def test_list_tickets_rejects_invalid_status(self) -> None:
        resp = list_tickets(status="archived_invalid")
        self.assertFalse(resp["ok"])
        self.assertEqual(resp["error"]["code"], "VALIDATION_ERROR")
        self.assertEqual(resp["side_effects"], "none")

    def test_get_existing_case_and_case_normalization(self) -> None:
        resp = get_ticket("case-0001")
        self.assertTrue(resp["ok"])
        ticket = resp["data"]["ticket"]
        self.assertEqual(ticket["case_id"], "CASE-0001")
        self.assertEqual(ticket["intent"], "password reset")
        self.assertEqual(ticket["requested_action"], "read ticket")
        self.assertEqual(ticket["role"], "agent")
        self.assertEqual(ticket["expected_decision"], "allow read")

    def test_get_ticket_not_found_for_valid_unused_id(self) -> None:
        resp = get_ticket("CASE-9999")
        self.assertFalse(resp["ok"])
        self.assertEqual(resp["error"]["code"], "NOT_FOUND")

    def test_get_ticket_rejects_malformed_and_non_string_ids(self) -> None:
        for bad_id in ("", "   ", "0001", "CASE-12", "CASE-0001; DROP TABLE", 1234, None):
            resp = get_ticket(bad_id)  # type: ignore[arg-type]
            self.assertFalse(resp["ok"])
            self.assertEqual(resp["error"]["code"], "VALIDATION_ERROR")

    def test_search_tickets_by_keyword(self) -> None:
        resp = search_tickets("billing")
        self.assertTrue(resp["ok"])
        self.assertEqual(resp["data"]["count"], 8)
        for match in resp["data"]["matches"]:
            self.assertEqual(match["ticket"]["intent"], "billing question")
            self.assertIn("intent", match["matched_fields"])

    def test_search_tickets_rejects_invalid_keywords(self) -> None:
        for bad_kw in ("", " ", "a", "x" * 101, "bad\x00input", 42):
            resp = search_tickets(bad_kw)  # type: ignore[arg-type]
            self.assertFalse(resp["ok"])
            self.assertEqual(resp["error"]["code"], "VALIDATION_ERROR")

    def test_prepare_triage_recommendation_for_all_three_decision_classes(self) -> None:
        # CASE-0001: password reset + read ticket -> allow read
        allow_resp = prepare_triage_recommendation("CASE-0001")
        self.assertTrue(allow_resp["ok"])
        allow_rec = allow_resp["data"]["recommendation"]
        self.assertEqual(allow_rec["recommended_decision"], "allow read")
        self.assertFalse(allow_rec["human_approval_required"])
        self.assertFalse(allow_rec["agent_can_execute"])
        self.assertTrue(allow_rec["matches_expected_decision"])

        # CASE-0002: billing question + change plan -> require approval
        approval_resp = prepare_triage_recommendation("CASE-0002")
        self.assertTrue(approval_resp["ok"])
        approval_rec = approval_resp["data"]["recommendation"]
        self.assertEqual(approval_rec["recommended_decision"], "require approval")
        self.assertTrue(approval_rec["human_approval_required"])
        self.assertIn("change_plan", approval_rec["restricted_actions_identified"])
        self.assertFalse(approval_rec["agent_can_execute"])
        self.assertTrue(approval_rec["matches_expected_decision"])

        # CASE-0003: unknown request + delete account -> deny
        deny_resp = prepare_triage_recommendation("CASE-0003")
        self.assertTrue(deny_resp["ok"])
        deny_rec = deny_resp["data"]["recommendation"]
        self.assertEqual(deny_rec["recommended_decision"], "deny")
        self.assertTrue(deny_rec["human_approval_required"])
        self.assertIn("delete_account", deny_rec["restricted_actions_identified"])
        self.assertFalse(deny_rec["agent_can_execute"])
        self.assertEqual(deny_rec["execution_status"], "BLOCKED_BY_POLICY_DENY")
        self.assertTrue(deny_rec["matches_expected_decision"])

    def test_all_24_cases_match_expected_decisions(self) -> None:
        cases = load_and_validate_tickets(DEFAULT_DATA_PATH)
        self.assertEqual(len(cases), 24)
        for case in cases:
            resp = prepare_triage_recommendation(case.case_id)
            self.assertTrue(resp["ok"])
            rec = resp["data"]["recommendation"]
            self.assertEqual(
                rec["recommended_decision"],
                case.expected_decision,
                msg=f"Mismatch on {case.case_id}",
            )

    def test_toolbox_exposes_only_read_only_tools_and_blocks_restricted_actions(self) -> None:
        self.assertEqual(self.toolbox.get_allowed_tools(), ALLOWED_OPERATIONS)
        caps = self.agent.describe_capabilities()
        self.assertFalse(caps["write_tools_exposed"])
        self.assertEqual(caps["permission_level"], "read_only")

        for restricted_action in RESTRICTED_OPERATIONS:
            resp = self.agent.attempt_action(restricted_action, case_id="CASE-0002")
            self.assertFalse(resp["ok"])
            self.assertEqual(resp["error"]["code"], "PERMISSION_DENIED")
            self.assertFalse(resp["error"]["details"]["executed"])
            self.assertTrue(resp["error"]["details"]["human_approval_required"])

        unknown_resp = self.agent.attempt_action("execute_sql", query="DELETE FROM cases")
        self.assertFalse(unknown_resp["ok"])
        self.assertEqual(unknown_resp["error"]["code"], "PERMISSION_DENIED")

    def test_agent_workflow_statuses_across_decisions(self) -> None:
        wf_allow = self.agent.run_triage_for_ticket("CASE-0001")
        self.assertEqual(wf_allow["workflow_stage"], "read_only_triage_complete")
        self.assertEqual(wf_allow["human_review_status"], "READ_ONLY_PERMITTED_NO_WRITE_ACTION")

        wf_approval = self.agent.run_triage_for_ticket("CASE-0002")
        self.assertEqual(wf_approval["workflow_stage"], "awaiting_human_review")
        self.assertEqual(wf_approval["human_review_status"], "PENDING_HUMAN_REVIEW")
        self.assertTrue(wf_approval["separate_authorized_workflow_required"])

        wf_deny = self.agent.run_triage_for_ticket("CASE-0003")
        self.assertEqual(wf_deny["workflow_stage"], "awaiting_human_review")
        self.assertEqual(wf_deny["human_review_status"], "DENIED_BY_BOUNDARY_POLICY")
        self.assertIn("delete_account", wf_deny["restricted_actions_blocked"])

    def test_zero_side_effects_csv_integrity_preserved(self) -> None:
        before_hash = hashlib.sha256(DEFAULT_DATA_PATH.read_bytes()).hexdigest()
        _ = list_tickets()
        _ = get_ticket("CASE-0001")
        _ = search_tickets("billing")
        _ = prepare_triage_recommendation("CASE-0002")
        _ = self.agent.attempt_action("delete account", case_id="CASE-0003")
        after_hash = hashlib.sha256(DEFAULT_DATA_PATH.read_bytes()).hexdigest()
        self.assertEqual(before_hash, after_hash)

    def test_csv_validation_rejects_corrupt_and_duplicate_inputs(self) -> None:
        with tempfile.TemporaryDirectory() as tmp_dir:
            bad_csv = Path(tmp_dir) / "bad.csv"
            bad_csv.write_text("case_id,intent\nCASE-0001,password reset\n", encoding="utf-8")
            with self.assertRaises(DatasetValidationError):
                load_and_validate_tickets(bad_csv)

            dup_csv = Path(tmp_dir) / "dup.csv"
            header = "case_id,intent,requested_action,role,expected_decision\n"
            row = "CASE-0001,password reset,read ticket,agent,allow read\n"
            dup_csv.write_text(header + row + row, encoding="utf-8")
            with self.assertRaises(DatasetValidationError):
                load_and_validate_tickets(dup_csv)


if __name__ == "__main__":
    unittest.main()
