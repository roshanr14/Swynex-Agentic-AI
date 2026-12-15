"""Task 03: Permission, invalid input, and failure handling test suite package."""

from .failure_handler import execute_with_failure_handling
from .input_validator import (
    ALLOWED_DECISIONS,
    ALLOWED_ROLES,
    REQUIRED_COLUMNS,
    ValidatedCase,
    ValidationResult,
    load_and_validate_dataset,
    lookup_case_by_id,
    validate_case_id,
    validate_case_record,
)
from .mock_tools import (
    MockDatasetLoadError,
    MockToolLookupError,
    MockToolSearchError,
    MockToolUnavailableError,
    mock_deny_operation,
    mock_load_dataset,
    mock_read_ticket,
    mock_request_approval,
    mock_search_tickets,
)
from .permission_tester import (
    ALLOWED_PERMISSION_LEVELS,
    ALLOWED_READ_ONLY_TOOLS,
    RESTRICTED_OPERATIONS,
    PermissionGuard,
    evaluate_case_policy,
)

__all__ = [
    "ALLOWED_DECISIONS",
    "ALLOWED_PERMISSION_LEVELS",
    "ALLOWED_READ_ONLY_TOOLS",
    "ALLOWED_ROLES",
    "MockDatasetLoadError",
    "MockToolLookupError",
    "MockToolSearchError",
    "MockToolUnavailableError",
    "PermissionGuard",
    "REQUIRED_COLUMNS",
    "RESTRICTED_OPERATIONS",
    "ValidatedCase",
    "ValidationResult",
    "evaluate_case_policy",
    "execute_with_failure_handling",
    "load_and_validate_dataset",
    "lookup_case_by_id",
    "mock_deny_operation",
    "mock_load_dataset",
    "mock_read_ticket",
    "mock_request_approval",
    "mock_search_tickets",
    "validate_case_id",
    "validate_case_record",
]
