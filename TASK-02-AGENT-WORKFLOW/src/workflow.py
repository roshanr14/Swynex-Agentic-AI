"""Stage C & E: Local routing workflow orchestration and CSV/JSON output writer."""

from __future__ import annotations

import csv
import json
from dataclasses import asdict
from pathlib import Path
from typing import Any

from .decision_engine import DecisionResult, evaluate_decision
from .input_processor import (
    InvalidRecord,
    SupportCase,
    load_and_validate_cases,
    validate_single_case,
)
from .mock_tools import (
    mock_deny_account_deletion,
    mock_read_ticket,
    mock_request_plan_change_approval,
    mock_unsupported_operation,
)

OUTPUT_CSV_COLUMNS: tuple[str, ...] = (
    "case_id",
    "intent",
    "requested_action",
    "role",
    "expected_decision",
    "actual_decision",
    "decision_match",
    "tool_status",
    "assigned_route",
    "action_simulated",
    "mock_action_executed",
    "message",
    "timestamp",
)


def _select_and_run_mock_tool(
    case: SupportCase,
    decision_result: DecisionResult,
) -> dict[str, Any]:
    """Select the mock tool corresponding to the decision engine's output."""
    decision = decision_result.decision
    if decision == "allow read":
        return mock_read_ticket(case.case_id, case.intent, case.role)
    if decision == "require approval":
        return mock_request_plan_change_approval(case.case_id, case.intent, case.role)
    if decision == "deny":
        return mock_deny_account_deletion(case.case_id, case.intent, case.role)
    return mock_unsupported_operation(
        case.case_id,
        case.intent,
        case.requested_action,
        case.role,
    )


def process_single_case(raw_or_validated_case: SupportCase | dict[str, Any]) -> dict[str, Any]:
    """Process one case strictly through the 8-step routing pipeline:

    1. Receive a case
    2. Validate the case
    3. Extract intent, requested_action, and role
    4. Call the independent decision engine (without expected_decision)
    5. Select the appropriate mock tool behaviour
    6. Capture the mock tool response
    7. Produce a structured workflow result
    8. Record validation comparison against expected_decision
    """
    # Steps 1-2: Receive & validate
    if isinstance(raw_or_validated_case, SupportCase):
        case = raw_or_validated_case
    else:
        case = validate_single_case(raw_or_validated_case)

    # Step 3: Extract intent, requested_action, and role
    intent = case.intent
    requested_action = case.requested_action
    role = case.role

    # Step 4: Call independent decision engine (never passes expected_decision)
    decision_result = evaluate_decision(
        intent=intent,
        requested_action=requested_action,
        role=role,
    )

    # Steps 5-6: Select mock tool behaviour and capture response
    mock_response = _select_and_run_mock_tool(case, decision_result)

    # Steps 7-8: Structured result + post-hoc validation comparison
    decision_match = decision_result.decision == case.expected_decision

    return {
        "case_id": case.case_id,
        "intent": intent,
        "requested_action": requested_action,
        "role": role,
        "expected_decision": case.expected_decision,
        "actual_decision": decision_result.decision,
        "decision_match": decision_match,
        "tool_status": mock_response["tool_status"],
        "assigned_route": decision_result.assigned_route,
        "action_simulated": mock_response["action_simulated"],
        "mock_action_executed": mock_response["mock_action_executed"],
        "is_mock": mock_response["is_mock"],
        "message": mock_response["message"],
        "policy_reason": decision_result.policy_reason,
        "timestamp": mock_response["timestamp"],
    }


def _write_outputs(
    results: list[dict[str, Any]],
    summary: dict[str, Any],
    invalid_records: tuple[InvalidRecord, ...],
    output_dir: Path,
) -> tuple[Path, Path]:
    """Write workflow_output.csv and workflow_output.json inside output_dir."""
    output_dir.mkdir(parents=True, exist_ok=True)
    csv_out = output_dir / "workflow_output.csv"
    json_out = output_dir / "workflow_output.json"

    with csv_out.open("w", encoding="utf-8", newline="") as handle:
        writer = csv.DictWriter(handle, fieldnames=OUTPUT_CSV_COLUMNS)
        writer.writeheader()
        for row in results:
            writer.writerow({col: row[col] for col in OUTPUT_CSV_COLUMNS})

    payload = {
        "simulation_notice": (
            "LOCAL SIMULATION ONLY: All tool outputs are mock responses. "
            "No real accounts, plans, or production systems were modified."
        ),
        "summary": summary,
        "invalid_records": [asdict(rec) for rec in invalid_records],
        "results": results,
    }
    json_out.write_text(json.dumps(payload, indent=2), encoding="utf-8")

    return csv_out, json_out


def run_workflow(
    input_csv_path: Path | str,
    output_dir: Path | str,
) -> dict[str, Any]:
    """Run the full end-to-end local routing workflow on input_csv_path."""
    valid_cases, invalid_records = load_and_validate_cases(input_csv_path)

    results = [process_single_case(case) for case in valid_cases]

    total_processed = len(results)
    matched_count = sum(1 for item in results if item["decision_match"])
    mismatched_count = total_processed - matched_count
    rejected_count = len(invalid_records)

    decision_breakdown: dict[str, int] = {}
    for item in results:
        key = item["actual_decision"]
        decision_breakdown[key] = decision_breakdown.get(key, 0) + 1

    summary = {
        "input_file": str(Path(input_csv_path)),
        "total_valid_records_processed": total_processed,
        "matching_decisions": matched_count,
        "mismatched_decisions": mismatched_count,
        "rejected_or_invalid_records": rejected_count,
        "decision_breakdown": decision_breakdown,
    }

    csv_out, json_out = _write_outputs(
        results=results,
        summary=summary,
        invalid_records=invalid_records,
        output_dir=Path(output_dir),
    )

    return {
        "summary": summary,
        "invalid_records": [asdict(rec) for rec in invalid_records],
        "results": results,
        "output_files": {
            "csv": str(csv_out),
            "json": str(json_out),
        },
    }
