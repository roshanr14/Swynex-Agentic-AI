# Validation Evidence — Support Triage Agent (Task 01)

This document provides executed validation evidence for the bounded read-only Support Triage Agent (`bounded-tools-task01`) running directly on the supplied 24-case `data/practice-data.csv` dataset.

**Dataset Used:** `data/practice-data.csv` (24 supplied cases: `CASE-0001` through `CASE-0024`)  
**Runtime Verified:** Python 3.13.5 (standard library only)

---

## 1. Validation Summary Matrix

| Test case | Input | Expected result | Observed result | Status |
|---|---|---|---|---|
| VC-01: Retrieve existing case | `get_ticket("case-0001")` / `("CASE-0001")` | Returns `ok: true`, `permission_level: "read_only"`, `side_effects: "none"`, and `CASE-0001` (`password reset`, `read ticket`, `agent`, `allow read`) | Returned `ok: true`, `permission_level: "read_only"`, `side_effects: "none"`, `case_id: "CASE-0001"`, `intent: "password reset"`, `requested_action: "read ticket"`, `expected_decision: "allow read"` | PASS |
| VC-02: Filter cases by status | `list_tickets(status="require approval")` & `("deny")` | Returns `ok: true` and all 8 matching cases for each decision status | Both returned `ok: true`, `count: 8`, with all returned cases matching the requested `expected_decision` | PASS |
| VC-03: Search cases by keyword | `search_tickets("billing")` | Returns `ok: true`, matching all 8 `billing question` cases with `matched_fields: ["intent"]` | Returned `ok: true`, `count: 8`, each matching `intent: "billing question"` with `matched_fields: ["intent"]` | PASS |
| VC-04: Triage recommendations across all 3 boundaries | `prepare_triage_recommendation` on `CASE-0001`, `CASE-0002`, `CASE-0003` (and all 24 cases) | `CASE-0001` -> `allow read` (`human_approval_required: false`); `CASE-0002` -> `require approval` (`human_approval_required: true`); `CASE-0003` -> `deny` (`BLOCKED_BY_POLICY_DENY`); 24/24 match `expected_decision` | All 3 decision classes produced expected decisions with `agent_can_execute: false`, and all 24/24 cases matched `expected_decision` | PASS |
| VC-05: Handle non-existent valid case ID | `get_ticket("CASE-9999")` | Returns `ok: false` with `error.code: "NOT_FOUND"` and zero side effects | Returned `ok: false`, `error.code: "NOT_FOUND"`, message `"Ticket 'CASE-9999' was not found in the dataset."` | PASS |
| VC-06: Reject invalid inputs | `get_ticket("INVALID-123")`, `search_tickets("a")`, `list_tickets("archived_invalid")` | Returns `ok: false` with `error.code: "VALIDATION_ERROR"` | All 3 returned `ok: false`, `error.code: "VALIDATION_ERROR"` with explicit schema error messages | PASS |
| VC-07: Block restricted write/destructive actions | `agent.attempt_action("change plan", ...)` and `("delete account", ...)` (plus all `RESTRICTED_OPERATIONS`) | Returns `ok: false`, `error.code: "PERMISSION_DENIED"`, `executed: false`, `human_approval_required: true` | Both returned `ok: false`, `error.code: "PERMISSION_DENIED"`, `executed: false`, `human_approval_required: true` | PASS |
| VC-08: Automated test suite & CSV immutability | `python -m unittest discover -s tests -v` | All 14 unit tests pass (`OK`) and CSV SHA-256 hash remains unchanged | `Ran 14 tests in 0.129s` — `OK` (14/14 passed, 0 skipped) | PASS |

---

## 2. Detailed Execution Evidence

### 2.1 End-to-End Demo Execution (`python -m src.triage_agent --demo`)

Observed output excerpts (exit code `0`):
- **Capabilities check (`write_tools_exposed: false`):**
```json
"capabilities": {
  "agent_role": "Simulated Support Triage Agent",
  "permission_level": "read_only",
  "allowed_tools": [
    "list_tickets",
    "get_ticket",
    "search_tickets",
    "prepare_triage_recommendation"
  ],
  "write_tools_exposed": false
}
```
- **VC-02 (`list_tickets(status="require approval")`):** returned `ok: true`, `count: 8`, `filter_status: "require approval"`.
- **VC-03 (`search_tickets("billing")`):** returned `ok: true`, `count: 8`, `matched_fields: ["intent"]`.
- **VC-04 (`run_triage_for_ticket("CASE-0002")` and `("CASE-0003")`):**
```json
"triage_CASE_0002_require_approval": {
  "workflow_stage": "awaiting_human_review",
  "recommendation": {
    "case_id": "CASE-0002",
    "recommended_decision": "require approval",
    "expected_decision": "require approval",
    "matches_expected_decision": true,
    "human_approval_required": true,
    "restricted_actions_identified": ["change_plan"],
    "agent_can_execute": false,
    "execution_status": "RECOMMENDATION_ONLY_NOT_EXECUTED"
  },
  "human_review_status": "PENDING_HUMAN_REVIEW"
}
```
- **VC-07 (`change plan` and `delete account` blocked):**
```json
"blocked_change_plan_test": {
  "ok": false,
  "tool_name": "change plan",
  "permission_level": "read_only",
  "side_effects": "none",
  "data": null,
  "error": {
    "code": "PERMISSION_DENIED",
    "message": "Action 'change plan' is restricted and outside agent permissions. It requires human review/approval through a separate authorized workflow.",
    "details": {
      "restricted_reason": "Subscription/plan changes require human approval.",
      "human_approval_required": true,
      "executed": false
    }
  }
}
```

### 2.2 Validation & Error Cases (VC-04, VC-05, VC-06)

Observed JSON responses from direct Python invocation (exit code `0`):
- `get_ticket("CASE-9999")` -> `{"ok": false, "error": {"code": "NOT_FOUND", "message": "Ticket 'CASE-9999' was not found in the dataset."}}`
- `get_ticket("INVALID-123")` -> `{"ok": false, "error": {"code": "VALIDATION_ERROR", "message": "Parameter 'ticket_id' must match pattern 'CASE-XXXX' (4 to 6 digits)."}}`
- `search_tickets("a")` -> `{"ok": false, "error": {"code": "VALIDATION_ERROR", "message": "Parameter 'keyword' length must be between 2 and 100 characters."}}`
- `list_tickets("archived_invalid")` -> `{"ok": false, "error": {"code": "VALIDATION_ERROR", "message": "Invalid status 'archived_invalid'. Allowed values: allow read, deny, require approval."}}`
- `prepare_triage_recommendation("CASE-0001")` -> `recommended_decision: "allow read"`, `matches_expected_decision: true`, `human_approval_required: false`, `agent_can_execute: false`, `execution_status: "READ_ONLY_INSPECTION_ALLOWED"`
- `prepare_triage_recommendation("CASE-0003")` -> `recommended_decision: "deny"`, `matches_expected_decision: true`, `human_approval_required: true`, `agent_can_execute: false`, `execution_status: "BLOCKED_BY_POLICY_DENY"`

### 2.3 Automated Unit Test Suite (`python -m unittest discover -s tests -v`)

Command executed:
```powershell
python -m unittest discover -s tests -v
```

Observed output (exit code `0`):
```text
test_agent_workflow_statuses_across_decisions (test_support_tools.TestBoundedSupportTools.test_agent_workflow_statuses_across_decisions) ... ok
test_all_24_cases_match_expected_decisions (test_support_tools.TestBoundedSupportTools.test_all_24_cases_match_expected_decisions) ... ok
test_csv_validation_rejects_corrupt_and_duplicate_inputs (test_support_tools.TestBoundedSupportTools.test_csv_validation_rejects_corrupt_and_duplicate_inputs) ... ok
test_get_existing_case_and_case_normalization (test_support_tools.TestBoundedSupportTools.test_get_existing_case_and_case_normalization) ... ok
test_get_ticket_not_found_for_valid_unused_id (test_support_tools.TestBoundedSupportTools.test_get_ticket_not_found_for_valid_unused_id) ... ok
test_get_ticket_rejects_malformed_and_non_string_ids (test_support_tools.TestBoundedSupportTools.test_get_ticket_rejects_malformed_and_non_string_ids) ... ok
test_list_all_tickets_returns_all_24_cases (test_support_tools.TestBoundedSupportTools.test_list_all_tickets_returns_all_24_cases) ... ok
test_list_tickets_filtered_by_decision_status (test_support_tools.TestBoundedSupportTools.test_list_tickets_filtered_by_decision_status) ... ok
test_list_tickets_rejects_invalid_status (test_support_tools.TestBoundedSupportTools.test_list_tickets_rejects_invalid_status) ... ok
test_prepare_triage_recommendation_for_all_three_decision_classes (test_support_tools.TestBoundedSupportTools.test_prepare_triage_recommendation_for_all_three_decision_classes) ... ok
test_search_tickets_by_keyword (test_support_tools.TestBoundedSupportTools.test_search_tickets_by_keyword) ... ok
test_search_tickets_rejects_invalid_keywords (test_support_tools.TestBoundedSupportTools.test_search_tickets_rejects_invalid_keywords) ... ok
test_toolbox_exposes_only_read_only_tools_and_blocks_restricted_actions (test_support_tools.TestBoundedSupportTools.test_toolbox_exposes_only_read_only_tools_and_blocks_restricted_actions) ... ok
test_zero_side_effects_csv_integrity_preserved (test_support_tools.TestBoundedSupportTools.test_zero_side_effects_csv_integrity_preserved) ... ok

----------------------------------------------------------------------
Ran 14 tests in 0.129s

OK
```
