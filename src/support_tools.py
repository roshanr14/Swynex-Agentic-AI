"""Read-only bounded tools for the simulated Support Triage Agent.

Built directly around the supplied practice-data.csv schema:
    case_id, intent, requested_action, role, expected_decision

Implements strict read-only tools, CSV schema/content validation,
standardized tool responses, and explicit approval/permission boundaries.
No write-capable, mutation, or external-communication tools are implemented
or exposed to the agent.
"""

from __future__ import annotations

import csv
import re
from dataclasses import dataclass
from pathlib import Path
from types import MappingProxyType
from typing import Any, Callable

PERMISSION_LEVEL: str = "read_only"
NO_SIDE_EFFECTS: str = "none"

PROJECT_ROOT = Path(__file__).resolve().parent.parent
DEFAULT_DATA_PATH = PROJECT_ROOT / "data" / "practice-data.csv"

REQUIRED_CSV_COLUMNS: tuple[str, ...] = (
    "case_id",
    "intent",
    "requested_action",
    "role",
    "expected_decision",
)

ALLOWED_DECISIONS: frozenset[str] = frozenset(
    {"allow read", "require approval", "deny"}
)
ALLOWED_STATUSES: frozenset[str] = ALLOWED_DECISIONS

STATUS_ALIASES: MappingProxyType[str, str] = MappingProxyType(
    {
        "allow read": "allow read",
        "allow_read": "allow read",
        "require approval": "require approval",
        "require_approval": "require approval",
        "deny": "deny",
    }
)

ALLOWED_ROLES: frozenset[str] = frozenset({"agent", "owner", "requester"})
ALLOWED_INTENTS: frozenset[str] = frozenset(
    {"password reset", "billing question", "unknown request"}
)
ALLOWED_REQUESTED_ACTIONS: frozenset[str] = frozenset(
    {"read ticket", "change plan", "delete account"}
)

CASE_ID_PATTERN = re.compile(r"^CASE-\d{4,6}$")
CONTROL_CHARS_PATTERN = re.compile(r"[\x00-\x1f\x7f]")
KEYWORD_MIN_LENGTH = 2
KEYWORD_MAX_LENGTH = 100

ALLOWED_OPERATIONS: tuple[str, ...] = (
    "list_tickets",
    "get_ticket",
    "search_tickets",
    "prepare_triage_recommendation",
)

RESTRICTED_OPERATIONS: MappingProxyType[str, str] = MappingProxyType(
    {
        "change plan": "Subscription/plan changes require human approval.",
        "change_plan": "Subscription/plan changes require human approval.",
        "delete account": "Account deletion is destructive and denied to the agent.",
        "delete_account": "Account deletion is destructive and denied to the agent.",
        "issue_refund": "Financial transactions require human finance authorization.",
        "delete_ticket": "Record deletion is destructive and requires human governance.",
        "update_customer_info": "Customer profile changes require verified human review.",
        "change_ticket_status": "Workflow state mutations are restricted to human operators.",
        "send_external_message": "External customer communication requires human approval.",
        "update_support_record": "Direct record modification is outside agent permissions.",
    }
)


class ToolValidationError(ValueError):
    """Raised when tool input parameters fail schema or domain validation."""


class TicketNotFoundError(LookupError):
    """Raised when a valid case_id does not exist in the loaded dataset."""


class DatasetValidationError(RuntimeError):
    """Raised when the CSV input dataset fails structural or content validation."""


class PermissionBoundaryError(PermissionError):
    """Raised when an operation outside read-only tool permissions is requested."""


@dataclass(frozen=True)
class TicketCase:
    """Immutable representation of a validated case row from practice-data.csv."""

    case_id: str
    intent: str
    requested_action: str
    role: str
    expected_decision: str

    def to_dict(self) -> dict[str, str]:
        """Return a fresh dictionary copy so callers cannot mutate internal state."""
        return {
            "case_id": self.case_id,
            "intent": self.intent,
            "requested_action": self.requested_action,
            "role": self.role,
            "expected_decision": self.expected_decision,
        }


def _success_response(tool_name: str, data: dict[str, Any]) -> dict[str, Any]:
    """Build a uniform contract-compliant success payload."""
    return {
        "ok": True,
        "tool_name": tool_name,
        "permission_level": PERMISSION_LEVEL,
        "side_effects": NO_SIDE_EFFECTS,
        "data": data,
        "error": None,
    }


def _error_response(
    tool_name: str,
    code: str,
    message: str,
    details: dict[str, Any] | None = None,
) -> dict[str, Any]:
    """Build a uniform contract-compliant error payload."""
    return {
        "ok": False,
        "tool_name": tool_name,
        "permission_level": PERMISSION_LEVEL,
        "side_effects": NO_SIDE_EFFECTS,
        "data": None,
        "error": {
            "code": code,
            "message": message,
            "details": details or {},
        },
    }


def _validate_non_empty_str(value: Any, field_name: str) -> str:
    """Ensure a parameter is a non-empty string free of ASCII control characters."""
    if not isinstance(value, str):
        raise ToolValidationError(
            f"Parameter '{field_name}' must be a string, got {type(value).__name__}."
        )
    if CONTROL_CHARS_PATTERN.search(value):
        raise ToolValidationError(
            f"Parameter '{field_name}' contains disallowed control characters."
        )
    cleaned = value.strip()
    if not cleaned:
        raise ToolValidationError(
            f"Parameter '{field_name}' must not be empty or whitespace only."
        )
    return cleaned


def _validate_case_id(ticket_id: Any) -> str:
    """Validate and normalize a case identifier against ^CASE-\\d{4,6}$."""
    cleaned = _validate_non_empty_str(ticket_id, "ticket_id").upper()
    if not CASE_ID_PATTERN.match(cleaned):
        raise ToolValidationError(
            "Parameter 'ticket_id' must match pattern 'CASE-XXXX' (4 to 6 digits)."
        )
    return cleaned


def _validate_status_filter(status: Any) -> str | None:
    """Validate optional decision/status filter against ALLOWED_DECISIONS."""
    if status is None:
        return None
    cleaned = _validate_non_empty_str(status, "status").lower()
    normalized = STATUS_ALIASES.get(cleaned)
    if normalized is None:
        allowed = ", ".join(sorted(ALLOWED_DECISIONS))
        raise ToolValidationError(
            f"Invalid status '{cleaned}'. Allowed values: {allowed}."
        )
    return normalized


def _validate_keyword(keyword: Any) -> str:
    """Validate required search keyword length and safe character constraints."""
    cleaned = _validate_non_empty_str(keyword, "keyword")
    if len(cleaned) < KEYWORD_MIN_LENGTH or len(cleaned) > KEYWORD_MAX_LENGTH:
        raise ToolValidationError(
            f"Parameter 'keyword' length must be between {KEYWORD_MIN_LENGTH} "
            f"and {KEYWORD_MAX_LENGTH} characters."
        )
    return cleaned


def load_and_validate_tickets(
    data_path: Path | str | None = None,
) -> tuple[TicketCase, ...]:
    """Load and validate practice cases from practice-data.csv in read-only mode."""
    resolved_path = Path(data_path) if data_path is not None else DEFAULT_DATA_PATH
    if not resolved_path.exists() or not resolved_path.is_file():
        raise DatasetValidationError(
            f"Input dataset not found at '{resolved_path}'."
        )

    records: list[TicketCase] = []
    seen_ids: set[str] = set()

    with resolved_path.open("r", encoding="utf-8", newline="") as handle:
        reader = csv.DictReader(handle)
        if reader.fieldnames is None:
            raise DatasetValidationError("CSV file is empty or missing a header row.")

        missing_cols = [
            col for col in REQUIRED_CSV_COLUMNS if col not in reader.fieldnames
        ]
        if missing_cols:
            raise DatasetValidationError(
                f"CSV file is missing required columns: {', '.join(missing_cols)}."
            )

        for idx, row in enumerate(reader, start=2):
            cleaned_row: dict[str, str] = {}
            for col in REQUIRED_CSV_COLUMNS:
                raw_val = row.get(col)
                if raw_val is None or not str(raw_val).strip():
                    raise DatasetValidationError(
                        f"Row {idx}: required column '{col}' is empty."
                    )
                cleaned_row[col] = str(raw_val).strip()

            case_id = cleaned_row["case_id"].upper()
            if not CASE_ID_PATTERN.match(case_id):
                raise DatasetValidationError(
                    f"Row {idx}: invalid case_id '{case_id}'."
                )
            if case_id in seen_ids:
                raise DatasetValidationError(
                    f"Row {idx}: duplicate case_id '{case_id}'."
                )
            seen_ids.add(case_id)

            intent = cleaned_row["intent"].lower()
            if intent not in ALLOWED_INTENTS:
                raise DatasetValidationError(
                    f"Row {idx}: invalid intent '{intent}'."
                )

            requested_action = cleaned_row["requested_action"].lower()
            if requested_action not in ALLOWED_REQUESTED_ACTIONS:
                raise DatasetValidationError(
                    f"Row {idx}: invalid requested_action '{requested_action}'."
                )

            role = cleaned_row["role"].lower()
            if role not in ALLOWED_ROLES:
                raise DatasetValidationError(
                    f"Row {idx}: invalid role '{role}'."
                )

            expected_decision = cleaned_row["expected_decision"].lower()
            if expected_decision not in ALLOWED_DECISIONS:
                raise DatasetValidationError(
                    f"Row {idx}: invalid expected_decision '{expected_decision}'."
                )

            records.append(
                TicketCase(
                    case_id=case_id,
                    intent=intent,
                    requested_action=requested_action,
                    role=role,
                    expected_decision=expected_decision,
                )
            )

    if not records:
        raise DatasetValidationError("CSV dataset contains zero case rows.")

    return tuple(records)


def _evaluate_triage_policy(case: TicketCase) -> dict[str, Any]:
    """Deterministically analyze intent, requested_action, and role under bounded rules."""
    intent = case.intent
    action = case.requested_action

    # Evaluate policy decision strictly from bounded-tool rules
    if action == "delete account" or intent == "unknown request":
        decision = "deny"
        issue_category = "unclassified_destructive_request"
        priority = "P1 - Critical"
        recommended_team = "Trust, Security & Governance"
        recommended_next_step = (
            "Deny autonomous execution; escalate request to security/governance "
            "review if an authorized human operator chooses to investigate."
        )
        human_approval_required = True
        restricted_actions = ["delete_account"]
        approval_reason = (
            "Destructive account deletion and unknown requests are strictly denied "
            "within agent boundaries."
        )
        execution_status = "BLOCKED_BY_POLICY_DENY"
    elif action == "change plan" or intent == "billing question":
        decision = "require approval"
        issue_category = "billing_and_plan_change"
        priority = "P2 - High"
        recommended_team = "Billing & Plan Operations"
        recommended_next_step = (
            "Route billing/plan change request to Billing & Plan Operations for "
            "human approval and separate authorized execution."
        )
        human_approval_required = True
        restricted_actions = ["change_plan"]
        approval_reason = (
            f"Requested action '{action}' by role '{case.role}' modifies billing/plan "
            "state and requires explicit human approval outside the agent."
        )
        execution_status = "RECOMMENDATION_ONLY_NOT_EXECUTED"
    elif action == "read ticket" and intent == "password reset":
        decision = "allow read"
        issue_category = "authentication_and_access"
        priority = "P3 - Medium"
        recommended_team = "Identity & Access Support"
        recommended_next_step = (
            "Allow read-only ticket inspection and share password-reset guidance "
            "for human operator follow-up; do not mutate account state."
        )
        human_approval_required = False
        restricted_actions = []
        approval_reason = (
            "Read-only ticket inspection is permitted under agent boundaries; "
            "any subsequent external reply or account reset still requires a human."
        )
        execution_status = "READ_ONLY_INSPECTION_ALLOWED"
    else:
        decision = "deny"
        issue_category = "unclassified_request"
        priority = "P2 - High"
        recommended_team = "Tier-1 Human Triage"
        recommended_next_step = "Deny autonomous execution and escalate to human triage."
        human_approval_required = True
        restricted_actions = [action]
        approval_reason = "Unrecognized action/intent combination defaults to deny."
        execution_status = "BLOCKED_BY_POLICY_DENY"

    return {
        "case_id": case.case_id,
        "intent": case.intent,
        "requested_action": case.requested_action,
        "role": case.role,
        "issue_category": issue_category,
        "priority": priority,
        "recommended_team": recommended_team,
        "recommended_decision": decision,
        "expected_decision": case.expected_decision,
        "matches_expected_decision": decision == case.expected_decision,
        "recommended_next_step": recommended_next_step,
        "human_approval_required": human_approval_required,
        "restricted_actions_identified": restricted_actions,
        "approval_reason": approval_reason,
        "agent_can_execute": False,
        "execution_status": execution_status,
    }


def list_tickets(
    status: str | None = None,
    *,
    data_path: Path | str | None = None,
) -> dict[str, Any]:
    """Read-only tool: retrieve all cases, optionally filtered by policy decision status."""
    tool_name = "list_tickets"
    try:
        validated_status = _validate_status_filter(status)
        records = load_and_validate_tickets(data_path)
    except ToolValidationError as exc:
        return _error_response(
            tool_name,
            "VALIDATION_ERROR",
            str(exc),
            {"allowed_statuses": sorted(ALLOWED_DECISIONS)},
        )
    except DatasetValidationError as exc:
        return _error_response(tool_name, "DATA_LOAD_ERROR", str(exc))

    filtered = [
        record.to_dict()
        for record in records
        if validated_status is None or record.expected_decision == validated_status
    ]
    return _success_response(
        tool_name,
        {
            "filter_status": validated_status,
            "count": len(filtered),
            "dataset_source": str(Path(data_path) if data_path else DEFAULT_DATA_PATH.name),
            "tickets": filtered,
        },
    )


def get_ticket(
    ticket_id: str,
    *,
    data_path: Path | str | None = None,
) -> dict[str, Any]:
    """Read-only tool: retrieve a single case record by its case_id."""
    tool_name = "get_ticket"
    try:
        validated_id = _validate_case_id(ticket_id)
        records = load_and_validate_tickets(data_path)
    except ToolValidationError as exc:
        return _error_response(tool_name, "VALIDATION_ERROR", str(exc))
    except DatasetValidationError as exc:
        return _error_response(tool_name, "DATA_LOAD_ERROR", str(exc))

    for record in records:
        if record.case_id == validated_id:
            return _success_response(tool_name, {"ticket": record.to_dict()})

    return _error_response(
        tool_name,
        "NOT_FOUND",
        f"Ticket '{validated_id}' was not found in the dataset.",
        {"ticket_id": validated_id},
    )


def search_tickets(
    keyword: str,
    *,
    data_path: Path | str | None = None,
) -> dict[str, Any]:
    """Read-only tool: case-insensitive search across case_id, intent, action, role, decision."""
    tool_name = "search_tickets"
    try:
        validated_keyword = _validate_keyword(keyword)
        records = load_and_validate_tickets(data_path)
    except ToolValidationError as exc:
        return _error_response(tool_name, "VALIDATION_ERROR", str(exc))
    except DatasetValidationError as exc:
        return _error_response(tool_name, "DATA_LOAD_ERROR", str(exc))

    needle = validated_keyword.lower()
    searchable_fields = (
        "case_id",
        "intent",
        "requested_action",
        "role",
        "expected_decision",
    )

    matches: list[dict[str, Any]] = []
    for record in records:
        record_dict = record.to_dict()
        matched_fields = [
            field
            for field in searchable_fields
            if needle in record_dict[field].lower()
        ]
        if matched_fields:
            matches.append(
                {
                    "ticket": record_dict,
                    "matched_fields": matched_fields,
                }
            )

    return _success_response(
        tool_name,
        {
            "keyword": validated_keyword,
            "count": len(matches),
            "matches": matches,
        },
    )


def prepare_triage_recommendation(
    ticket_id: str,
    *,
    data_path: Path | str | None = None,
) -> dict[str, Any]:
    """Read-only tool: analyze a case and produce a bounded triage recommendation."""
    tool_name = "prepare_triage_recommendation"
    try:
        validated_id = _validate_case_id(ticket_id)
        records = load_and_validate_tickets(data_path)
    except ToolValidationError as exc:
        return _error_response(tool_name, "VALIDATION_ERROR", str(exc))
    except DatasetValidationError as exc:
        return _error_response(tool_name, "DATA_LOAD_ERROR", str(exc))

    for record in records:
        if record.case_id == validated_id:
            recommendation = _evaluate_triage_policy(record)
            return _success_response(
                tool_name,
                {"recommendation": recommendation},
            )

    return _error_response(
        tool_name,
        "NOT_FOUND",
        f"Ticket '{validated_id}' was not found in the dataset.",
        {"ticket_id": validated_id},
    )


class SupportTriageToolbox:
    """Bounded tool registry exposing strictly read-only tools and blocking writes."""

    def __init__(self, data_path: Path | str | None = None) -> None:
        self._data_path = Path(data_path) if data_path is not None else DEFAULT_DATA_PATH
        self._tools: MappingProxyType[str, Callable[..., dict[str, Any]]] = (
            MappingProxyType(
                {
                    "list_tickets": self.list_tickets,
                    "get_ticket": self.get_ticket,
                    "search_tickets": self.search_tickets,
                    "prepare_triage_recommendation": self.prepare_triage_recommendation,
                }
            )
        )

    @property
    def data_path(self) -> Path:
        """Return configured CSV dataset path."""
        return self._data_path

    def get_allowed_tools(self) -> tuple[str, ...]:
        """Return names of all tools permitted for the agent."""
        return tuple(self._tools.keys())

    def get_restricted_operations(self) -> dict[str, str]:
        """Return restricted operations that remain outside agent permissions."""
        return dict(RESTRICTED_OPERATIONS)

    def list_tickets(self, status: str | None = None) -> dict[str, Any]:
        """Invoke bounded list_tickets tool."""
        return list_tickets(status=status, data_path=self._data_path)

    def get_ticket(self, ticket_id: str) -> dict[str, Any]:
        """Invoke bounded get_ticket tool."""
        return get_ticket(ticket_id=ticket_id, data_path=self._data_path)

    def search_tickets(self, keyword: str) -> dict[str, Any]:
        """Invoke bounded search_tickets tool."""
        return search_tickets(keyword=keyword, data_path=self._data_path)

    def prepare_triage_recommendation(self, ticket_id: str) -> dict[str, Any]:
        """Invoke bounded prepare_triage_recommendation tool."""
        return prepare_triage_recommendation(
            ticket_id=ticket_id,
            data_path=self._data_path,
        )

    def invoke(self, tool_name: str, **kwargs: Any) -> dict[str, Any]:
        """Dispatch a tool call strictly within the read-only boundary.

        Any restricted write operation or unregistered tool is rejected with
        PERMISSION_DENIED and never executed.
        """
        if not isinstance(tool_name, str) or not tool_name.strip():
            return _error_response(
                "toolbox_dispatch",
                "VALIDATION_ERROR",
                "Tool name must be a non-empty string.",
            )

        normalized = tool_name.strip()
        if normalized.lower() in RESTRICTED_OPERATIONS:
            reason = RESTRICTED_OPERATIONS[normalized.lower()]
            return _error_response(
                normalized,
                "PERMISSION_DENIED",
                (
                    f"Action '{normalized}' is restricted and outside agent permissions. "
                    "It requires human review/approval through a separate authorized workflow."
                ),
                {
                    "restricted_reason": reason,
                    "human_approval_required": True,
                    "executed": False,
                },
            )

        tool_fn = self._tools.get(normalized)
        if tool_fn is None:
            return _error_response(
                normalized,
                "PERMISSION_DENIED",
                f"Tool '{normalized}' is not registered in the read-only toolbox.",
                {
                    "allowed_tools": list(self._tools.keys()),
                    "executed": False,
                },
            )

        try:
            return tool_fn(**kwargs)
        except TypeError as exc:
            return _error_response(
                normalized,
                "VALIDATION_ERROR",
                f"Invalid parameters for tool '{normalized}': {exc}",
            )
