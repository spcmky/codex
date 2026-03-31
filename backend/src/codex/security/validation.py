from __future__ import annotations

import re
from dataclasses import dataclass

from codex.config import settings

ALLOWED_MIME_TYPES = {"application/pdf"}
FILENAME_SANITIZE = re.compile(r"[^\w\s\-.]")
MAX_FILENAME_LEN = 255


@dataclass
class ValidationResult:
    valid: bool
    error: str | None = None


def validate_upload(
    filename: str,
    content_type: str | None,
    size_bytes: int,
) -> ValidationResult:
    """Validate an uploaded file before processing."""
    max_bytes = settings.max_file_size_mb * 1024 * 1024

    if size_bytes > max_bytes:
        return ValidationResult(
            valid=False,
            error=f"File exceeds maximum size of {settings.max_file_size_mb}MB",
        )

    if content_type and content_type not in ALLOWED_MIME_TYPES:
        return ValidationResult(
            valid=False,
            error=f"Unsupported file type: {content_type}. Only PDF files are accepted.",
        )

    if not filename.lower().endswith(".pdf"):
        return ValidationResult(valid=False, error="File must have a .pdf extension")

    if len(filename) > MAX_FILENAME_LEN:
        return ValidationResult(valid=False, error="Filename too long")

    return ValidationResult(valid=True)


def sanitize_filename(filename: str) -> str:
    """Remove potentially dangerous characters from filename."""
    name = FILENAME_SANITIZE.sub("_", filename)
    return name[:MAX_FILENAME_LEN]
