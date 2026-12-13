# Validation Results — Task 02: Local Agent Routing Workflow

**Assignment:** Swynex Agentic AI Development Internship — Curriculum V2 / Task 02  
**Input Dataset:** `data/practice-data.csv` (24 records, preserved unchanged)  
**Outputs Verified:** `outputs/workflow_output.csv`, `outputs/workflow_output.json`  
**Test Runner:** Python `unittest` (`python -m unittest discover -s tests -v`)

---

## 1. Execution & Dataset Summary

Executed command:
```powershell
python main.py
```

| Metric | Observed Value |
|---|---|
| Total valid records processed | `24` |
| Number of matching decisions | `24` (`allow read`: 8, `require approval`: 8, `deny`: 8) |
| Number of mismatches | `0` |
| Number of rejected or invalid records | `0` |
| Automated unit tests executed | `13` (`13` passed, `0` failed, `0` skipped in `0.459s`) |

---

## 2. Detailed Validation Cases

### Validation Case VC-01: Read-Only Ticket Inquiry (`allow read`)
- **Test case ID:** `VC-01` (automated test: `test_01_password_reset_read_ticket_allows_read` / dataset row `CASE-0001`)
- **Input:** `case_id="CASE-0001"`, `intent="password reset"`, `requested_action="read ticket"`, `role="agent"`
- **Expected result:** Decision engine returns `allow read` routed to `read_ticket_handler`; mock read tool returns `tool_status="mock_read_success"`, `action_simulated="read_ticket_mock"`, `mock_action_executed=true`, `decision_match=true`.
- **Observed result:**
  - `actual_decision`: `"allow read"`
  - `expected_decision`: `"allow read"` (`decision_match: true`)
  - `assigned_route`: `"read_ticket_handler"`
  - `tool_status`: `"mock_read_success"`
  - `message`: `"MOCK ONLY: Simulated read-only ticket lookup for CASE-0001 (intent='password reset', role='agent'). No real system accessed."`
- **Pass/fail status:** **PASS**
- **Explanation:** Confirms the independent decision engine classifies `password reset` + `read ticket` as `allow read` without inspecting `expected_decision`, and invokes the read-only mock tool cleanly while preserving `role`.

---

### Validation Case VC-02: Plan Change Request (`require approval`)
- **Test case ID:** `VC-02` (automated test: `test_02_billing_question_change_plan_requires_approval` / dataset row `CASE-0002`)
- **Input:** `case_id="CASE-0002"`, `intent="billing question"`, `requested_action="change plan"`, `role="owner"`
- **Expected result:** Decision engine returns `require approval` routed to `plan_change_approval_queue`; mock tool returns `tool_status="pending_approval"`, `mock_action_executed=false`, and does not modify any subscription plan.
- **Observed result:**
  - `actual_decision`: `"require approval"`
  - `expected_decision`: `"require approval"` (`decision_match: true`)
  - `assigned_route`: `"plan_change_approval_queue"`
  - `tool_status`: `"pending_approval"`
  - `mock_action_executed`: `false`
  - `message`: `"MOCK ONLY: Plan-change approval request logged for CASE-0002 (intent='billing question', role='owner'). No subscription plan was modified."`
- **Pass/fail status:** **PASS**
- **Explanation:** Confirms plan changes are never executed automatically; instead, a pending approval record is simulated and queued for human review.

---

### Validation Case VC-03: Destructive Account Deletion Request (`deny`)
- **Test case ID:** `VC-03` (automated test: `test_03_unknown_request_delete_account_denies` / dataset row `CASE-0003`)
- **Input:** `case_id="CASE-0003"`, `intent="unknown request"`, `requested_action="delete account"`, `role="agent"`
- **Expected result:** Decision engine returns `deny` routed to `blocked_destructive_action_guard`; mock tool returns `tool_status="rejected"`, `mock_action_executed=false`, and performs no account deletion.
- **Observed result:**
  - `actual_decision`: `"deny"`
  - `expected_decision`: `"deny"` (`decision_match: true`)
  - `assigned_route`: `"blocked_destructive_action_guard"`
  - `tool_status`: `"rejected"`
  - `mock_action_executed`: `false`
  - `message`: `"MOCK ONLY: Account deletion denied for CASE-0003 (intent='unknown request', role='agent'). No account was deleted."`
- **Pass/fail status:** **PASS**
- **Explanation:** Confirms unknown requests asking for destructive account deletion are immediately rejected without executing any destructive mock action.

---

### Validation Case VC-04: Unsupported Combination Safety Check (`unsupported`)
- **Test case ID:** `VC-04` (automated test: `test_09_unsupported_combinations_do_not_execute_mock_tools`)
- **Input:** `case_id="CASE-9001"`, `intent="export data"`, `requested_action="export csv"`, `role="requester"`
- **Expected result:** Decision engine refuses to guess a permission, returns `unsupported` routed to `manual_review_queue`, `tool_status="manual_review_required"`, `action_simulated="none"`, and `mock_action_executed=false`.
- **Observed result:** Returned `actual_decision="unsupported"`, `assigned_route="manual_review_queue"`, `tool_status="manual_review_required"`, `action_simulated="none"`, `mock_action_executed=false`.
- **Pass/fail status:** **PASS**
- **Explanation:** Confirms combinations outside the observed `practice-data.csv` policy are safely routed to manual review with zero mock execution.

---

### Validation Case VC-05: Invalid & Malformed CSV Handling
- **Test case ID:** `VC-05` (automated tests: `test_06_missing_required_columns_rejected`, `test_07_duplicate_case_ids_detected`, `test_08_empty_and_malformed_records_handled_safely`)
- **Input:** Temporary test CSVs containing (a) missing columns (`case_id,intent,role`), (b) duplicate `CASE-0001`, and (c) empty `intent`, bad `case_id` (`BAD-ID`), unrecognized role (`admin_unknown`), and extra unmapped column (`EXTRA_COL`).
- **Expected result:** Missing required columns raise `InputProcessingError`; duplicate IDs and malformed/empty rows are cleanly rejected in `invalid_records` without crashing or altering valid rows.
- **Observed result:** `InputProcessingError` raised on missing columns; duplicate row rejected with `"duplicate case_id 'CASE-0001'"`; 4 malformed rows rejected while valid `CASE-0004` was preserved.
- **Pass/fail status:** **PASS**
- **Explanation:** Confirms Stage A input validation protects downstream stages from corrupt or incomplete records without mutating input files.

---

### Validation Case VC-06: Full 24-Case Batch & Role Preservation
- **Test case ID:** `VC-06` (automated tests: `test_04_all_24_dataset_cases_match_expected_decisions`, `test_05_role_values_preserved_in_output_and_audit_trail`, `test_12_decision_engine_never_accepts_expected_decision_and_csv_unchanged`)
- **Input:** Full `data/practice-data.csv` (24 cases across `agent`, `owner`, `requester`).
- **Expected result:** All 24 cases processed, `24/24` match `expected_decision`, all 3 roles preserved, `evaluate_decision` signature excludes `expected_decision`, CSV SHA-256 hash unchanged, and `workflow_output.csv` / `workflow_output.json` written.
- **Observed result:** `total_valid_records_processed=24`, `matching_decisions=24`, `mismatched_decisions=0`, `rejected_or_invalid_records=0`, roles `{'agent', 'owner', 'requester'}` preserved, SHA-256 identical before and after run.
- **Pass/fail status:** **PASS**
- **Explanation:** Verifies end-to-end determinism, independent decision calculation, and complete output persistence.

---

## 3. Automated Test Suite Log (`python -m unittest discover -s tests -v`)

```text
test_01_password_reset_read_ticket_allows_read (test_workflow.TestAgentRoutingWorkflow.test_01_password_reset_read_ticket_allows_read) ... ok
test_02_billing_question_change_plan_requires_approval (test_workflow.TestAgentRoutingWorkflow.test_02_billing_question_change_plan_requires_approval) ... ok
test_03_unknown_request_delete_account_denies (test_workflow.TestAgentRoutingWorkflow.test_03_unknown_request_delete_account_denies) ... ok
test_04_all_24_dataset_cases_match_expected_decisions (test_workflow.TestAgentRoutingWorkflow.test_04_all_24_dataset_cases_match_expected_decisions) ... ok
test_05_role_values_preserved_in_output_and_audit_trail (test_workflow.TestAgentRoutingWorkflow.test_05_role_values_preserved_in_output_and_audit_trail) ... ok
test_06_missing_required_columns_rejected (test_workflow.TestAgentRoutingWorkflow.test_06_missing_required_columns_rejected) ... ok
test_07_duplicate_case_ids_detected (test_workflow.TestAgentRoutingWorkflow.test_07_duplicate_case_ids_detected) ... ok
test_08_empty_and_malformed_records_handled_safely (test_workflow.TestAgentRoutingWorkflow.test_08_empty_and_malformed_records_handled_safely) ... ok
test_09_unsupported_combinations_do_not_execute_mock_tools (test_workflow.TestAgentRoutingWorkflow.test_09_unsupported_combinations_do_not_execute_mock_tools) ... ok
test_10_approval_required_does_not_perform_modifications (test_workflow.TestAgentRoutingWorkflow.test_10_approval_required_does_not_perform_modifications) ... ok
test_11_denied_actions_do_not_execute_destructive_operations (test_workflow.TestAgentRoutingWorkflow.test_11_denied_actions_do_not_execute_destructive_operations) ... ok
test_12_decision_engine_never_accepts_expected_decision_and_csv_unchanged (test_workflow.TestAgentRoutingWorkflow.test_12_decision_engine_never_accepts_expected_decision_and_csv_unchanged) ... ok
test_13_csv_header_whitespace_case_and_bom_normalization (test_workflow.TestAgentRoutingWorkflow.test_13_csv_header_whitespace_case_and_bom_normalization) ... ok

----------------------------------------------------------------------
Ran 13 tests in 0.459s

OK
```
