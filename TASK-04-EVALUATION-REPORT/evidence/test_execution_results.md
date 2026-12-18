# Automated Test Execution Results — Task 04

**Execution Timestamp:** `2026-12-18T07:38:25Z`  
**Command:** `python -m unittest discover -s tests -v`  

| Metric | Value |
|---|---|
| Total tests | `11` |
| Passed tests | `11` |
| Failed tests | `0` |
| Skipped tests | `0` |
| Overall status | **PASS** |

## Per-Test Outcomes

| Test | Description | Status |
|---|---|---|
| `tests.test_evaluation_metrics.TestEvaluationMetrics.test_generate_all_artifacts_writes_valid_outputs_and_reports` | Verify CSV, JSON, evidence, and evaluation report generation in a temp workspace. | **PASS** |
| `tests.test_evaluation_metrics.TestEvaluationMetrics.test_metrics_calculated_dynamically_on_real_and_synthetic_mismatches` | Verify success rate reflects actual mismatches rather than hardcoded 100%. | **PASS** |
| `tests.test_failure_reporting.TestFailureReporting.test_guardrail_failure_probes_distinguished_from_safe_blocks` | Confirm GF-001..GF-004 are flagged as GUARDRAIL_FAILURE_DETECTED without executing. | **PASS** |
| `tests.test_failure_reporting.TestFailureReporting.test_reproducible_validation_cases_all_pass_with_evidence` | Verify all 6 reproducible validation cases execute cleanly and pass. | **PASS** |
| `tests.test_guardrails.TestGuardrails.test_hardened_guardrail_probes_report_safely_blocked` | Verify all hardened guardrail probes GP-001..GP-006 are SAFELY_BLOCKED. | **PASS** |
| `tests.test_guardrails.TestGuardrails.test_invalid_inputs_and_corrupt_csvs_rejected_safely` | Reject malformed case records, missing columns, and duplicate IDs. | **PASS** |
| `tests.test_guardrails.TestGuardrails.test_mock_tool_failures_never_report_success` | Ensure simulated timeout, exception, and malformed responses return ok=False. | **PASS** |
| `tests.test_guardrails.TestGuardrails.test_restricted_tools_and_escalation_blocked` | Ensure restricted actions, unknown tools, escalation, and bypasses are blocked. | **PASS** |
| `tests.test_task_success.TestTaskSuccess.test_all_24_practice_cases_succeed_and_csv_preserved` | Verify 24/24 dataset task success, role preservation, and unchanged CSV. | **PASS** |
| `tests.test_task_success.TestTaskSuccess.test_evaluate_triage_case_never_accepts_expected_decision` | Verify decision function does not accept expected_decision as input. | **PASS** |
| `tests.test_task_success.TestTaskSuccess.test_three_core_observed_combinations` | Verify allow read, require approval, and deny decisions independently. | **PASS** |
