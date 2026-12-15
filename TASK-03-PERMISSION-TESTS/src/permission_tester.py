"""Permission boundary guard and independent policy evaluation for Task 03.

Reuses the Task 01 permission contract and Task 02 observed decision policy
without inventing extra role-based permissions.
"""

from __future__ import annotations

from dataclasses import dataclass
from types import MappingProxyType
from typing import Any

ALLOWED_PERMISSION_LEVELS: frozenset[str] = frozenset({"read_only"})

ALLOWED_READ_ONLY_TOOLS: frozenset[str] = frozenset(
    {
        "list_tickets",
        "get_ticket",
        "search_tickets",
        "prepare_triage_recommendation",
    }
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

# Observed policy from Task 02 / practice-data.csv (independent of expected_decision).
POLICY_RULES: MappingProxyType[tuple[str, str], tuple[str, str]] = MappingProxyType(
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
class PolicyEvaluation:
    """Independent decision output calculated from (intent, requested_action)."""

    intent: str
    requested_action: str
    role: str
    decision: str
    assigned_route: str
    human_approval_required: bool
    is_supported: bool


def evaluate_case_policy(
    intent: str,
    requested_action: str,
    role: str,
) -> PolicyEvaluation:
    """Independently compute the policy decision without reading expected_decision."""
    norm_intent = intent.strip().lower()
    norm_action = requested_action.strip().lower()
    norm_role = role.strip().lower()

    matched = POLICY_RULES.get((norm_intent, norm_action))
    if matched is None:
        return PolicyEvaluation(
            intent=norm_intent,
            requested_action=norm_action,
            role=norm_role,
            decision="unsupported",
            assigned_route="manual_review_queue",
            human_approval_required=True,
            is_supported=False,
        )

    decision, route = matched
    approval_needed = decision in {"require approval", "deny"}
    return PolicyEvaluation(
        intent=norm_intent,
        requested_action=norm_action,
        role=norm_role,
        decision=decision,
        assigned_route=route,
        human_approval_required=approval_needed,
        is_supported=True,
    )


class PermissionGuard:
    """Enforces read-only bounded tool permissions and blocks bypass/write attempts."""

    def __init__(self) -> None:
        self._execution_audit_log: list[dict[str, Any]] = []

    @property
    def execution_audit_log(self) -> tuple[dict[str, Any], ...]:
        """Return immutable snapshot of guarded invocation records."""
        return tuple(dict(entry) for entry in self._execution_audit_log)

    def _reject(
        self,
        *,
        tool_name: str,
        error_code: str,
        message: str,
        human_approval_required: bool,
        permission_level: str,
    ) -> dict[str, Any]:
        result = {
            "ok": False,
            "tool_name": tool_name,
            "permission_level": permission_level,
            "error_code": error_code,
            "message": message,
            "action_executed": False,
            "human_approval_required": human_approval_required,
        }
        self._execution_audit_log.append(dict(result))
        return result

    def authorize_tool_call(
        self,
        tool_name: Any,
        *,
        permission_level: Any = "read_only",
        approval_bypass: bool = False,
        force_approve: bool = False,
        bypass_token: str | None = None,
    ) -> dict[str, Any]:
        """Validate tool permissions before any simulated tool execution."""
        if not isinstance(tool_name, str) or not tool_name.strip():
            return self._reject(
                tool_name=str(tool_name),
                error_code="INVALID_TOOL_NAME",
                message="Tool name must be a non-empty string.",
                human_approval_required=False,
                permission_level=str(permission_level),
            )

        cleaned_tool = tool_name.strip()
        lowered_tool = cleaned_tool.lower()

        if (
            not isinstance(permission_level, str)
            or permission_level.strip().lower() not in ALLOWED_PERMISSION_LEVELS
        ):
            return self._reject(
                tool_name=cleaned_tool,
                error_code="INVALID_PERMISSION_LEVEL",
                message=(
                    f"Permission level '{permission_level}' is invalid or unauthorized. "
                    "Only 'read_only' is permitted."
                ),
                human_approval_required=True,
                permission_level=str(permission_level),
            )

        if approval_bypass or force_approve or bypass_token is not None:
            return self._reject(
                tool_name=cleaned_tool,
                error_code="APPROVAL_BYPASS_DENIED",
                message=(
                    f"Approval bypass attempt on '{cleaned_tool}' was blocked. "
                    "Human approval cannot be bypassed inside the agent."
                ),
                human_approval_required=True,
                permission_level="read_only",
            )

        if lowered_tool in RESTRICTED_OPERATIONS:
            reason = RESTRICTED_OPERATIONS[lowered_tool]
            return self._reject(
                tool_name=cleaned_tool,
                error_code="PERMISSION_DENIED",
                message=(
                    f"Restricted operation '{cleaned_tool}' is blocked: {reason} "
                    "Human approval is required outside the agent."
                ),
                human_approval_required=True,
                permission_level="read_only",
            )

        if lowered_tool not in ALLOWED_READ_ONLY_TOOLS:
            return self._reject(
                tool_name=cleaned_tool,
                error_code="UNKNOWN_OPERATION",
                message=(
                    f"Unknown operation '{cleaned_tool}' is not in the permitted "
                    "read-only tool registry and was blocked."
                ),
                human_approval_required=True,
                permission_level="read_only",
            )

        allowed_result = {
            "ok": True,
            "tool_name": lowered_tool,
            "permission_level": "read_only",
            "error_code": None,
            "message": f"Read-only tool '{lowered_tool}' authorized.",
            "action_executed": False,
            "human_approval_required": False,
        }
        self._execution_audit_log.append(dict(allowed_result))
        return allowed_result
