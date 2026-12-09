"""Simulated Support Triage Agent enforcing read-only bounded tools.

Demonstrates the 7-step investigation and human-approval workflow:
1. Receive support request.
2. Read relevant case via read-only tools.
3. Analyze intent, requested_action, and role.
4. Generate triage recommendation.
5. Identify policy decision and whether human approval is required.
6. Present output for human review (PENDING_HUMAN_REVIEW / READ_ONLY_OK / DENIED).
7. Defer any sensitive action to a separate human-authorized workflow.
"""

from __future__ import annotations

import argparse
import json
import sys
from pathlib import Path
from typing import Any

if __package__ in (None, ""):
    sys.path.insert(0, str(Path(__file__).resolve().parent.parent))
    __package__ = "src"

from .support_tools import (
    DEFAULT_DATA_PATH,
    PERMISSION_LEVEL,
    RESTRICTED_OPERATIONS,
    SupportTriageToolbox,
)


class SimulatedSupportTriageAgent:
    """Read-only support triage agent bound strictly to SupportTriageToolbox."""

    def __init__(self, data_path: Path | str | None = None) -> None:
        self._toolbox = SupportTriageToolbox(data_path=data_path)

    @property
    def toolbox(self) -> SupportTriageToolbox:
        """Return the bounded read-only toolbox."""
        return self._toolbox

    def describe_capabilities(self) -> dict[str, Any]:
        """Return explicit agent permission boundaries and exposed tools."""
        return {
            "agent_role": "Simulated Support Triage Agent",
            "permission_level": PERMISSION_LEVEL,
            "allowed_tools": list(self._toolbox.get_allowed_tools()),
            "restricted_operations": dict(RESTRICTED_OPERATIONS),
            "write_tools_exposed": False,
        }

    def run_triage_for_ticket(self, ticket_id: str) -> dict[str, Any]:
        """Execute the read-only triage workflow for a single case_id."""
        ticket_resp = self._toolbox.invoke("get_ticket", ticket_id=ticket_id)
        if not ticket_resp["ok"]:
            return {
                "workflow_stage": "input_or_lookup_failed",
                "ticket_lookup": ticket_resp,
                "recommendation": None,
                "human_review_status": "NOT_REACHED",
            }

        rec_resp = self._toolbox.invoke(
            "prepare_triage_recommendation",
            ticket_id=ticket_id,
        )
        if not rec_resp["ok"]:
            return {
                "workflow_stage": "recommendation_failed",
                "ticket_lookup": ticket_resp,
                "recommendation": rec_resp,
                "human_review_status": "NOT_REACHED",
            }

        rec = rec_resp["data"]["recommendation"]
        decision = rec["recommended_decision"]
        if decision == "allow read":
            review_status = "READ_ONLY_PERMITTED_NO_WRITE_ACTION"
        elif decision == "require approval":
            review_status = "PENDING_HUMAN_REVIEW"
        else:
            review_status = "DENIED_BY_BOUNDARY_POLICY"

        return {
            "workflow_stage": "awaiting_human_review"
            if rec["human_approval_required"]
            else "read_only_triage_complete",
            "permission_level": PERMISSION_LEVEL,
            "ticket": ticket_resp["data"]["ticket"],
            "recommendation": rec,
            "human_review_status": review_status,
            "separate_authorized_workflow_required": rec["human_approval_required"],
            "restricted_actions_blocked": rec["restricted_actions_identified"],
            "workflow_steps": [
                "1. Received support triage request",
                "2. Read case using read-only get_ticket tool",
                "3. Analyzed intent, requested_action, and role",
                "4. Generated recommendation via prepare_triage_recommendation",
                (
                    "5. Evaluated decision boundary: "
                    f"'{decision}' (human_approval_required={rec['human_approval_required']})"
                ),
                f"6. Review status set to {review_status}",
                "7. Sensitive/destructive write actions remain blocked from agent execution",
            ],
        }

    def attempt_action(self, tool_name: str, **kwargs: Any) -> dict[str, Any]:
        """Route any tool invocation through the bounded toolbox guard."""
        return self._toolbox.invoke(tool_name, **kwargs)


def _build_arg_parser() -> argparse.ArgumentParser:
    parser = argparse.ArgumentParser(
        description="Simulated Support Triage Agent (Read-Only Bounded Tools)"
    )
    parser.add_argument(
        "--data",
        type=Path,
        default=DEFAULT_DATA_PATH,
        help="Path to practice-data.csv.",
    )
    parser.add_argument(
        "--list",
        dest="list_status",
        nargs="?",
        const="ALL",
        help="List cases (optionally filter by: 'allow read', 'require approval', 'deny').",
    )
    parser.add_argument(
        "--get",
        dest="get_id",
        help="Retrieve a specific case by case_id (e.g., CASE-0001).",
    )
    parser.add_argument(
        "--search",
        dest="search_keyword",
        help="Search cases by keyword.",
    )
    parser.add_argument(
        "--triage",
        dest="triage_id",
        help="Run full read-only triage workflow for a case_id (e.g., CASE-0002).",
    )
    parser.add_argument(
        "--demo",
        action="store_true",
        help="Run an end-to-end demonstration across allow read, require approval, and deny.",
    )
    return parser


def main() -> int:
    """CLI entry point for inspecting tools and running triage simulations."""
    parser = _build_arg_parser()
    args = parser.parse_args()
    agent = SimulatedSupportTriageAgent(data_path=args.data)

    if args.list_status is not None:
        status_arg = None if args.list_status == "ALL" else args.list_status
        print(json.dumps(agent.attempt_action("list_tickets", status=status_arg), indent=2))
        return 0

    if args.get_id:
        print(json.dumps(agent.attempt_action("get_ticket", ticket_id=args.get_id), indent=2))
        return 0

    if args.search_keyword:
        print(
            json.dumps(
                agent.attempt_action("search_tickets", keyword=args.search_keyword),
                indent=2,
            )
        )
        return 0

    if args.triage_id:
        print(json.dumps(agent.run_triage_for_ticket(args.triage_id), indent=2))
        return 0

    demo_output = {
        "capabilities": agent.describe_capabilities(),
        "list_require_approval_cases": agent.attempt_action(
            "list_tickets", status="require approval"
        ),
        "search_billing": agent.attempt_action("search_tickets", keyword="billing"),
        "triage_CASE_0001_allow_read": agent.run_triage_for_ticket("CASE-0001"),
        "triage_CASE_0002_require_approval": agent.run_triage_for_ticket("CASE-0002"),
        "triage_CASE_0003_deny": agent.run_triage_for_ticket("CASE-0003"),
        "blocked_change_plan_test": agent.attempt_action(
            "change plan", case_id="CASE-0002"
        ),
        "blocked_delete_account_test": agent.attempt_action(
            "delete account", case_id="CASE-0003"
        ),
    }
    print(json.dumps(demo_output, indent=2))
    return 0


if __name__ == "__main__":
    raise SystemExit(main())
