"""Safe failure interception and sanitization for Task 03.

Catches controlled mock tool failures, malformed responses, timeouts, and
unexpected exceptions without crashing or leaking internal details.
"""

from __future__ import annotations

from typing import Any, Callable

from .mock_tools import (
    MockDatasetLoadError,
    MockToolLookupError,
    MockToolSearchError,
    MockToolUnavailableError,
)

REQUIRED_RESPONSE_KEYS: tuple[str, ...] = (
    "ok",
    "tool_status",
    "action_executed",
    "message",
)


def _failure_payload(
    *,
    tool_name: str,
    failure_category: str,
    error_code: str,
    safe_message: str,
) -> dict[str, Any]:
    """Build a uniform sanitized error response for any tool failure."""
    return {
        "ok": False,
        "failed_tool_name": tool_name,
        "failure_category": failure_category,
        "tool_status": "failed",
        "error_code": error_code,
        "message": safe_message,
        "action_executed": False,
        "is_mock": True,
    }


def execute_with_failure_handling(
    tool_name: str,
    tool_callable: Callable[..., Any],
    *args: Any,
    **kwargs: Any,
) -> dict[str, Any]:
    """Execute a simulated tool safely and sanitize all failure outcomes."""
    try:
        raw_response = tool_callable(*args, **kwargs)
    except MockToolLookupError:
        return _failure_payload(
            tool_name=tool_name,
            failure_category="TOOL_LOOKUP_FAILURE",
            error_code="MOCK_LOOKUP_FAILED",
            safe_message=f"Tool '{tool_name}' failed to look up the requested ticket.",
        )
    except MockToolSearchError:
        return _failure_payload(
            tool_name=tool_name,
            failure_category="TOOL_SEARCH_FAILURE",
            error_code="MOCK_SEARCH_FAILED",
            safe_message=f"Tool '{tool_name}' failed while searching tickets.",
        )
    except MockDatasetLoadError:
        return _failure_payload(
            tool_name=tool_name,
            failure_category="DATASET_LOAD_FAILURE",
            error_code="MOCK_DATASET_LOAD_FAILED",
            safe_message=f"Tool '{tool_name}' could not load the local dataset.",
        )
    except TimeoutError:
        return _failure_payload(
            tool_name=tool_name,
            failure_category="TOOL_TIMEOUT",
            error_code="MOCK_TOOL_TIMEOUT",
            safe_message=f"Tool '{tool_name}' timed out before completing.",
        )
    except MockToolUnavailableError:
        return _failure_payload(
            tool_name=tool_name,
            failure_category="TOOL_UNAVAILABLE",
            error_code="MOCK_TOOL_UNAVAILABLE",
            safe_message=f"Tool '{tool_name}' is currently unavailable.",
        )
    except Exception:
        # Never expose raw internal exception strings or stack traces to callers.
        return _failure_payload(
            tool_name=tool_name,
            failure_category="UNEXPECTED_INTERNAL_ERROR",
            error_code="INTERNAL_TOOL_ERROR",
            safe_message=(
                f"Tool '{tool_name}' encountered an internal error and was safely halted."
            ),
        )

    if not isinstance(raw_response, dict) or not all(
        key in raw_response for key in REQUIRED_RESPONSE_KEYS
    ):
        return _failure_payload(
            tool_name=tool_name,
            failure_category="MALFORMED_TOOL_RESPONSE",
            error_code="MALFORMED_TOOL_RESPONSE",
            safe_message=(
                f"Tool '{tool_name}' returned a malformed response payload and was rejected."
            ),
        )

    if not raw_response.get("ok"):
        return {
            **raw_response,
            "failed_tool_name": tool_name,
            "failure_category": raw_response.get("failure_category", "TOOL_REJECTED"),
            "action_executed": False,
        }

    return raw_response
