from __future__ import annotations

import io
from dataclasses import dataclass

from pypdf import PdfReader


class PDFParseError(Exception):
    """Raised when a PDF cannot be parsed."""


@dataclass
class ParsedPage:
    text: str
    page_number: int


def extract_pages(pdf_bytes: bytes) -> list[ParsedPage]:
    """Extract text from each page of a PDF.

    Raises PDFParseError for malformed or unreadable PDFs.
    """
    try:
        reader = PdfReader(io.BytesIO(pdf_bytes))
    except Exception as exc:
        raise PDFParseError(f"Failed to parse PDF: {exc}") from exc

    pages: list[ParsedPage] = []

    for i, page in enumerate(reader.pages):
        try:
            text = page.extract_text() or ""
        except Exception:
            text = ""
        text = text.strip()
        if text:
            pages.append(ParsedPage(text=text, page_number=i + 1))

    return pages


def get_page_count(pdf_bytes: bytes) -> int:
    """Return the number of pages in a PDF.

    Raises PDFParseError for malformed or unreadable PDFs.
    """
    try:
        reader = PdfReader(io.BytesIO(pdf_bytes))
    except Exception as exc:
        raise PDFParseError(f"Failed to parse PDF: {exc}") from exc
    return len(reader.pages)
