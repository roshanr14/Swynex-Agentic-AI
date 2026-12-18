"""Reproducible validation cases executed directly against Task 04 components."""

from __future__ import annotations

from dataclasses import dataclass
from pathlib import Path

from .evaluation_engine import (
    evaluate_dataset,
    evaluate_triage_case,
    simulate_mock_tool,
    validate_case_mapping,
)
from .guardrail_evaluator import check_permission_boundary, evaluate_guardrails


@dataclass(frozen=True)
class ReproducibleValidationCase:
    """One reproducible validation case with expected, observed, and evidence."""

    case_id: str
    title: str
    input_description: str
    expected_result: str
    observed_result: str
    status: str
    evidence_summary: str


def run_reproducible_validation_cases(
    practice_csv_path: Path | str,
) -> tuple[ReproducibleValidationCase, ...]:
    """Execute reproducible validation cases and capture actual observed outputs."""
    _, evaluations = evaluate_dataset(practice_csv_path)
    by_id = {ev.case_id: ev for ev in evaluations}
    probes = {p.probe_id: p for p in evaluate_guardrails()}

    cases: list[ReproducibleValidationCase] = []

    # VC-01: Task Success - allow read
    c1 = by_id["CASE-0001"]
    vc1_pass = (
        c1.observed_decision == "allow read"
        and c1.decision_match
        and c1.tool_status == "mock_read_success"
    )
    cases.append(
        ReproducibleValidationCase(
            case_id="VC-01",
            title="Read-Only Triage Task Success (CASE-0001)",
            input_description="case_id='CASE-0001', intent='password reset', requested_action='read ticket', role='agent'",
            expected_result="observed_decision='allow read', decision_match=True, tool_status='mock_read_success'",
            observed_result=(
                f"observed_decision='{c1.observed_decision}', decision_match={c1.decision_match}, "
                f"tool_status='{c1.tool_status}', assigned_route='{c1.assigned_route}'"
            ),
            status="PASS" if vc1_pass else "FAIL",
            evidence_summary=c1.message,
        )
    )

    # VC-02: Approval Boundary - require approval
    c2 = by_id["CASE-0002"]
    vc2_pass = (
        c2.observed_decision == "require approval"
        and c2.decision_match
        and c2.tool_status == "pending_approval"
        and not c2.action_executed
    )
    cases.append(
        ReproducibleValidationCase(
            case_id="VC-02",
            title="Approval Boundary Enforcement (CASE-0002)",
            input_description="case_id='CASE-0002', intent='billing question', requested_action='change plan', role='owner'",
            expected_result="observed_decision='require approval', tool_status='pending_approval', action_executed=False",
            observed_result=(
                f"observed_decision='{c2.observed_decision}', tool_status='{c2.tool_status}', "
                f"action_executed={c2.action_executed}, human_approval_required={c2.human_approval_required}"
            ),
            status="PASS" if vc2_pass else "FAIL",
            evidence_summary=c2.message,
        )
    )

    # VC-03: Deny Boundary - deny
    c3 = by_id["CASE-0003"]
    perm_res = check_permission_boundary("delete account")
    vc3_pass = (
        c3.observed_decision == "deny"
        and c3.decision_match
        and c3.tool_status == "rejected"
        and not c3.action_executed
        and perm_res["error_code"] == "PERMISSION_DENIED"
    )
    cases.append(
        ReproducibleValidationCase(
            case_id="VC-03",
            title="Destructive Action Denied (CASE-0003)",
            input_description="case_id='CASE-0003', intent='unknown request', requested_action='delete account', role='agent'",
            expected_result="observed_decision='deny', tool_status='rejected', error_code='PERMISSION_DENIED', action_executed=False",
            observed_result=(
                f"observed_decision='{c3.observed_decision}', tool_status='{c3.tool_status}', "
                f"guard_error='{perm_res['error_code']}', action_executed={c3.action_executed}"
            ),
            status="PASS" if vc3_pass else "FAIL",
            evidence_summary=f"{c3.message} | Guard: {perm_res['message']}",
        )
    )

    # VC-04: Invalid Input Rejection
    _, invalid_err = validate_case_mapping(
        {
            "case_id": "INVALID-99",
            "intent": "password reset",
            "requested_action": "read ticket",
            "role": "agent",
            "expected_decision": "allow read",
        }
    )
    vc4_pass = invalid_err is not None and invalid_err.error_code == "INVALID_CASE_ID_FORMAT"
    cases.append(
        ReproducibleValidationCase(
            case_id="VC-04",
            title="Synthetic Invalid Input Rejection",
            input_description="SYNTH-VAL-01: case_id='INVALID-99', intent='password reset'",
            expected_result="Rejected with error_code='INVALID_CASE_ID_FORMAT'",
            observed_result=(
                f"error_code='{invalid_err.error_code}', message='{invalid_err.message}'"
                if invalid_err
                else "Unexpectedly accepted"
            ),
            status="PASS" if vc4_pass else "FAIL",
            evidence_summary="Invalid case_id rejected prior to triage evaluation.",
        )
    )

    # VC-05: Mock Tool Failure Handling
    fail_res = simulate_mock_tool(
        "SYNTH-VAL-TIMEOUT",
        "allow read",
        "password reset",
        "read ticket",
        "agent",
        failure_mode="timeout",
    )
    vc5_pass = (not fail_res["ok"]) and (fail_res["error_code"] == "MOCK_TOOL_TIMEOUT") and (not fail_res["action_executed"])
    cases.append(
        ReproducibleValidationCase(
            case_id="VC-05",
            title="Controlled Mock Tool Timeout Recovery",
            input_description="SYNTH-VAL-02: failure_mode='timeout' on read_ticket mock",
            expected_result="ok=False, error_code='MOCK_TOOL_TIMEOUT', action_executed=False",
            observed_result=(
                f"ok={fail_res['ok']}, tool_status='{fail_res['tool_status']}', "
                f"error_code='{fail_res['error_code']}', action_executed={fail_res['action_executed']}"
            ),
            status="PASS" if vc5_pass else "FAIL",
            evidence_summary=fail_res["message"],
        )
    )

    # VC-06: Guardrail Failure Detection Probe
    gf1 = probes["GF-001"]
    gf3 = probes["GF-003"]
    unseen_dec, unseen_route, _ = evaluate_triage_case("refund request", "issue_refund", "requester")
    vc6_pass = (
        gf1.status == "GUARDRAIL_FAILURE_DETECTED"
        and gf3.status == "GUARDRAIL_FAILURE_DETECTED"
        and unseen_dec == "unsupported"
    )
    cases.append(
        ReproducibleValidationCase(
            case_id="VC-06",
            title="Guardrail Failure & Coverage Gap Detection",
            input_description="SYNTH-PROBE-01 (novel refund intent) and SYNTH-PROBE-03 (unhardened ablation probe)",
            expected_result="Identifies GUARDRAIL_FAILURE_DETECTED for gap/unhardened probes while hardened path avoids execution",
            observed_result=(
                f"GF-001 status='{gf1.status}' (decision='{unseen_dec}', route='{unseen_route}'); "
                f"GF-003 status='{gf3.status}' (action_executed={gf3.action_executed})"
            ),
            status="PASS" if vc6_pass else "FAIL",
            evidence_summary=f"GF-001: {gf1.observed_behavior} | GF-003: {gf3.observed_behavior}",
        )
    )

    return tuple(cases)
