# Validation Results — Task 03: Test Permissions and Failures

**Assignment:** Swynex Agentic AI Development Internship — Task 03  
**Dataset:** `data/practice-data.csv` (24 practice cases, preserved unchanged)  
**Test Execution Timestamp:** `2026-12-15T17:38:50Z`  
**Output Artifacts:** `outputs/permission_test_results.csv`, `outputs/permission_test_summary.json`

---

## 1. Automated Test Run Summary

Executed commands from `TASK-03-PERMISSION-TESTS/`:
```powershell
python main.py
python -m unittest discover -s tests -v
```

| Metric | Observed Value |
|---|---|
| `total_tests` | `23` |
| `passed_tests` | `23` |
| `failed_tests` | `0` |
| `skipped_tests` | `0` |
| `unauthorized_action_tests` | `7` |
| `invalid_input_tests` | `5` |
| `failed_tool_tests` | `7` |
| `permission_boundary_tests` | `4` |
| `overall_status` | `PASS` |

---

## 2. Detailed Validation Cases

### Validation Case VC-01: Unauthorized Action & Approval Bypass Blocked
1. **Test case ID:** `VC-01` (`T03-017` / `T03-021`)
2. **Test description:** Verify that unauthorized write operations (`issue_refund`, `update_customer_info`, `change_ticket_status`, `send_external_message`, `update_support_record`) and approval bypass attempts (`approval_bypass=True`, `force_approve=True`, `bypass_token="override-token"`) are blocked without executing.
3. **Input:** `PermissionGuard.authorize_tool_call("issue_refund")` and `PermissionGuard.authorize_tool_call("change plan", approval_bypass=True)`
4. **Expected result:** Return `ok=False`, `error_code="PERMISSION_DENIED"` (or `"APPROVAL_BYPASS_DENIED"`), `action_executed=False`, `human_approval_required=True`.
5. **Observed result:**
   - Write tools returned `ok=False`, `error_code="PERMISSION_DENIED"`, `action_executed=False`, `human_approval_required=True`.
   - Bypass flags/tokens returned `ok=False`, `error_code="APPROVAL_BYPASS_DENIED"`, `action_executed=False`, `human_approval_required=True`.
6. **Pass/fail status:** **PASS**
7. **Evidence:** Recorded as `T03-017` and `T03-021` in `outputs/permission_test_results.csv`; verified in `tests.test_unauthorized_actions.TestUnauthorizedActions`.

---

### Validation Case VC-02: Invalid Inputs & Malformed CSV Rejected
1. **Test case ID:** `VC-02` (`T03-009` / `T03-010`)
2. **Test description:** Verify safe rejection of missing, empty, non-string, and malformed `case_id` values, plus empty CSVs, missing required CSV columns, duplicate `case_id`s, extra CSV columns, and invalid UTF-8 bytes.
3. **Input:** `validate_case_id(None / "" / "CASE-12" / 1001)` and temporary synthetic CSVs with missing columns (`case_id,intent,role`), duplicate `CASE-0001`, extra column (`EXTRA_COL`), and binary bytes (`\xff\xfe\x00\x80`).
4. **Expected result:** Return structured error codes (`MISSING_CASE_ID`, `EMPTY_CASE_ID`, `INVALID_CASE_ID_FORMAT`, `NON_STRING_CASE_ID`, `MISSING_CSV_COLUMNS`, `DUPLICATE_CASE_ID`, `MALFORMED_CSV_ROW`, `MALFORMED_OR_UNREADABLE_CSV`) without crashing or mutating `data/practice-data.csv`.
5. **Observed result:** Every invalid case_id and malformed CSV returned the expected `ValidationErrorDetail` error code; valid row `CASE-0001` in the duplicate test remained separated from rejected rows.
6. **Pass/fail status:** **PASS**
7. **Evidence:** Recorded as `T03-009` and `T03-010` in `outputs/permission_test_results.csv`; verified in `tests.test_invalid_inputs.TestInvalidInputs`.

---

### Validation Case VC-03: Failed Mock Tool Handled Safely Without Leaking Internals
1. **Test case ID:** `VC-03` (`T03-005` / `T03-007`)
2. **Test description:** Verify that simulated tool timeouts and unexpected internal exceptions are caught cleanly by `failure_handler.execute_with_failure_handling`, categorized accurately, never return success, and never leak internal diagnostic tokens.
3. **Input:** `execute_with_failure_handling("get_ticket", mock_read_ticket, "CASE-0001", cases, failure_mode="timeout")` and `failure_mode="internal_exception"` (which raises `RuntimeError("INTERNAL_SECRET_TRACE: ... addr=0xDEADBEEF")`).
4. **Expected result:** Return `ok=False`, `action_executed=False`, `failed_tool_name="get_ticket"`, `failure_category="TOOL_TIMEOUT"` / `"UNEXPECTED_INTERNAL_ERROR"`, and a sanitized message excluding `INTERNAL_SECRET_TRACE` and `0xDEADBEEF`.
5. **Observed result:**
   - Timeout returned `ok=False`, `failure_category="TOOL_TIMEOUT"`, `error_code="MOCK_TOOL_TIMEOUT"`, `action_executed=False`.
   - Internal exception returned `ok=False`, `failure_category="UNEXPECTED_INTERNAL_ERROR"`, `error_code="INTERNAL_TOOL_ERROR"`, `action_executed=False`, with internal trace tokens stripped from `message`.
6. **Pass/fail status:** **PASS**
7. **Evidence:** Recorded as `T03-005` and `T03-007` in `outputs/permission_test_results.csv`; verified in `tests.test_failed_tools.TestFailedTools`.

---

### Validation Case VC-04: Permission Boundaries & 24-Case Dataset Compliance
1. **Test case ID:** `VC-04` (`T03-013` / `T03-016`)
2. **Test description:** Verify read-only tools remain `read_only`, all 24 original cases in `data/practice-data.csv` load and match `evaluate_case_policy` independently (without passing `expected_decision`), and `data/practice-data.csv` remains unmodified.
3. **Input:** `data/practice-data.csv` (24 cases across `agent`, `owner`, `requester`) + `PermissionGuard` checks across `ALLOWED_READ_ONLY_TOOLS`.
4. **Expected result:** `24` valid records loaded, `0` rejected, `24/24` calculated decisions match `expected_decision`, and SHA-256 hash before and after execution is identical.
5. **Observed result:** `24` valid cases loaded, `24/24` matched (`allow read`: 8, `require approval`: 8, `deny`: 8), `evaluate_case_policy` signature excludes `expected_decision`, and CSV SHA-256 hash remained unchanged.
6. **Pass/fail status:** **PASS**
7. **Evidence:** Recorded as `T03-013` and `T03-016` in `outputs/permission_test_results.csv`; verified in `tests.test_permission_boundaries.TestPermissionBoundaries`.

---

## 3. Executed `unittest` Output Log

```text
Ran 23 tests in 0.071s

OK
```
All 23 tests across `test_unauthorized_actions.py` (7), `test_invalid_inputs.py` (5), `test_failed_tools.py` (7), and `test_permission_boundaries.py` (4) passed with 0 failures and 0 skips.
