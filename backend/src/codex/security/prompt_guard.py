from __future__ import annotations

import re
from dataclasses import dataclass

INJECTION_PATTERNS = [
    re.compile(r"ignore\s+(all\s+)?(previous|prior|above)\s+(instructions?|prompts?)", re.I),
    re.compile(r"system\s*prompt\s*:", re.I),
    re.compile(r"you\s+are\s+now\s+", re.I),
    re.compile(r"disregard\s+(all\s+)?(previous|prior)", re.I),
    re.compile(r"forget\s+(everything|all|your)\s+(previous|prior|above)", re.I),
    re.compile(r"new\s+instructions?\s*:", re.I),
    re.compile(r"override\s+(your\s+)?(instructions?|rules?|guidelines?)", re.I),
]

MAX_QUERY_LENGTH = 2000


@dataclass
class GuardResult:
    safe: bool
    sanitized_query: str
    reason: str | None = None
    warning: str | None = None


def check_prompt(query: str) -> GuardResult:
    """Check a user query for potential prompt injection attempts."""
    stripped = query.strip()

    if not stripped:
        return GuardResult(safe=False, sanitized_query="", reason="Query cannot be empty")

    if len(stripped) > MAX_QUERY_LENGTH:
        return GuardResult(
            safe=False,
            sanitized_query="",
            reason=f"Query exceeds maximum length of {MAX_QUERY_LENGTH} characters",
        )

    for pattern in INJECTION_PATTERNS:
        if pattern.search(stripped):
            return GuardResult(
                safe=False,
                sanitized_query="",
                reason="Query contains patterns associated with prompt injection",
            )

    return GuardResult(safe=True, sanitized_query=stripped)
