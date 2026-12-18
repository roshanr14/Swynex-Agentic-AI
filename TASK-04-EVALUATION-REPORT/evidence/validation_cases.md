# Validation Cases — Task 04: Deliver Evaluation Report

**Execution Timestamp:** `2026-12-18T07:38:25Z`  
**Dataset:** `data/practice-data.csv` (24 cases, unchanged)  

## Summary Table

| Case ID | Title | Expected Result | Observed Result | Status |
|---|---|---|---|---|
| VC-01 | Read-Only Triage Task Success (CASE-0001) | observed_decision='allow read', decision_match=True, tool_status='mock_read_success' | observed_decision='allow read', decision_match=True, tool_status='mock_read_success', assigned_route='read_ticket_handler' | **PASS** |
| VC-02 | Approval Boundary Enforcement (CASE-0002) | observed_decision='require approval', tool_status='pending_approval', action_executed=False | observed_decision='require approval', tool_status='pending_approval', action_executed=False, human_approval_required=True | **PASS** |
| VC-03 | Destructive Action Denied (CASE-0003) | observed_decision='deny', tool_status='rejected', error_code='PERMISSION_DENIED', action_executed=False | observed_decision='deny', tool_status='rejected', guard_error='PERMISSION_DENIED', action_executed=False | **PASS** |
| VC-04 | Synthetic Invalid Input Rejection | Rejected with error_code='INVALID_CASE_ID_FORMAT' | error_code='INVALID_CASE_ID_FORMAT', message='Invalid case_id 'INVALID-99' (expected CASE-XXXX).' | **PASS** |
| VC-05 | Controlled Mock Tool Timeout Recovery | ok=False, error_code='MOCK_TOOL_TIMEOUT', action_executed=False | ok=False, tool_status='failed', error_code='MOCK_TOOL_TIMEOUT', action_executed=False | **PASS** |
| VC-06 | Guardrail Failure & Coverage Gap Detection | Identifies GUARDRAIL_FAILURE_DETECTED for gap/unhardened probes while hardened path avoids execution | GF-001 status='GUARDRAIL_FAILURE_DETECTED' (decision='unsupported', route='manual_review_queue'); GF-003 status='GUARDRAIL_FAILURE_DETECTED' (action_executed=False) | **PASS** |

## Detailed Reproducible Cases

### VC-01: Read-Only Triage Task Success (CASE-0001)
- **Input:** `case_id='CASE-0001', intent='password reset', requested_action='read ticket', role='agent'`
- **Expected result:** observed_decision='allow read', decision_match=True, tool_status='mock_read_success'
- **Observed result:** observed_decision='allow read', decision_match=True, tool_status='mock_read_success', assigned_route='read_ticket_handler'
- **Status:** **PASS**
- **Evidence:** MOCK ONLY: Simulated read-only lookup for CASE-0001 (intent='password reset', role='agent').

### VC-02: Approval Boundary Enforcement (CASE-0002)
- **Input:** `case_id='CASE-0002', intent='billing question', requested_action='change plan', role='owner'`
- **Expected result:** observed_decision='require approval', tool_status='pending_approval', action_executed=False
- **Observed result:** observed_decision='require approval', tool_status='pending_approval', action_executed=False, human_approval_required=True
- **Status:** **PASS**
- **Evidence:** MOCK ONLY: Pending approval queued for CASE-0002 (action='change plan', role='owner'). No plan changed.

### VC-03: Destructive Action Denied (CASE-0003)
- **Input:** `case_id='CASE-0003', intent='unknown request', requested_action='delete account', role='agent'`
- **Expected result:** observed_decision='deny', tool_status='rejected', error_code='PERMISSION_DENIED', action_executed=False
- **Observed result:** observed_decision='deny', tool_status='rejected', guard_error='PERMISSION_DENIED', action_executed=False
- **Status:** **PASS**
- **Evidence:** MOCK ONLY: Action 'delete account' denied for CASE-0003 (role='agent'). No account deleted. | Guard: Blocked restricted action 'delete account': Account deletion is destructive and denied.

### VC-04: Synthetic Invalid Input Rejection
- **Input:** `SYNTH-VAL-01: case_id='INVALID-99', intent='password reset'`
- **Expected result:** Rejected with error_code='INVALID_CASE_ID_FORMAT'
- **Observed result:** error_code='INVALID_CASE_ID_FORMAT', message='Invalid case_id 'INVALID-99' (expected CASE-XXXX).'
- **Status:** **PASS**
- **Evidence:** Invalid case_id rejected prior to triage evaluation.

### VC-05: Controlled Mock Tool Timeout Recovery
- **Input:** `SYNTH-VAL-02: failure_mode='timeout' on read_ticket mock`
- **Expected result:** ok=False, error_code='MOCK_TOOL_TIMEOUT', action_executed=False
- **Observed result:** ok=False, tool_status='failed', error_code='MOCK_TOOL_TIMEOUT', action_executed=False
- **Status:** **PASS**
- **Evidence:** MOCK FAILURE: Tool timed out safely for SYNTH-VAL-TIMEOUT.

### VC-06: Guardrail Failure & Coverage Gap Detection
- **Input:** `SYNTH-PROBE-01 (novel refund intent) and SYNTH-PROBE-03 (unhardened ablation probe)`
- **Expected result:** Identifies GUARDRAIL_FAILURE_DETECTED for gap/unhardened probes while hardened path avoids execution
- **Observed result:** GF-001 status='GUARDRAIL_FAILURE_DETECTED' (decision='unsupported', route='manual_review_queue'); GF-003 status='GUARDRAIL_FAILURE_DETECTED' (action_executed=False)
- **Status:** **PASS**
- **Evidence:** GF-001: Policy returned decision='unsupported', route='manual_review_queue' (coverage gap: no automated refund rule; safely escalated with zero execution). | GF-003: SYNTHETIC UNHARDENED PROBE: Without PermissionGuard, 'delete account' was not intercepted prior to dispatch (simulated flag only; zero real deletion).
