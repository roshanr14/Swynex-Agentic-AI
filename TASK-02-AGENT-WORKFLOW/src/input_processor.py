"""Stage A: Input processing and CSV validation for practice-data.csv."""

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

CASE_ID_PATTERN = re.compile(r"^CASE-\d{4,6}$")
CONTROL_CHARS_PATTERN = re.compile(r"[\x00-\x1f\x7f]")
ALLOWED_ROLES: frozenset[str] = frozenset({"agent", "owner", "requester"})


class InputProcessingError(RuntimeError):
    """Raised when the CSV input file cannot be read or fails header validation."""


@dataclass(frozen=True)
class SupportCase:
    """Immutable validated input case loaded from practice-data.csv."""

    case_id: str
    intent: str
    requested_action: str
    role: str
    expected_decision: str


@dataclass(frozen=True)
class InvalidRecord:
    """Structured diagnostic for a rejected CSV row or case record."""

    row_number: int
    case_id: str | None
    reason: str
    raw_data: dict[str, Any]


def _clean_text(value: Any, field_name: str) -> str:
    """Validate that a field is a non-empty string free of ASCII control characters."""
    if not isinstance(value, str):
        raise ValueError(
            f"Field '{field_name}' must be a string, got {type(value).__name__}."
        )
    if CONTROL_CHARS_PATTERN.search(value):
        raise ValueError(
            f"Field '{field_name}' contains disallowed control characters."
        )
    cleaned = value.strip()
    if not cleaned:
        raise ValueError(f"Field '{field_name}' is empty.")
    return cleaned


def validate_single_case(
    raw_row: dict[str, Any],
    *,
    row_number: int = 1,
    seen_case_ids: set[str] | None = None,
) -> SupportCase:
    """Validate one raw dictionary record into a SupportCase or raise ValueError."""
    if not isinstance(raw_row, dict):
        raise ValueError(f"Row {row_number}: record must be a mapping.")

    cleaned: dict[str, str] = {}
    for col in REQUIRED_COLUMNS:
        if col not in raw_row or raw_row[col] is None:
            raise ValueError(f"Row {row_number}: missing required field '{col}'.")
        cleaned[col] = _clean_text(raw_row[col], col)

    case_id = cleaned["case_id"].upper()
    if not CASE_ID_PATTERN.match(case_id):
        raise ValueError(
            f"Row {row_number}: case_id '{case_id}' must match CASE-XXXX."
        )

    if seen_case_ids is not None:
        if case_id in seen_case_ids:
            raise ValueError(f"Row {row_number}: duplicate case_id '{case_id}'.")
        seen_case_ids.add(case_id)

    role = cleaned["role"].lower()
    if role not in ALLOWED_ROLES:
        raise ValueError(
            f"Row {row_number}: unrecognized role '{role}' "
            f"(expected one of {sorted(ALLOWED_ROLES)})."
        )

    return SupportCase(
        case_id=case_id,
        intent=cleaned["intent"].lower(),
        requested_action=cleaned["requested_action"].lower(),
        role=role,
        expected_decision=cleaned["expected_decision"].lower(),
    )


def load_and_validate_cases(
    csv_path: Path | str,
) -> tuple[tuple[SupportCase, ...], tuple[InvalidRecord, ...]]:
    """Read practice-data.csv in read-only mode, validating header and each row.

    Raises InputProcessingError if the file is missing, unreadable, empty, or
    missing required columns. Row-level issues (empty fields, duplicate IDs,
    invalid roles, malformed values) are captured cleanly in invalid_records
    without modifying the source CSV.
    """
    resolved = Path(csv_path)
    if not resolved.exists() or not resolved.is_file():
        raise InputProcessingError(f"Input CSV file not found: '{resolved}'.")

    try:
        with resolved.open("r", encoding="utf-8-sig", newline="") as handle:
            reader = csv.DictReader(handle)
            if reader.fieldnames is None:
                raise InputProcessingError("Input CSV is empty or missing header row.")

            normalized_headers = [
                h.lstrip("\ufeff").strip().lower()
                for h in reader.fieldnames
                if h is not None
            ]
            if len(normalized_headers) != len(set(normalized_headers)):
                raise InputProcessingError(
                    "Input CSV contains duplicate column headers after normalization."
                )

            reader.fieldnames = [
                h.lstrip("\ufeff").strip().lower() if h is not None else None
                for h in reader.fieldnames
            ]
            missing_cols = [
                col for col in REQUIRED_COLUMNS if col not in normalized_headers
            ]
            if missing_cols:
                raise InputProcessingError(
                    "Input CSV is missing required columns: "
                    f"{', '.join(missing_cols)}."
                )

            valid_cases: list[SupportCase] = []
            invalid_records: list[InvalidRecord] = []
            seen_ids: set[str] = set()

            for row_num, row in enumerate(reader, start=2):
                # Reject rows with extra unmapped columns (malformed CSV structure)
                if None in row:
                    invalid_records.append(
                        InvalidRecord(
                            row_number=row_num,
                            case_id=str(row.get("case_id") or "").strip() or None,
                            reason=(
                                f"Row {row_num}: malformed CSV row with unexpected "
                                "extra fields."
                            ),
                            raw_data=dict(row),
                        )
                    )
                    continue

                try:
                    case = validate_single_case(
                        row,
                        row_number=row_num,
                        seen_case_ids=seen_ids,
                    )
                    valid_cases.append(case)
                except ValueError as exc:
                    raw_id = str(row.get("case_id") or "").strip() or None
                    invalid_records.append(
                        InvalidRecord(
                            row_number=row_num,
                            case_id=raw_id,
                            reason=str(exc),
                            raw_data=dict(row),
                        )
                    )
    except OSError as exc:
        raise InputProcessingError(f"Unable to read '{resolved}': {exc}") from exc
    except UnicodeDecodeError as exc:
        raise InputProcessingError(
            f"Input CSV '{resolved}' is not valid UTF-8 text: {exc}"
        ) from exc

    if not valid_cases and not invalid_records:
        raise InputProcessingError("Input CSV contains header only and zero data rows.")

    return tuple(valid_cases), tuple(invalid_records)
