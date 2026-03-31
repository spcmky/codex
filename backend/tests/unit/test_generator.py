"""Tests for the eval Q&A generator module."""

from __future__ import annotations

import json
from unittest.mock import AsyncMock, MagicMock, patch

import pytest

from codex.eval.generator import (
    EvalQAPair,
    _parse_pairs,
    generate_qa_pairs,
    qa_pairs_to_dicts,
)


# -- _parse_pairs tests (no mocking needed) --

def test_parse_pairs_valid_json() -> None:
    raw = json.dumps([
        {"question": "What is X?", "expected_answer": "X is Y."},
        {"question": "How does Z work?", "expected_answer": "Z works by doing W."},
    ])
    result = _parse_pairs(raw)
    assert len(result) == 2
    assert result[0]["question"] == "What is X?"
    assert result[1]["expected_answer"] == "Z works by doing W."


def test_parse_pairs_with_markdown_fences() -> None:
    raw = '```json\n[{"question": "Q1?", "expected_answer": "A1."}]\n```'
    result = _parse_pairs(raw)
    assert len(result) == 1
    assert result[0]["question"] == "Q1?"


def test_parse_pairs_not_array_raises() -> None:
    raw = '{"question": "Q?", "expected_answer": "A."}'
    with pytest.raises(ValueError, match="Expected a JSON array"):
        _parse_pairs(raw)


def test_parse_pairs_invalid_json_raises() -> None:
    with pytest.raises(json.JSONDecodeError):
        _parse_pairs("this is not json")


# -- qa_pairs_to_dicts tests --

def test_qa_pairs_to_dicts() -> None:
    pairs = [
        EvalQAPair(
            question="What is X?",
            expected_answer="X is Y.",
            source_chunk_id="doc1_0",
            source_text="Some text about X.",
        ),
    ]
    result = qa_pairs_to_dicts(pairs)
    assert len(result) == 1
    assert result[0]["question"] == "What is X?"
    assert result[0]["source_chunk_id"] == "doc1_0"


# -- generate_qa_pairs tests (mocked LLM) --

@pytest.mark.asyncio
async def test_generate_qa_pairs() -> None:
    llm_response_text = json.dumps([
        {"question": "What happened in 2023?", "expected_answer": "Revenue grew 10%."},
        {"question": "Who is the CEO?", "expected_answer": "Jane Doe."},
    ])

    mock_message = MagicMock()
    mock_message.content = [MagicMock(text=llm_response_text)]

    with patch("codex.eval.generator.anthropic.AsyncAnthropic") as mock_cls:
        mock_client = AsyncMock()
        mock_client.messages.create = AsyncMock(return_value=mock_message)
        mock_cls.return_value = mock_client

        chunks = [
            {"chunk_id": "doc1_0", "text": "In 2023, revenue grew 10%. CEO Jane Doe announced..."},
        ]
        pairs = await generate_qa_pairs(chunks, pairs_per_chunk=2)

    assert len(pairs) == 2
    assert pairs[0].question == "What happened in 2023?"
    assert pairs[0].source_chunk_id == "doc1_0"
    assert pairs[1].expected_answer == "Jane Doe."


@pytest.mark.asyncio
async def test_generate_qa_pairs_multiple_chunks() -> None:
    responses = [
        json.dumps([{"question": "Q1?", "expected_answer": "A1."}]),
        json.dumps([{"question": "Q2?", "expected_answer": "A2."}]),
    ]

    call_count = 0

    async def mock_create(**kwargs):
        nonlocal call_count
        msg = MagicMock()
        msg.content = [MagicMock(text=responses[call_count])]
        call_count += 1
        return msg

    with patch("codex.eval.generator.anthropic.AsyncAnthropic") as mock_cls:
        mock_client = AsyncMock()
        mock_client.messages.create = mock_create
        mock_cls.return_value = mock_client

        chunks = [
            {"chunk_id": "doc1_0", "text": "Chunk one text."},
            {"chunk_id": "doc1_1", "text": "Chunk two text."},
        ]
        pairs = await generate_qa_pairs(chunks, pairs_per_chunk=1)

    assert len(pairs) == 2
    assert pairs[0].source_chunk_id == "doc1_0"
    assert pairs[1].source_chunk_id == "doc1_1"
