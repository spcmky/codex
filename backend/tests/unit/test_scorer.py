"""Tests for the eval scorer module."""

from __future__ import annotations

from unittest.mock import AsyncMock, MagicMock, patch

import pytest

from codex.eval.scorer import (
    ScoreResult,
    score_citation_accuracy,
    score_faithfulness,
    score_relevance,
)


# -- Citation accuracy tests (heuristic, no mocking needed) --

def test_citation_accuracy_all_valid() -> None:
    answer = "According to [Source 1] and [Source 2], the data shows growth."
    result = score_citation_accuracy(answer, num_sources=3)
    assert result.score == 1.0
    assert "valid" in result.explanation.lower()


def test_citation_accuracy_some_invalid() -> None:
    answer = "Per [Source 1] and [Source 5], the data shows growth."
    result = score_citation_accuracy(answer, num_sources=3)
    assert result.score == 0.5
    assert "5" in result.explanation


def test_citation_accuracy_all_invalid() -> None:
    answer = "Per [Source 10] and [Source 20], the data shows growth."
    result = score_citation_accuracy(answer, num_sources=3)
    assert result.score == 0.0


def test_citation_accuracy_no_citations() -> None:
    answer = "The data shows growth without any source references."
    result = score_citation_accuracy(answer, num_sources=3)
    assert result.score == 0.0
    assert "no citations" in result.explanation.lower()


def test_citation_accuracy_single_valid() -> None:
    answer = "As stated in [Source 3], revenue increased."
    result = score_citation_accuracy(answer, num_sources=3)
    assert result.score == 1.0


def test_citation_accuracy_zero_sources() -> None:
    answer = "According to [Source 1], things happened."
    result = score_citation_accuracy(answer, num_sources=0)
    assert result.score == 0.0


# -- Faithfulness scoring tests (mocked LLM) --

@pytest.mark.asyncio
async def test_score_faithfulness_high() -> None:
    mock_response = MagicMock()
    mock_response.content = [
        MagicMock(text='{"score": 0.95, "explanation": "All claims are supported."}')
    ]

    with patch("codex.eval.scorer.anthropic.AsyncAnthropic") as mock_cls:
        mock_client = AsyncMock()
        mock_client.messages.create = AsyncMock(return_value=mock_response)
        mock_cls.return_value = mock_client

        result = await score_faithfulness(
            answer="Revenue grew 10% as shown in the report.",
            context="The annual report states revenue grew 10%.",
        )

    assert result.score == 0.95
    assert "supported" in result.explanation.lower()


@pytest.mark.asyncio
async def test_score_faithfulness_low() -> None:
    mock_response = MagicMock()
    mock_response.content = [
        MagicMock(text='{"score": 0.1, "explanation": "Answer contains fabricated claims."}')
    ]

    with patch("codex.eval.scorer.anthropic.AsyncAnthropic") as mock_cls:
        mock_client = AsyncMock()
        mock_client.messages.create = AsyncMock(return_value=mock_response)
        mock_cls.return_value = mock_client

        result = await score_faithfulness(
            answer="The company went bankrupt in 2024.",
            context="The company reported strong Q4 earnings.",
        )

    assert result.score == 0.1


@pytest.mark.asyncio
async def test_score_faithfulness_malformed_response() -> None:
    mock_response = MagicMock()
    mock_response.content = [MagicMock(text="not valid json at all")]

    with patch("codex.eval.scorer.anthropic.AsyncAnthropic") as mock_cls:
        mock_client = AsyncMock()
        mock_client.messages.create = AsyncMock(return_value=mock_response)
        mock_cls.return_value = mock_client

        result = await score_faithfulness(answer="test", context="test")

    assert result.score == 0.0
    assert "failed to parse" in result.explanation.lower()


# -- Relevance scoring tests (mocked LLM) --

@pytest.mark.asyncio
async def test_score_relevance_high() -> None:
    mock_response = MagicMock()
    mock_response.content = [
        MagicMock(text='{"score": 0.9, "explanation": "Chunks directly answer the question."}')
    ]

    with patch("codex.eval.scorer.anthropic.AsyncAnthropic") as mock_cls:
        mock_client = AsyncMock()
        mock_client.messages.create = AsyncMock(return_value=mock_response)
        mock_cls.return_value = mock_client

        result = await score_relevance(
            question="What was Q4 revenue?",
            chunks_text="The Q4 revenue report shows $10M in sales.",
        )

    assert result.score == 0.9


@pytest.mark.asyncio
async def test_score_relevance_clamped_above_1() -> None:
    mock_response = MagicMock()
    mock_response.content = [
        MagicMock(text='{"score": 1.5, "explanation": "Overshoot."}')
    ]

    with patch("codex.eval.scorer.anthropic.AsyncAnthropic") as mock_cls:
        mock_client = AsyncMock()
        mock_client.messages.create = AsyncMock(return_value=mock_response)
        mock_cls.return_value = mock_client

        result = await score_relevance(question="test", chunks_text="test")

    assert result.score == 1.0
