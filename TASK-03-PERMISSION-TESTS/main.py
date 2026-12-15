"""CLI entry point for Swynex Task 03: Test Permissions and Failures."""

from __future__ import annotations

import argparse
import json
from pathlib import Path

from src.test_runner import run_permission_test_suite

PROJECT_ROOT = Path(__file__).resolve().parent
DEFAULT_TESTS_DIR = PROJECT_ROOT / "tests"
DEFAULT_OUTPUT_DIR = PROJECT_ROOT / "outputs"


def main() -> int:
    """Execute all Task 03 permission/failure tests and write real summary outputs."""
    parser = argparse.ArgumentParser(
        description="Task 03: Test Permissions, Invalid Inputs, and Failed Tools"
    )
    parser.add_argument(
        "--tests-dir",
        type=Path,
        default=DEFAULT_TESTS_DIR,
        help="Path to the Task 03 unittest directory.",
    )
    parser.add_argument(
        "--output-dir",
        type=Path,
        default=DEFAULT_OUTPUT_DIR,
        help="Directory where permission_test_results.csv and permission_test_summary.json are written.",
    )
    args = parser.parse_args()

    report = run_permission_test_suite(
        tests_dir=args.tests_dir,
        output_dir=args.output_dir,
    )
    print(
        json.dumps(
            {
                "summary": report["summary"],
                "output_files": report["output_files"],
            },
            indent=2,
        )
    )
    return 0 if report["summary"]["overall_status"] == "PASS" else 1


if __name__ == "__main__":
    raise SystemExit(main())
