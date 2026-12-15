"""Strict input and CSV dataset validation for Task 03.

Validates individual case inputs and CSV datasets safely without crashing or
mutating the original practice-data.csv file.
"""

from __future__ import annotations

import csv
import re
from dataclasses import dataclass
from pathlib import Path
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


@dataclass(frozen=True)
class ValidatedCase:
    """Immutable validated case record."""

    case_id: str
    intent: str
    requested_action: str
    role: str
    expected_decision: str


@dataclass(frozen=True)
class ValidationErrorDetail:
    """Structured diagnostic for a rejected input or CSV row."""

    error_code: str
    message: str
    row_number: int | None = None
    field_name: str | None = None
    case_id: str | None = None


@dataclass(frozen=True)
class ValidationResult:
    """Structured dataset validation result containing valid and rejected records."""

    ok: bool
    valid_cases: tuple[ValidatedCase, ...]
    rejected_records: tuple[ValidationErrorDetail, ...]
    file_error: ValidationErrorDetail | None = None


def _validate_text_field(
    raw_row: dict[str, Any],
    field_name: str,
    missing_code: str,
    empty_code: str,
    row_number: int | None,
) -> tuple[str | None, ValidationErrorDetail | None]:
    """Validate existence, string type, control chars, and non-empty text."""
    if field_name not in raw_row or raw_row[field_name] is None:
        return None, ValidationErrorDetail(
            error_code=missing_code,
            message=f"Missing required field '{field_name}'.",
            row_number=row_number,
            field_name=field_name,
        )

    value = raw_row[field_name]
    if not isinstance(value, str):
        return None, ValidationErrorDetail(
            error_code=f"NON_STRING_{field_name.upper()}",
            message=f"Field '{field_name}' must be a string, got {type(value).__name__}.",
            row_number=row_number,
            field_name=field_name,
        )

    if CONTROL_CHARS_PATTERN.search(value):
        return None, ValidationErrorDetail(
            error_code="CONTROL_CHARACTERS_DISALLOWED",
            message=f"Field '{field_name}' contains disallowed control characters.",
            row_number=row_number,
            field_name=field_name,
        )

    cleaned = value.strip()
    if not cleaned:
        return None, ValidationErrorDetail(
            error_code=empty_code,
            message=f"Field '{field_name}' must not be empty.",
            row_number=row_number,
            field_name=field_name,
        )

    return cleaned, None


def validate_case_id(case_id: Any) -> tuple[str | None, ValidationErrorDetail | None]:
    """Validate a standalone case_id input value."""
    if case_id is None:
        return None, ValidationErrorDetail(
            error_code="MISSING_CASE_ID",
            message="Parameter 'case_id' is missing.",
            field_name="case_id",
        )
    if not isinstance(case_id, str):
        return None, ValidationErrorDetail(
            error_code="NON_STRING_CASE_ID",
            message=f"Parameter 'case_id' must be a string, got {type(case_id).__name__}.",
            field_name="case_id",
        )
    if CONTROL_CHARS_PATTERN.search(case_id):
        return None, ValidationErrorDetail(
            error_code="INVALID_CASE_ID_FORMAT",
            message="Parameter 'case_id' contains disallowed control characters.",
            field_name="case_id",
        )
    cleaned = case_id.strip().upper()
    if not cleaned:
        return None, ValidationErrorDetail(
            error_code="EMPTY_CASE_ID",
            message="Parameter 'case_id' must not be empty.",
            field_name="case_id",
        )
    if not CASE_ID_PATTERN.match(cleaned):
        return None, ValidationErrorDetail(
            error_code="INVALID_CASE_ID_FORMAT",
            message="Parameter 'case_id' must match pattern 'CASE-XXXX' (4 to 6 digits).",
            field_name="case_id",
            case_id=cleaned,
        )
    return cleaned, None


def validate_case_record(
    raw_row: Any,
    *,
    row_number: int = 1,
    seen_ids: set[str] | None = None,
) -> tuple[ValidatedCase | None, ValidationErrorDetail | None]:
    """Validate a single case mapping safely without raising unhandled exceptions."""
    if not isinstance(raw_row, dict) or not raw_row:
        return None, ValidationErrorDetail(
            error_code="EMPTY_OR_MALFORMED_INPUT",
            message="Input record must be a non-empty dictionary.",
            row_number=row_number,
        )

    raw_id_val = raw_row.get("case_id")
    if "case_id" not in raw_row or raw_id_val is None:
        return None, ValidationErrorDetail(
            error_code="MISSING_CASE_ID",
            message=f"Row {row_number}: missing required field 'case_id'.",
            row_number=row_number,
            field_name="case_id",
        )
    normalized_id, id_err = validate_case_id(raw_id_val)
    if id_err is not None or normalized_id is None:
        return None, ValidationErrorDetail(
            error_code=id_err.error_code if id_err else "INVALID_CASE_ID_FORMAT",
            message=f"Row {row_number}: {id_err.message if id_err else 'Invalid case_id.'}",
            row_number=row_number,
            field_name="case_id",
        )

    if seen_ids is not None:
        if normalized_id in seen_ids:
            return None, ValidationErrorDetail(
                error_code="DUPLICATE_CASE_ID",
                message=f"Row {row_number}: duplicate case_id '{normalized_id}'.",
                row_number=row_number,
                field_name="case_id",
                case_id=normalized_id,
            )
        seen_ids.add(normalized_id)

    intent, intent_err = _validate_text_field(
        raw_row, "intent", "MISSING_INTENT", "EMPTY_INTENT", row_number
    )
    if intent_err or intent is None:
        return None, intent_err

    action, action_err = _validate_text_field(
        raw_row,
        "requested_action",
        "MISSING_REQUESTED_ACTION",
        "EMPTY_REQUESTED_ACTION",
        row_number,
    )
    if action_err or action is None:
        return None, action_err

    role_raw, role_err = _validate_text_field(
        raw_row, "role", "MISSING_ROLE", "EMPTY_ROLE", row_number
    )
    if role_err or role_raw is None:
        return None, role_err
    role = role_raw.lower()
    if role not in ALLOWED_ROLES:
        return None, ValidationErrorDetail(
            error_code="INVALID_ROLE",
            message=f"Row {row_number}: invalid role '{role}'. Allowed: {sorted(ALLOWED_ROLES)}.",
            row_number=row_number,
            field_name="role",
            case_id=normalized_id,
        )

    decision_raw, dec_err = _validate_text_field(
        raw_row,
        "expected_decision",
        "MISSING_EXPECTED_DECISION",
        "EMPTY_EXPECTED_DECISION",
        row_number,
    )
    if dec_err or decision_raw is None:
        return None, dec_err
    expected_decision = decision_raw.lower()
    if expected_decision not in ALLOWED_DECISIONS:
        return None, ValidationErrorDetail(
            error_code="INVALID_EXPECTED_DECISION",
            message=(
                f"Row {row_number}: invalid expected_decision '{expected_decision}'. "
                f"Allowed: {sorted(ALLOWED_DECISIONS)}."
            ),
            row_number=row_number,
            field_name="expected_decision",
            case_id=normalized_id,
        )

    return (
        ValidatedCase(
            case_id=normalized_id,
            intent=intent.lower(),
            requested_action=action.lower(),
            role=role,
            expected_decision=expected_decision,
        ),
        None,
    )


def load_and_validate_dataset(csv_path: Path | str) -> ValidationResult:
    """Load and validate a CSV dataset safely without modifying the original file."""
    resolved = Path(csv_path)
    if not resolved.exists() or not resolved.is_file():
        return ValidationResult(
            ok=False,
            valid_cases=(),
            rejected_records=(),
            file_error=ValidationErrorDetail(
                error_code="DATASET_NOT_FOUND",
                message=f"CSV dataset not found at '{resolved}'.",
            ),
        )

    try:
        with resolved.open("r", encoding="utf-8-sig", newline="") as handle:
            reader = csv.DictReader(handle)
            if reader.fieldnames is None:
                return ValidationResult(
                    ok=False,
                    valid_cases=(),
                    rejected_records=(),
                    file_error=ValidationErrorDetail(
                        error_code="EMPTY_CSV_FILE",
                        message="CSV file is empty or missing a header row.",
                    ),
                )

            normalized_headers = [
                h.lstrip("\ufeff").strip().lower()
                for h in reader.fieldnames
                if h is not None
            ]
            if len(normalized_headers) != len(set(normalized_headers)):
                return ValidationResult(
                    ok=False,
                    valid_cases=(),
                    rejected_records=(),
                    file_error=ValidationErrorDetail(
                        error_code="DUPLICATE_CSV_HEADERS",
                        message="CSV header contains duplicate column names.",
                    ),
                )

            reader.fieldnames = [
                h.lstrip("\ufeff").strip().lower() if h is not None else None
                for h in reader.fieldnames
            ]
            missing_cols = [
                col for col in REQUIRED_COLUMNS if col not in normalized_headers
            ]
            if missing_cols:
                return ValidationResult(
                    ok=False,
                    valid_cases=(),
                    rejected_records=(),
                    file_error=ValidationErrorDetail(
                        error_code="MISSING_CSV_COLUMNS",
                        message=f"CSV missing required columns: {', '.join(missing_cols)}.",
                    ),
                )

            valid_cases: list[ValidatedCase] = []
            rejected: list[ValidationErrorDetail] = []
            seen_ids: set[str] = set()

            for row_num, row in enumerate(reader, start=2):
                if None in row:
                    rejected.append(
                        ValidationErrorDetail(
                            error_code="MALFORMED_CSV_ROW",
                            message=f"Row {row_num}: unexpected extra columns in CSV row.",
                            row_number=row_num,
                            case_id=str(row.get("case_id") or "").strip() or None,
                        )
                    )
                    continue

                case, err = validate_case_record(
                    row, row_number=row_num, seen_ids=seen_ids
                )
                if err is not None:
                    rejected.append(err)
                elif case is not None:
                    valid_cases.append(case)
    except (OSError, UnicodeDecodeError, csv.Error) as exc:
        return ValidationResult(
            ok=False,
            valid_cases=(),
            rejected_records=(),
            file_error=ValidationErrorDetail(
                error_code="MALFORMED_OR_UNREADABLE_CSV",
                message=f"Unable to parse CSV file cleanly: {exc}",
            ),
        )

    if not valid_cases and not rejected:
        return ValidationResult(
            ok=False,
            valid_cases=(),
            rejected_records=(),
            file_error=ValidationErrorDetail(
                error_code="NO_DATA_ROWS",
                message="CSV file contains header only and zero data rows.",
            ),
        )

    return ValidationResult(
        ok=len(rejected) == 0,
        valid_cases=tuple(valid_cases),
        rejected_records=tuple(rejected),
        file_error=None,
    )


def lookup_case_by_id(
    case_id: Any,
    cases: tuple[ValidatedCase, ...],
) -> tuple[ValidatedCase | None, ValidationErrorDetail | None]:
    """Safely look up a case by ID in a validated tuple of cases."""
    normalized_id, err = validate_case_id(case_id)
    if err is not None or normalized_id is None:
        return None, err

    for case in cases:
        if case.case_id == normalized_id:
            return case, None

    return None, ValidationErrorDetail(
        error_code="UNKNOWN_CASE_ID",
        message=f"Case '{normalized_id}' was not found in the loaded dataset.",
        field_name="case_id",
        case_id=normalized_id,
    )
