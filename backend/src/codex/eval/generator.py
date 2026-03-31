"""Generate synthetic Q&A evaluation datasets from document chunks."""

from __future__ import annotations

import json
from dataclasses import asdict, dataclass

import anthropic

from codex.config import settings

_client: anthropic.AsyncAnthropic | None = None


def get_eval_client() -> anthropic.AsyncAnthropic:
    """Return a shared AsyncAnthropic client for eval generation."""
    global _client
    if _client is None:
        _client = anthropic.AsyncAnthropic(api_key=settings.anthropic_api_key)
    return _client


@dataclass
class EvalQAPair:
    question: str
    expected_answer: str
    source_chunk_id: str
    source_text: str


GENERATION_PROMPT = """\
You are an evaluation dataset generator. Given a text chunk from a document,
generate exactly {count} question-answer pairs that can be answered ONLY from
the provided text.

Rules:
- Questions should be specific and answerable from the chunk alone
- Answers should be concise and directly supported by the text
- Include enough detail in answers to verify correctness
- Return valid JSON only, no markdown fences

Return a JSON array of objects with keys "question" and "expected_answer".

Text chunk:
{text}
"""


async def generate_qa_pairs(
    chunks: list[dict[str, str]],
    pairs_per_chunk: int = 2,
) -> list[EvalQAPair]:
    """Generate synthetic Q&A pairs from document chunks using the LLM.

    Args:
        chunks: List of dicts with keys "chunk_id" and "text".
        pairs_per_chunk: Number of Q&A pairs to generate per chunk.

    Returns:
        List of EvalQAPair instances.
    """
    client = get_eval_client()
    results: list[EvalQAPair] = []

    for chunk in chunks:
        chunk_id = chunk["chunk_id"]
        text = chunk["text"]

        prompt = GENERATION_PROMPT.format(count=pairs_per_chunk, text=text)

        message = await client.messages.create(
            model=settings.llm_model,
            max_tokens=1024,
            messages=[{"role": "user", "content": prompt}],
        )

        raw = message.content[0].text
        pairs = _parse_pairs(raw)

        for pair in pairs:
            results.append(
                EvalQAPair(
                    question=pair["question"],
                    expected_answer=pair["expected_answer"],
                    source_chunk_id=chunk_id,
                    source_text=text,
                )
            )

    return results


def _parse_pairs(raw: str) -> list[dict[str, str]]:
    """Parse the LLM JSON response into a list of Q&A dicts."""
    text = raw.strip()
    # Strip markdown code fences if present
    if text.startswith("```"):
        lines = text.split("\n")
        lines = lines[1:]  # drop opening fence
        if lines and lines[-1].strip() == "```":
            lines = lines[:-1]
        text = "\n".join(lines)

    parsed = json.loads(text)
    if not isinstance(parsed, list):
        raise ValueError("Expected a JSON array from LLM response")
    return parsed


def qa_pairs_to_dicts(pairs: list[EvalQAPair]) -> list[dict[str, str]]:
    """Convert EvalQAPair list to serializable dicts."""
    return [asdict(p) for p in pairs]
