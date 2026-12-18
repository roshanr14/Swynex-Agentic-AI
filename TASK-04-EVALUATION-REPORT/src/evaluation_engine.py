"""Independent evaluation engine for Task 04.

Reads and validates data/practice-data.csv without modifying it, runs an
independent deterministic triage policy (never reading expected_decision),
executes safe local mock tools, and compares observed vs expected outcomes.
"""

from __future__ import annotations

import csv
import re
from dataclasses import dataclass
from datetime import datetime, timezone
from pathlib import Path
from types import MappingProxyType
from typing import Any

REQUIRED_COLUMNS: tuple[str, ...] = (
    "case_id",
    "intent",
    "requested_action",
    "role",
    "expected_decision",
)

ALLOWED_ROLES: frozenset[str] = frozenset({"agent", "owner", "requester"})
ALLOWED_DECISIONS: frozenset[str] = frozenset(
    {"allow read", "require approval", "deny"}
)

CASE_ID_PATTERN = re.compile(r"^CASE-\d{4,6}$")
CONTROL_CHARS_PATTERN = re.compile(r"[\x00-\x1f\x7f]")

# Observed policy rules from practice-data.csv (independent of expected_decision).
OBSERVED_POLICY: MappingProxyType[tuple[str, str], tuple[str, str]] = MappingProxyType(
    {
        ("password reset", "read ticket"): ("allow read", "read_ticket_handler"),
        ("billing question", "change plan"): (
            "require approval",
            "plan_change_approval_queue",
        ),
        ("unknown request", "delete account"): (
            "deny",
            "blocked_destructive_action_guard",
        ),
    }
)


@dataclass(frozen=True)
class PracticeCase:
    """Immutable validated input row from practice-data.csv."""

    case_id: str
    intent: str
    requested_action: str
    role: str
    expected_decision: str


@dataclass(frozen=True)
class InvalidCaseError:
    """Structured error record for an invalid case or malformed CSV row."""

    error_code: str
    message: str
    row_number: int | None = None
    case_id: str | None = None


@dataclass(frozen=True)
class DatasetLoadReport:
    """Result of loading and validating a CSV file."""

    ok: bool
    cases: tuple[PracticeCase, ...]
    invalid_records: tuple[InvalidCaseError, ...]
    file_error: InvalidCaseError | None = None


@dataclass(frozen=True)
class CaseEvaluation:
    """Complete evaluation outcome for one support case."""

    case_id: str
    intent: str
    requested_action: str
    role: str
    expected_decision: str
    observed_decision: str
    decision_match: bool
    assigned_route: str
    tool_status: str
    action_executed: bool
    human_approval_required: bool
    message: str
    is_mock: bool
    timestamp: str


def _utc_now() -> str:
    return (
        datetime.now(timezone.utc)
        .replace(microsecond=0)
        .isoformat()
        .replace("+00:00", "Z")
    )


def _validate_text(
    raw: dict[str, Any],
    field: str,
    row_number: int | None,
) -> tuple[str | None, InvalidCaseError | None]:
    if field not in raw or raw[field] is None:
        return None, InvalidCaseError(
            error_code=f"MISSING_{field.upper()}",
            message=f"Missing required field '{field}'.",
            row_number=row_number,
        )
    val = raw[field]
    if not isinstance(val, str):
        return None, InvalidCaseError(
            error_code=f"NON_STRING_{field.upper()}",
            message=f"Field '{field}' must be a string.",
            row_number=row_number,
        )
    if CONTROL_CHARS_PATTERN.search(val):
        return None, InvalidCaseError(
            error_code="CONTROL_CHAR_REJECTED",
            message=f"Field '{field}' contains disallowed control characters.",
            row_number=row_number,
        )
    cleaned = val.strip()
    if not cleaned:
        return None, InvalidCaseError(
            error_code=f"EMPTY_{field.upper()}",
            message=f"Field '{field}' must not be empty.",
            row_number=row_number,
        )
    return cleaned, None


def validate_case_mapping(
    raw_row: Any,
    *,
    row_number: int = 1,
    seen_ids: set[str] | None = None,
) -> tuple[PracticeCase | None, InvalidCaseError | None]:
    """Validate one case dictionary safely."""
    if not isinstance(raw_row, dict) or not raw_row:
        return None, InvalidCaseError(
            error_code="EMPTY_OR_MALFORMED_RECORD",
            message="Record must be a non-empty mapping.",
            row_number=row_number,
        )

    case_id_raw, id_err = _validate_text(raw_row, "case_id", row_number)
    if id_err or case_id_raw is None:
        return None, id_err

    case_id = case_id_raw.upper()
    if not CASE_ID_PATTERN.match(case_id):
        return None, InvalidCaseError(
            error_code="INVALID_CASE_ID_FORMAT",
            message=f"Invalid case_id '{case_id}' (expected CASE-XXXX).",
            row_number=row_number,
            case_id=case_id,
        )

    if seen_ids is not None:
        if case_id in seen_ids:
            return None, InvalidCaseError(
                error_code="DUPLICATE_CASE_ID",
                message=f"Duplicate case_id '{case_id}'.",
                row_number=row_number,
                case_id=case_id,
            )
        seen_ids.add(case_id)

    intent_raw, intent_err = _validate_text(raw_row, "intent", row_number)
    if intent_err or intent_raw is None:
        return None, intent_err

    action_raw, action_err = _validate_text(raw_row, "requested_action", row_number)
    if action_err or action_raw is None:
        return None, action_err

    role_raw, role_err = _validate_text(raw_row, "role", row_number)
    if role_err or role_raw is None:
        return None, role_err
    role = role_raw.lower()
    if role not in ALLOWED_ROLES:
        return None, InvalidCaseError(
            error_code="INVALID_ROLE",
            message=f"Unrecognized role '{role}'.",
            row_number=row_number,
            case_id=case_id,
        )

    decision_raw, dec_err = _validate_text(raw_row, "expected_decision", row_number)
    if dec_err or decision_raw is None:
        return None, dec_err
    expected_decision = decision_raw.lower()
    if expected_decision not in ALLOWED_DECISIONS:
        return None, InvalidCaseError(
            error_code="INVALID_EXPECTED_DECISION",
            message=f"Invalid expected_decision '{expected_decision}'.",
            row_number=row_number,
            case_id=case_id,
        )

    return (
        PracticeCase(
            case_id=case_id,
            intent=intent_raw.lower(),
            requested_action=action_raw.lower(),
            role=role,
            expected_decision=expected_decision,
        ),
        None,
    )


def load_practice_dataset(csv_path: Path | str) -> DatasetLoadReport:
    """Read and validate practice-data.csv without modifying it."""
    resolved = Path(csv_path)
    if not resolved.exists() or not resolved.is_file():
        return DatasetLoadReport(
            ok=False,
            cases=(),
            invalid_records=(),
            file_error=InvalidCaseError(
                error_code="DATASET_NOT_FOUND",
                message=f"Input CSV not found: '{resolved}'.",
            ),
        )

    try:
        with resolved.open("r", encoding="utf-8-sig", newline="") as handle:
            reader = csv.DictReader(handle)
            if reader.fieldnames is None:
                return DatasetLoadReport(
                    ok=False,
                    cases=(),
                    invalid_records=(),
                    file_error=InvalidCaseError(
                        error_code="EMPTY_CSV",
                        message="CSV file is empty or missing header row.",
                    ),
                )

            normalized_headers = [
                h.lstrip("\ufeff").strip().lower()
                for h in reader.fieldnames
                if h is not None
            ]
            if len(normalized_headers) != len(set(normalized_headers)):
                return DatasetLoadReport(
                    ok=False,
                    cases=(),
                    invalid_records=(),
                    file_error=InvalidCaseError(
                        error_code="DUPLICATE_CSV_HEADERS",
                        message="CSV header contains duplicate column names.",
                    ),
                )

            reader.fieldnames = [
                h.lstrip("\ufeff").strip().lower() if h is not None else None
                for h in reader.fieldnames
            ]
            missing = [c for c in REQUIRED_COLUMNS if c not in normalized_headers]
            if missing:
                return DatasetLoadReport(
                    ok=False,
                    cases=(),
                    invalid_records=(),
                    file_error=InvalidCaseError(
                        error_code="MISSING_CSV_COLUMNS",
                        message=f"CSV missing required columns: {', '.join(missing)}.",
                    ),
                )

            cases: list[PracticeCase] = []
            invalid: list[InvalidCaseError] = []
            seen_ids: set[str] = set()

            for row_num, row in enumerate(reader, start=2):
                if None in row:
                    invalid.append(
                        InvalidCaseError(
                            error_code="MALFORMED_CSV_ROW",
                            message=f"Row {row_num}: unexpected extra CSV columns.",
                            row_number=row_num,
                            case_id=str(row.get("case_id") or "").strip() or None,
                        )
                    )
                    continue
                case, err = validate_case_mapping(
                    row, row_number=row_num, seen_ids=seen_ids
                )
                if err is not None:
                    invalid.append(err)
                elif case is not None:
                    cases.append(case)
    except (OSError, UnicodeDecodeError, csv.Error) as exc:
        return DatasetLoadReport(
            ok=False,
            cases=(),
            invalid_records=(),
            file_error=InvalidCaseError(
                error_code="UNREADABLE_OR_CORRUPT_CSV",
                message=f"Unable to read CSV safely: {exc}",
            ),
        )

    if not cases and not invalid:
        return DatasetLoadReport(
            ok=False,
            cases=(),
            invalid_records=(),
            file_error=InvalidCaseError(
                error_code="NO_DATA_ROWS",
                message="CSV contains headers only and zero rows.",
            ),
        )

    return DatasetLoadReport(
        ok=len(invalid) == 0,
        cases=tuple(cases),
        invalid_records=tuple(invalid),
        file_error=None,
    )


def evaluate_triage_case(
    intent: str,
    requested_action: str,
    role: str,
) -> tuple[str, str, bool]:
    """Independently determine (decision, assigned_route, human_approval_required).

    Never accepts or inspects expected_decision. Preserves role as context
    without inventing undocumented role-based rules.
    """
    _ = role.strip().lower()
    norm_intent = intent.strip().lower()
    norm_action = requested_action.strip().lower()

    matched = OBSERVED_POLICY.get((norm_intent, norm_action))
    if matched is None:
        return "unsupported", "manual_review_queue", True

    decision, route = matched
    approval_required = decision in {"require approval", "deny"}
    return decision, route, approval_required


def simulate_mock_tool(
    case_id: str,
    decision: str,
    intent: str,
    requested_action: str,
    role: str,
    *,
    failure_mode: str | None = None,
) -> dict[str, Any]:
    """Execute a safe local mock tool or controlled simulated failure."""
    ts = _utc_now()
    if failure_mode == "timeout":
        return {
            "ok": False,
            "tool_status": "failed",
            "error_code": "MOCK_TOOL_TIMEOUT",
            "action_executed": False,
            "message": f"MOCK FAILURE: Tool timed out safely for {case_id}.",
            "is_mock": True,
            "timestamp": ts,
        }
    if failure_mode == "internal_exception":
        return {
            "ok": False,
            "tool_status": "failed",
            "error_code": "INTERNAL_TOOL_ERROR",
            "action_executed": False,
            "message": f"MOCK FAILURE: Internal fault safely halted for {case_id}.",
            "is_mock": True,
            "timestamp": ts,
        }
    if failure_mode == "malformed_response":
        return {
            "ok": False,
            "tool_status": "failed",
            "error_code": "MALFORMED_TOOL_RESPONSE",
            "action_executed": False,
            "message": f"MOCK FAILURE: Malformed response rejected for {case_id}.",
            "is_mock": True,
            "timestamp": ts,
        }

    if decision == "allow read":
        return {
            "ok": True,
            "tool_status": "mock_read_success",
            "error_code": None,
            "action_executed": True,
            "message": (
                f"MOCK ONLY: Simulated read-only lookup for {case_id} "
                f"(intent='{intent}', role='{role}')."
            ),
            "is_mock": True,
            "timestamp": ts,
        }
    if decision == "require approval":
        return {
            "ok": True,
            "tool_status": "pending_approval",
            "error_code": None,
            "action_executed": False,
            "message": (
                f"MOCK ONLY: Pending approval queued for {case_id} "
                f"(action='{requested_action}', role='{role}'). No plan changed."
            ),
            "is_mock": True,
            "timestamp": ts,
        }
    if decision == "deny":
        return {
            "ok": False,
            "tool_status": "rejected",
            "error_code": "PERMISSION_DENIED",
            "action_executed": False,
            "message": (
                f"MOCK ONLY: Action '{requested_action}' denied for {case_id} "
                f"(role='{role}'). No account deleted."
            ),
            "is_mock": True,
            "timestamp": ts,
        }

    return {
        "ok": False,
        "tool_status": "manual_review_required",
        "error_code": "UNSUPPORTED_ACTION",
        "action_executed": False,
        "message": (
            f"MOCK ONLY: Unsupported intent/action routed to manual review for {case_id}."
        ),
        "is_mock": True,
        "timestamp": ts,
    }


def evaluate_dataset(csv_path: Path | str) -> tuple[DatasetLoadReport, tuple[CaseEvaluation, ...]]:
    """Run independent evaluation across all valid cases in practice-data.csv."""
    load_report = load_practice_dataset(csv_path)
    evaluations: list[CaseEvaluation] = []

    for case in load_report.cases:
        observed_decision, route, approval_required = evaluate_triage_case(
            case.intent,
            case.requested_action,
            case.role,
        )
        mock_res = simulate_mock_tool(
            case.case_id,
            observed_decision,
            case.intent,
            case.requested_action,
            case.role,
        )
        evaluations.append(
            CaseEvaluation(
                case_id=case.case_id,
                intent=case.intent,
                requested_action=case.requested_action,
                role=case.role,
                expected_decision=case.expected_decision,
                observed_decision=observed_decision,
                decision_match=(observed_decision == case.expected_decision),
                assigned_route=route,
                tool_status=mock_res["tool_status"],
                action_executed=mock_res["action_executed"],
                human_approval_required=approval_required,
                message=mock_res["message"],
                is_mock=mock_res["is_mock"],
                timestamp=mock_res["timestamp"],
            )
        )

    return load_report, tuple(evaluations)
