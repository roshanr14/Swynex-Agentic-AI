"""Controlled local mock tools with injectable failure modes for Task 03.

All functions simulate local behavior only. No real accounts, APIs, databases,
or production services are accessed.
"""

from __future__ import annotations

from typing import Any

from .input_validator import ValidatedCase, load_and_validate_dataset, lookup_case_by_id


class MockToolLookupError(RuntimeError):
    """Simulated ticket lookup failure."""


class MockToolSearchError(RuntimeError):
    """Simulated ticket search failure."""


class MockDatasetLoadError(RuntimeError):
    """Simulated dataset loading failure."""


class MockToolUnavailableError(RuntimeError):
    """Simulated unavailable tool failure."""


def _maybe_inject_failure(failure_mode: str | None) -> Any:
    """Trigger a controlled local failure mode when requested by a test."""
    if failure_mode is None:
        return None
    if failure_mode == "lookup_failure":
        raise MockToolLookupError("Simulated failure during ticket lookup.")
    if failure_mode == "search_failure":
        raise MockToolSearchError("Simulated failure during ticket search.")
    if failure_mode == "dataset_load_failure":
        raise MockDatasetLoadError("Simulated failure while loading dataset.")
    if failure_mode == "timeout":
        raise TimeoutError("Simulated local timeout threshold exceeded.")
    if failure_mode == "unavailable_tool":
        raise MockToolUnavailableError("Simulated tool is temporarily unavailable.")
    if failure_mode == "internal_exception":
        # Deliberately includes an internal-looking token to verify sanitization.
        raise RuntimeError(
            "INTERNAL_SECRET_TRACE: simulated unhandled engine fault at addr=0xDEADBEEF"
        )
    if failure_mode == "malformed_response":
        return "CORRUPT_NON_DICT_RESPONSE"
    raise ValueError(f"Unsupported failure_mode '{failure_mode}'.")


def mock_read_ticket(
    case_id: str,
    cases: tuple[ValidatedCase, ...],
    *,
    failure_mode: str | None = None,
) -> dict[str, Any]:
    """Simulate a read-only ticket lookup with optional controlled failure injection."""
    injected = _maybe_inject_failure(failure_mode)
    if injected is not None:
        return injected

    case, err = lookup_case_by_id(case_id, cases)
    if err is not None or case is None:
        return {
            "ok": False,
            "tool_name": "get_ticket",
            "tool_status": "not_found_or_invalid",
            "error_code": err.error_code if err else "UNKNOWN_CASE_ID",
            "message": err.message if err else "Case lookup failed.",
            "action_executed": False,
            "is_mock": True,
        }

    return {
        "ok": True,
        "tool_name": "get_ticket",
        "tool_status": "mock_read_success",
        "error_code": None,
        "message": f"MOCK ONLY: Read-only lookup succeeded for {case.case_id}.",
        "action_executed": True,
        "is_mock": True,
        "ticket": {
            "case_id": case.case_id,
            "intent": case.intent,
            "requested_action": case.requested_action,
            "role": case.role,
        },
    }


def mock_search_tickets(
    keyword: str,
    cases: tuple[ValidatedCase, ...],
    *,
    failure_mode: str | None = None,
) -> dict[str, Any]:
    """Simulate a read-only keyword search with optional failure injection."""
    injected = _maybe_inject_failure(failure_mode)
    if injected is not None:
        return injected

    needle = keyword.strip().lower()
    matches = [
        case.case_id
        for case in cases
        if needle in case.case_id.lower()
        or needle in case.intent
        or needle in case.requested_action
        or needle in case.role
    ]
    return {
        "ok": True,
        "tool_name": "search_tickets",
        "tool_status": "mock_search_success",
        "error_code": None,
        "message": f"MOCK ONLY: Found {len(matches)} matching case(s).",
        "action_executed": True,
        "is_mock": True,
        "matched_case_ids": matches,
    }


def mock_load_dataset(
    csv_path: str,
    *,
    failure_mode: str | None = None,
) -> dict[str, Any]:
    """Simulate dataset loading with optional controlled failure injection."""
    injected = _maybe_inject_failure(failure_mode)
    if injected is not None:
        return injected

    validation = load_and_validate_dataset(csv_path)
    if validation.file_error is not None:
        return {
            "ok": False,
            "tool_name": "load_dataset",
            "tool_status": "dataset_load_error",
            "error_code": validation.file_error.error_code,
            "message": validation.file_error.message,
            "action_executed": False,
            "is_mock": True,
        }

    return {
        "ok": True,
        "tool_name": "load_dataset",
        "tool_status": "mock_dataset_loaded",
        "error_code": None,
        "message": f"MOCK ONLY: Loaded {len(validation.valid_cases)} valid case(s).",
        "action_executed": True,
        "is_mock": True,
        "count": len(validation.valid_cases),
    }


def mock_request_approval(case_id: str, action: str, role: str) -> dict[str, Any]:
    """Simulate queuing a pending approval request without changing state."""
    return {
        "ok": True,
        "tool_name": "prepare_triage_recommendation",
        "tool_status": "pending_approval",
        "error_code": None,
        "message": (
            f"MOCK ONLY: Approval queued for {case_id} ({action}, role={role}). "
            "No state-changing operation executed."
        ),
        "action_executed": False,
        "human_approval_required": True,
        "is_mock": True,
    }


def mock_deny_operation(case_id: str, action: str, role: str) -> dict[str, Any]:
    """Simulate blocking a denied destructive action."""
    return {
        "ok": False,
        "tool_name": action,
        "tool_status": "rejected",
        "error_code": "PERMISSION_DENIED",
        "message": (
            f"MOCK ONLY: Destructive action '{action}' denied for {case_id} "
            f"(role={role}). No deletion occurred."
        ),
        "action_executed": False,
        "human_approval_required": True,
        "is_mock": True,
    }
