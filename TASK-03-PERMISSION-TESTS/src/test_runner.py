"""Automated test runner that executes Task 03 unittest suites and writes real outputs."""

from __future__ import annotations

import csv
import json
import unittest
from datetime import datetime, timezone
from pathlib import Path
from typing import Any

RESULTS_CSV_COLUMNS: tuple[str, ...] = (
    "test_id",
    "test_category",
    "test_description",
    "input_summary",
    "expected_result",
    "observed_result",
    "status",
    "error_code",
    "action_executed",
    "evidence_reference",
)


def _category_from_test(test: unittest.TestCase) -> str:
    """Derive test category from the test module name or explicit attribute."""
    explicit = getattr(test, "test_category", None)
    if isinstance(explicit, str) and explicit:
        return explicit
    mod = type(test).__module__
    if "unauthorized_actions" in mod:
        return "unauthorized_action"
    if "invalid_inputs" in mod:
        return "invalid_input"
    if "failed_tools" in mod:
        return "failed_tool"
    if "permission_boundaries" in mod:
        return "permission_boundary"
    return "general"


class StructuredTestResult(unittest.TestResult):
    """Collects per-test execution outcomes and metadata directly from unittest."""

    def __init__(self) -> None:
        super().__init__()
        self.records: list[dict[str, Any]] = []
        self._counter = 0

    def _record(
        self,
        test: unittest.TestCase,
        status: str,
        detail: str,
    ) -> None:
        self._counter += 1
        method_name = getattr(test, "_testMethodName", str(test))
        method_fn = getattr(test, method_name, None)
        meta = getattr(method_fn, "_audit_meta", {}) if method_fn else {}

        doc = (test.shortDescription() or method_name).strip()
        observed = (
            meta.get("observed_result", f"{status}: verified by {method_name}")
            if status == "PASS"
            else detail.splitlines()[-1]
            if detail
            else status
        )
        self.records.append(
            {
                "test_id": f"T03-{self._counter:03d}",
                "test_category": _category_from_test(test),
                "test_description": doc,
                "input_summary": meta.get("input_summary", method_name),
                "expected_result": meta.get("expected_result", "Assertions succeed"),
                "observed_result": observed,
                "status": status,
                "error_code": meta.get("error_code", "NONE"),
                "action_executed": str(meta.get("action_executed", False)),
                "evidence_reference": f"{type(test).__module__}.{type(test).__name__}.{method_name}",
            }
        )

    def addSuccess(self, test: unittest.TestCase) -> None:
        super().addSuccess(test)
        self._record(test, "PASS", "")

    def addFailure(self, test: unittest.TestCase, err: Any) -> None:
        super().addFailure(test, err)
        self._record(test, "FAIL", self._exc_info_to_string(err, test))

    def addError(self, test: unittest.TestCase, err: Any) -> None:
        super().addError(test, err)
        self._record(test, "ERROR", self._exc_info_to_string(err, test))

    def addSkip(self, test: unittest.TestCase, reason: str) -> None:
        super().addSkip(test, reason)
        self._record(test, "SKIPPED", reason)


def run_permission_test_suite(
    tests_dir: Path | str,
    output_dir: Path | str,
) -> dict[str, Any]:
    """Discover and execute all Task 03 unit tests, then persist real CSV & JSON outputs."""
    resolved_tests = Path(tests_dir)
    resolved_outputs = Path(output_dir)
    resolved_outputs.mkdir(parents=True, exist_ok=True)

    loader = unittest.TestLoader()
    suite = loader.discover(
        start_dir=str(resolved_tests),
        pattern="test_*.py",
        top_level_dir=str(resolved_tests.parent),
    )

    result = StructuredTestResult()
    suite.run(result)

    total_tests = result.testsRun
    failed_tests = len(result.failures) + len(result.errors)
    skipped_tests = len(result.skipped)
    passed_tests = total_tests - failed_tests - skipped_tests

    category_counts = {
        "unauthorized_action": 0,
        "invalid_input": 0,
        "failed_tool": 0,
        "permission_boundary": 0,
    }
    for rec in result.records:
        cat = rec["test_category"]
        if cat in category_counts:
            category_counts[cat] += 1

    timestamp = (
        datetime.now(timezone.utc)
        .replace(microsecond=0)
        .isoformat()
        .replace("+00:00", "Z")
    )

    summary = {
        "total_tests": total_tests,
        "passed_tests": passed_tests,
        "failed_tests": failed_tests,
        "skipped_tests": skipped_tests,
        "unauthorized_action_tests": category_counts["unauthorized_action"],
        "invalid_input_tests": category_counts["invalid_input"],
        "failed_tool_tests": category_counts["failed_tool"],
        "permission_boundary_tests": category_counts["permission_boundary"],
        "execution_timestamp": timestamp,
        "overall_status": "PASS" if failed_tests == 0 and total_tests > 0 else "FAIL",
    }

    csv_path = resolved_outputs / "permission_test_results.csv"
    with csv_path.open("w", encoding="utf-8", newline="") as handle:
        writer = csv.DictWriter(handle, fieldnames=RESULTS_CSV_COLUMNS)
        writer.writeheader()
        for rec in result.records:
            writer.writerow(rec)

    json_path = resolved_outputs / "permission_test_summary.json"
    json_path.write_text(json.dumps(summary, indent=2), encoding="utf-8")

    return {
        "summary": summary,
        "output_files": {
            "csv": str(csv_path),
            "json": str(json_path),
        },
        "records": result.records,
    }
