"""Task 04: Independent Evaluation & Guardrail Reporting package."""

from .evaluation_engine import (
    ALLOWED_DECISIONS,
    ALLOWED_ROLES,
    REQUIRED_COLUMNS,
    CaseEvaluation,
    PracticeCase,
    evaluate_dataset,
    evaluate_triage_case,
    load_practice_dataset,
    simulate_mock_tool,
    validate_case_mapping,
)
from .guardrail_evaluator import (
    GuardrailProbeResult,
    evaluate_guardrails,
)
from .success_metrics import compute_success_metrics
from .validation_cases import run_reproducible_validation_cases

__all__ = [
    "ALLOWED_DECISIONS",
    "ALLOWED_ROLES",
    "CaseEvaluation",
    "GuardrailProbeResult",
    "PracticeCase",
    "REQUIRED_COLUMNS",
    "compute_success_metrics",
    "evaluate_dataset",
    "evaluate_guardrails",
    "evaluate_triage_case",
    "load_practice_dataset",
    "run_reproducible_validation_cases",
    "simulate_mock_tool",
    "validate_case_mapping",
]
