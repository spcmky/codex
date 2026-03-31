"""Scoring functions for RAG evaluation."""

from __future__ import annotations

from dataclasses import dataclass

import anthropic

from codex.config import settings
from codex.core.citations import extract_citations, validate_citations

_client: anthropic.AsyncAnthropic | None = None


def get_scorer_client() -> anthropic.AsyncAnthropic:
    """Return a shared AsyncAnthropic client for scoring."""
    global _client
    if _client is None:
        _client = anthropic.AsyncAnthropic(api_key=settings.anthropic_api_key)
    return _client


@dataclass
class ScoreResult:
    score: float
    explanation: str


# -- Faithfulness Scorer (LLM-as-judge) --

FAITHFULNESS_PROMPT = """\
You are an evaluation judge. Determine whether the ANSWER is fully grounded
in the provided CONTEXT. The answer should not contain claims that cannot be
verified from the context.

CONTEXT:
{context}

ANSWER:
{answer}

Rate faithfulness from 0.0 to 1.0:
- 1.0 = every claim is directly supported by the context
- 0.5 = some claims are supported, some are not verifiable
- 0.0 = the answer is mostly fabricated or contradicts the context

Return ONLY a JSON object with keys "score" (float) and "explanation" (string).
No markdown fences.
"""


async def score_faithfulness(
    answer: str,
    context: str,
) -> ScoreResult:
    """Score whether the answer is grounded in the retrieved context."""
    return await _llm_judge(
        FAITHFULNESS_PROMPT.format(context=context, answer=answer)
    )


# -- Relevance Scorer (LLM-as-judge) --

RELEVANCE_PROMPT = """\
You are an evaluation judge. Determine whether the RETRIEVED CHUNKS are
relevant to answering the QUESTION.

QUESTION:
{question}

RETRIEVED CHUNKS:
{chunks}

Rate relevance from 0.0 to 1.0:
- 1.0 = all chunks are highly relevant and useful for answering the question
- 0.5 = some chunks are relevant, others are noise
- 0.0 = none of the chunks help answer the question

Return ONLY a JSON object with keys "score" (float) and "explanation" (string).
No markdown fences.
"""


async def score_relevance(
    question: str,
    chunks_text: str,
) -> ScoreResult:
    """Score whether retrieved chunks are relevant to the question."""
    return await _llm_judge(
        RELEVANCE_PROMPT.format(question=question, chunks=chunks_text)
    )


# -- Citation Accuracy Scorer (heuristic) --

def score_citation_accuracy(
    answer: str,
    num_sources: int,
) -> ScoreResult:
    """Score citation accuracy using heuristic checks.

    Checks:
    - Are there any citations at all?
    - Are all citations valid (within source range)?
    - What fraction of citations are valid?
    """
    cited = extract_citations(answer)
    invalid = validate_citations(answer, max_source=num_sources)

    if not cited:
        return ScoreResult(
            score=0.0,
            explanation="No citations found in the answer.",
        )

    valid_count = len(cited) - len(invalid)
    total_count = len(cited)
    score = valid_count / total_count

    if invalid:
        explanation = (
            f"{valid_count}/{total_count} citations are valid. "
            f"Invalid citation numbers: {invalid}."
        )
    else:
        explanation = f"All {total_count} citations are valid and reference existing sources."

    return ScoreResult(score=score, explanation=explanation)


# -- Shared LLM judge helper --

async def _llm_judge(prompt: str) -> ScoreResult:
    """Call the LLM as a judge and parse the score response."""
    import json

    client = get_scorer_client()

    message = await client.messages.create(
        model=settings.llm_model,
        max_tokens=512,
        messages=[{"role": "user", "content": prompt}],
    )

    raw = message.content[0].text.strip()
    # Strip markdown fences if present
    if raw.startswith("```"):
        lines = raw.split("\n")
        lines = lines[1:]
        if lines and lines[-1].strip() == "```":
            lines = lines[:-1]
        raw = "\n".join(lines)

    try:
        parsed = json.loads(raw)
        score = float(parsed["score"])
        score = max(0.0, min(1.0, score))
        explanation = str(parsed.get("explanation", ""))
    except (json.JSONDecodeError, KeyError, ValueError):
        score = 0.0
        explanation = f"Failed to parse judge response: {raw[:200]}"

    return ScoreResult(score=score, explanation=explanation)
