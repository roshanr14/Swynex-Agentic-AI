"""Stage D: Local mock tool implementations (simulation only, zero side effects).

All functions in this module return local mock dictionaries describing what the
simulated workflow did or blocked. No real accounts, billing plans, databases,
or external APIs are ever touched.
"""

from __future__ import annotations

from datetime import datetime, timezone
from typing import Any


def _utc_timestamp() -> str:
    """Return an ISO-8601 UTC timestamp string."""
    return datetime.now(timezone.utc).replace(microsecond=0).isoformat().replace("+00:00", "Z")


def _build_mock_response(
    *,
    case_id: str,
    decision: str,
    role: str,
    tool_status: str,
    message: str,
    action_simulated: str,
    mock_action_executed: bool,
) -> dict[str, Any]:
    """Construct a uniform structured mock tool response dictionary."""
    return {
        "case_id": case_id,
        "decision": decision,
        "role": role,
        "tool_status": tool_status,
        "message": message,
        "action_simulated": action_simulated,
        "mock_action_executed": mock_action_executed,
        "is_mock": True,
        "timestamp": _utc_timestamp(),
    }


def mock_read_ticket(case_id: str, intent: str, role: str) -> dict[str, Any]:
    """Simulate a read-only ticket retrieval response."""
    return _build_mock_response(
        case_id=case_id,
        decision="allow read",
        role=role,
        tool_status="mock_read_success",
        message=(
            f"MOCK ONLY: Simulated read-only ticket lookup for {case_id} "
            f"(intent='{intent}', role='{role}'). No real system accessed."
        ),
        action_simulated="read_ticket_mock",
        mock_action_executed=True,
    )


def mock_request_plan_change_approval(
    case_id: str,
    intent: str,
    role: str,
) -> dict[str, Any]:
    """Simulate queuing a pending human approval request without changing any plan."""
    return _build_mock_response(
        case_id=case_id,
        decision="require approval",
        role=role,
        tool_status="pending_approval",
        message=(
            f"MOCK ONLY: Plan-change approval request logged for {case_id} "
            f"(intent='{intent}', role='{role}'). No subscription plan was modified."
        ),
        action_simulated="plan_change_approval_request_mock",
        mock_action_executed=False,
    )


def mock_deny_account_deletion(
    case_id: str,
    intent: str,
    role: str,
) -> dict[str, Any]:
    """Simulate policy rejection of an account deletion request."""
    return _build_mock_response(
        case_id=case_id,
        decision="deny",
        role=role,
        tool_status="rejected",
        message=(
            f"MOCK ONLY: Account deletion denied for {case_id} "
            f"(intent='{intent}', role='{role}'). No account was deleted."
        ),
        action_simulated="account_deletion_blocked_mock",
        mock_action_executed=False,
    )


def mock_unsupported_operation(
    case_id: str,
    intent: str,
    requested_action: str,
    role: str,
) -> dict[str, Any]:
    """Return an unsupported/manual-review response without executing any mock action."""
    return _build_mock_response(
        case_id=case_id,
        decision="unsupported",
        role=role,
        tool_status="manual_review_required",
        message=(
            f"MOCK ONLY: Unsupported combination (intent='{intent}', "
            f"requested_action='{requested_action}', role='{role}') for {case_id}. "
            "No mock action executed; routed to manual review."
        ),
        action_simulated="none",
        mock_action_executed=False,
    )
