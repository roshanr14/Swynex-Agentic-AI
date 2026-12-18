"""CLI entry point for Swynex Task 04: Deliver Evaluation Report."""

from __future__ import annotations

import argparse
import json
from pathlib import Path

from src.report_generator import generate_all_artifacts

PROJECT_ROOT = Path(__file__).resolve().parent


def main() -> int:
    """Run Task 04 evaluation, guardrail probes, validation cases, and unit tests."""
    parser = argparse.ArgumentParser(
        description="Task 04: Evaluate Support Triage Agent & Generate Report"
    )
    parser.add_argument(
        "--skip-tests",
        action="store_true",
        help="Generate evaluation artifacts without re-running unittest discovery.",
    )
    args = parser.parse_args()

    result = generate_all_artifacts(
        project_root=PROJECT_ROOT,
        run_tests=not args.skip_tests,
    )
    print(json.dumps(result, indent=2))
    test_status = result["summary"]["automated_tests"]["overall_status"]
    return 0 if test_status in {"PASS", "NOT_RUN"} else 1


if __name__ == "__main__":
    raise SystemExit(main())
