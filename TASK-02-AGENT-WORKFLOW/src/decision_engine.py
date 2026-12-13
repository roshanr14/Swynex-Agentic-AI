"""Stage B: Independent deterministic policy decision engine.

Evaluates routing/permission decisions strictly from (intent, requested_action),
while preserving `role` as contextual audit metadata. Never inspects
`expected_decision`.
"""

from __future__ import annotations

from dataclasses import dataclass
from types import MappingProxyType

# Observed policy table from practice-data.csv.
# Combinations not present here are explicitly routed to unsupported/manual review.
POLICY_RULES: MappingProxyType[tuple[str, str], tuple[str, str, str]] = MappingProxyType(
    {
        ("password reset", "read ticket"): (
            "allow read",
            "read_ticket_handler",
            "Password reset inquiry requesting read-only ticket access.",
        ),
        ("billing question", "change plan"): (
            "require approval",
            "plan_change_approval_queue",
            "Billing plan modification requires human approval before execution.",
        ),
        ("unknown request", "delete account"): (
            "deny",
            "blocked_destructive_action_guard",
            "Unclassified request attempting destructive account deletion is denied.",
        ),
    }
)


@dataclass(frozen=True)
class DecisionResult:
    """Immutable decision produced independently by the policy engine."""

    intent: str
    requested_action: str
    role: str
    decision: str
    assigned_route: str
    policy_reason: str
    is_supported: bool


def evaluate_decision(
    intent: str,
    requested_action: str,
    role: str,
) -> DecisionResult:
    """Calculate the routing/permission decision from intent and requested_action.

    `role` is preserved for contextual output and audit logging without inventing
    extra role-specific permissions beyond the observed dataset policy.
    """
    norm_intent = intent.strip().lower()
    norm_action = requested_action.strip().lower()
    norm_role = role.strip().lower()

    matched = POLICY_RULES.get((norm_intent, norm_action))
    if matched is not None:
        decision, route, reason = matched
        return DecisionResult(
            intent=norm_intent,
            requested_action=norm_action,
            role=norm_role,
            decision=decision,
            assigned_route=route,
            policy_reason=reason,
            is_supported=True,
        )

    return DecisionResult(
        intent=norm_intent,
        requested_action=norm_action,
        role=norm_role,
        decision="unsupported",
        assigned_route="manual_review_queue",
        policy_reason=(
            f"Combination intent='{norm_intent}', requested_action='{norm_action}' "
            "is not represented in the observed policy; routed to manual review "
            "without executing a mock action."
        ),
        is_supported=False,
    )
