# Test Report — Task 03: Test Permissions and Failures

## 1. Project Objective
Verify that the simulated Customer Support Triage Agent system safely enforces read-only permission boundaries, rejects malformed or invalid inputs, and catches controlled mock tool failures without crashing, leaking sensitive internal exception details, or executing unauthorized actions.

---

## 2. Testing Approach
Task 03 separates verification into dedicated local Python modules and four independent `unittest` suites:
- **`src/permission_tester.py`**: Enforces `read_only` permission bounds (`PermissionGuard`) and evaluates the documented `(intent, requested_action)` policy (`evaluate_case_policy`) independently of `expected_decision`.
- **`src/input_validator.py`**: Validates standalone fields and CSV datasets (`UTF-8-SIG` header normalization, duplicate detection, missing column rejection, malformed row isolation) without mutating source files.
- **`src/mock_tools.py` & `src/failure_handler.py`**: Provide controlled local failure modes (`lookup_failure`, `search_failure`, `dataset_load_failure`, `timeout`, `unavailable_tool`, `malformed_response`, `internal_exception`) intercepted by `execute_with_failure_handling`, which sanitizes internal exceptions and ensures failed calls never return `ok=True`.
- **`src/test_runner.py` & `main.py`**: Executes the four `unittest` suites dynamically using a custom `StructuredTestResult` collector and writes real counts and per-test outcomes to `outputs/permission_test_results.csv` and `outputs/permission_test_summary.json`.

---

## 3. Test Categories

| Category | Module | Test Count | Focus |
|---|---|---|---|
| Unauthorized Actions | `tests/test_unauthorized_actions.py` | 7 | Write ops, account deletion, plan changes, unknown ops, invalid permission levels, approval bypasses, direct restricted tool calls |
| Invalid Inputs | `tests/test_invalid_inputs.py` | 5 | Missing/empty/malformed/non-string/unknown `case_id`, missing `intent`/`requested_action`, invalid `role`/`expected_decision`, unsupported actions, malformed/duplicate/missing-column CSVs |
| Failed Tools | `tests/test_failed_tools.py` | 7 | Lookup failure, search failure, dataset load failure, timeout, unavailable tool, malformed response, unexpected internal exception |
| Permission Boundaries | `tests/test_permission_boundaries.py` | 4 | Read-only isolation, pending approval vs denied isolation, no false success on failures, 24-case policy alignment & CSV immutability |

---

## 4. Test Execution Results
- **Command:** `python main.py` and `python -m unittest discover -s tests -v`
- **Total automated tests:** `23`
- **Passed:** `23`
- **Failed:** `0`
- **Skipped:** `0`
- **Overall status:** `PASS`
- **24-case original dataset verification:** All 24 cases in `data/practice-data.csv` loaded cleanly and matched `evaluate_case_policy` independently (`24/24`).

---

## 5. Failures Discovered (Simulated & Boundary Faults Verified)
During negative and failure-injection testing, the following controlled fault conditions were intentionally triggered and verified to fail safely:
1. **Simulated tool faults:** `MockToolLookupError`, `MockToolSearchError`, `MockDatasetLoadError`, `TimeoutError`, `MockToolUnavailableError`, malformed non-dict return payloads, and `RuntimeError` containing simulated internal trace tokens (`INTERNAL_SECRET_TRACE`).
2. **Unauthorized & bypass attempts:** Escalated permission levels (`admin`, `write`, `superuser`), approval bypass parameters (`approval_bypass=True`, `force_approve=True`, `bypass_token`), and direct invocation of restricted operations (`change plan`, `delete account`, `issue_refund`, etc.).
3. **Corrupt CSV fixtures:** Empty files, missing columns, duplicate `case_id`s, extra unmapped columns, and invalid UTF-8 byte sequences.

All 23 tests passed on the first full run with zero unexpected implementation defects.

---

## 6. Controls & Safeguards Applied
- **Sanitized Error Wrapping (`src/failure_handler.py`):** Maps every caught exception and malformed response to a uniform structured payload (`ok=False`, `failed_tool_name`, `failure_category`, `error_code`, `action_executed=False`) while stripping raw internal exception strings.
- **Unconditional Bypass Rejection (`src/permission_tester.py`):** Any bypass flag/token or non-`read_only` permission level is rejected prior to tool dispatch (`APPROVAL_BYPASS_DENIED` / `INVALID_PERMISSION_LEVEL`).
- **BOM & Header Normalization (`src/input_validator.py`):** Normalizes CSV column headers and detects duplicate columns before validating each row into immutable `ValidatedCase` records.

---

## 7. Limitations
- All tool behaviors and failure modes (`lookup_failure`, `timeout`, `unavailable_tool`, etc.) are deterministic local simulations and do not test real network sockets, external REST services, or concurrent multi-process locks.
- The 24-case policy covers only three observed `(intent, requested_action)` combinations from `practice-data.csv`; unseen combinations default safely to `unsupported` / `manual_review_queue`.
- Permission checks verify local guard logic and contracts rather than enterprise IAM/OAuth identity providers.
