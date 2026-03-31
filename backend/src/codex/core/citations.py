from __future__ import annotations

import re

CITATION_PATTERN = re.compile(r"\[Source\s+(\d+)\]")


def extract_citations(text: str) -> list[int]:
    """Extract all [Source N] citation numbers from generated text."""
    matches = CITATION_PATTERN.findall(text)
    return sorted(set(int(m) for m in matches))


def validate_citations(text: str, max_source: int) -> list[int]:
    """Return list of invalid citation numbers (out of range)."""
    cited = extract_citations(text)
    return [n for n in cited if n < 1 or n > max_source]
