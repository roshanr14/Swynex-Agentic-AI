"""CLI entry point for Swynex Task 02: Local Agent Routing Workflow."""

from __future__ import annotations

import argparse
import json
from pathlib import Path

from src.workflow import run_workflow

PROJECT_ROOT = Path(__file__).resolve().parent
DEFAULT_INPUT_CSV = PROJECT_ROOT / "data" / "practice-data.csv"
DEFAULT_OUTPUT_DIR = PROJECT_ROOT / "outputs"


def main() -> int:
    """Execute the local routing workflow and print a concise summary."""
    parser = argparse.ArgumentParser(
        description="Task 02: Local Support Triage Agent Routing Workflow (Mock Tools)"
    )
    parser.add_argument(
        "--input",
        type=Path,
        default=DEFAULT_INPUT_CSV,
        help="Path to input practice-data.csv",
    )
    parser.add_argument(
        "--output-dir",
        type=Path,
        default=DEFAULT_OUTPUT_DIR,
        help="Directory where workflow_output.csv and workflow_output.json are written",
    )
    args = parser.parse_args()

    report = run_workflow(
        input_csv_path=args.input,
        output_dir=args.output_dir,
    )

    output_summary = {
        "summary": report["summary"],
        "output_files": report["output_files"],
    }
    print(json.dumps(output_summary, indent=2))
    return 0


if __name__ == "__main__":
    raise SystemExit(main())
