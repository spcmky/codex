from __future__ import annotations

from dataclasses import dataclass

from pypdf import PdfReader


@dataclass
class ParsedPage:
    text: str
    page_number: int


def extract_pages(pdf_bytes: bytes) -> list[ParsedPage]:
    """Extract text from each page of a PDF."""
    import io

    reader = PdfReader(io.BytesIO(pdf_bytes))
    pages: list[ParsedPage] = []

    for i, page in enumerate(reader.pages):
        text = page.extract_text() or ""
        text = text.strip()
        if text:
            pages.append(ParsedPage(text=text, page_number=i + 1))

    return pages


def get_page_count(pdf_bytes: bytes) -> int:
    import io

    reader = PdfReader(io.BytesIO(pdf_bytes))
    return len(reader.pages)
