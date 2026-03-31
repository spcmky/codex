from __future__ import annotations

import re
from dataclasses import dataclass, field

from codex.config import settings

SENTENCE_BOUNDARY = re.compile(r"(?<=[.!?])\s+")


@dataclass
class Chunk:
    text: str
    page_numbers: list[int] = field(default_factory=list)
    chunk_index: int = 0


def _split_sentences(text: str) -> list[str]:
    """Split text into sentences on common punctuation boundaries."""
    parts = SENTENCE_BOUNDARY.split(text)
    return [s.strip() for s in parts if s.strip()]


def _estimate_tokens(text: str) -> int:
    """Rough token estimate: ~4 chars per token for English."""
    return len(text) // 4


def chunk_pages(
    pages: list[tuple[str, int]],
    target_tokens: int | None = None,
    overlap_sentences: int | None = None,
) -> list[Chunk]:
    """
    Semantic-aware chunking of parsed pages.

    Strategy:
    1. Split each page into paragraphs (double newline)
    2. Split paragraphs into sentences
    3. Accumulate sentences into chunks up to target_tokens
    4. Overlap: carry the last N sentences into the next chunk
    """
    target = target_tokens or settings.chunk_target_tokens
    overlap = overlap_sentences or settings.chunk_overlap_sentences

    # Flatten pages into (sentence, page_number) pairs
    sentence_entries: list[tuple[str, int]] = []
    for text, page_num in pages:
        paragraphs = re.split(r"\n\s*\n", text)
        for para in paragraphs:
            para = para.strip()
            if not para:
                continue
            for sentence in _split_sentences(para):
                sentence_entries.append((sentence, page_num))

    if not sentence_entries:
        return []

    chunks: list[Chunk] = []
    current_sentences: list[str] = []
    current_pages: set[int] = set()
    current_tokens = 0
    chunk_idx = 0

    for sentence, page_num in sentence_entries:
        sent_tokens = _estimate_tokens(sentence)

        if current_tokens + sent_tokens > target and current_sentences:
            # Emit current chunk
            chunks.append(Chunk(
                text=" ".join(current_sentences),
                page_numbers=sorted(current_pages),
                chunk_index=chunk_idx,
            ))
            chunk_idx += 1

            # Carry overlap sentences into next chunk
            overlap_sents = current_sentences[-overlap:] if overlap > 0 else []
            current_sentences = list(overlap_sents)
            current_pages = set()
            current_tokens = sum(_estimate_tokens(s) for s in current_sentences)

            # Re-derive page numbers from overlap would require tracking — simplify
            # by just starting fresh page tracking from this point

        current_sentences.append(sentence)
        current_pages.add(page_num)
        current_tokens += sent_tokens

    # Emit final chunk
    if current_sentences:
        chunks.append(Chunk(
            text=" ".join(current_sentences),
            page_numbers=sorted(current_pages),
            chunk_index=chunk_idx,
        ))

    return chunks
