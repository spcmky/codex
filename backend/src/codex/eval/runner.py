"""Eval harness runner -- CLI entry point.

Usage:
    python -m codex.eval.runner --dataset eval_dataset.json
    python -m codex.eval.runner --generate --top-k 4
"""

from __future__ import annotations

import argparse
import asyncio
import json
import sys
import time
from typing import Any

import anthropic
import chromadb

from codex.config import settings
from codex.core.citations import extract_citations
from codex.core.llm import SYSTEM_PROMPT, _build_context
from codex.core.retriever import RetrievedChunk, retrieve
from codex.core.vectorstore import VectorStore
from codex.eval.generator import EvalQAPair, generate_qa_pairs, qa_pairs_to_dicts
from codex.eval.scorer import (
    ScoreResult,
    score_citation_accuracy,
    score_faithfulness,
    score_relevance,
)


async def run_single_query(
    vectorstore: VectorStore,
    question: str,
    top_k: int = 4,
) -> dict[str, Any]:
    """Run a single question through the RAG pipeline (non-streaming)."""
    start = time.perf_counter()

    chunks = retrieve(vectorstore, question, top_k)
    context_block = _build_context(chunks)

    from codex.core.llm import get_anthropic_client
    client = get_anthropic_client()
    message = await client.messages.create(
        model=settings.llm_model,
        max_tokens=settings.max_tokens,
        system=SYSTEM_PROMPT,
        messages=[
            {
                "role": "user",
                "content": f"Context:\n{context_block}\n\nQuestion: {question}",
            }
        ],
    )

    answer = message.content[0].text
    elapsed = time.perf_counter() - start

    return {
        "answer": answer,
        "chunks": chunks,
        "context_block": context_block,
        "elapsed_seconds": round(elapsed, 3),
        "usage": {
            "input_tokens": message.usage.input_tokens,
            "output_tokens": message.usage.output_tokens,
        },
    }


async def evaluate_dataset(
    vectorstore: VectorStore,
    dataset: list[dict[str, str]],
    top_k: int = 4,
) -> dict[str, Any]:
    """Run evaluation on a full dataset and return scored report."""
    results: list[dict[str, Any]] = []
    faithfulness_scores: list[float] = []
    relevance_scores: list[float] = []
    citation_scores: list[float] = []

    for i, item in enumerate(dataset):
        question = item["question"]
        expected = item.get("expected_answer", "")
        print(f"[{i + 1}/{len(dataset)}] Evaluating: {question[:80]}...", file=sys.stderr)

        rag_result = await run_single_query(vectorstore, question, top_k)
        answer = rag_result["answer"]
        context = rag_result["context_block"]
        chunks = rag_result["chunks"]

        # Score
        faith = await score_faithfulness(answer, context)
        rel = await score_relevance(question, context)
        cite = score_citation_accuracy(answer, num_sources=len(chunks))

        faithfulness_scores.append(faith.score)
        relevance_scores.append(rel.score)
        citation_scores.append(cite.score)

        results.append({
            "question": question,
            "expected_answer": expected,
            "generated_answer": answer,
            "elapsed_seconds": rag_result["elapsed_seconds"],
            "usage": rag_result["usage"],
            "num_chunks_retrieved": len(chunks),
            "citations_found": extract_citations(answer),
            "scores": {
                "faithfulness": {"score": faith.score, "explanation": faith.explanation},
                "relevance": {"score": rel.score, "explanation": rel.explanation},
                "citation_accuracy": {"score": cite.score, "explanation": cite.explanation},
            },
        })

    def _mean(values: list[float]) -> float:
        return round(sum(values) / len(values), 3) if values else 0.0

    report = {
        "summary": {
            "total_questions": len(dataset),
            "mean_faithfulness": _mean(faithfulness_scores),
            "mean_relevance": _mean(relevance_scores),
            "mean_citation_accuracy": _mean(citation_scores),
        },
        "results": results,
    }

    return report


async def generate_synthetic_dataset(
    vectorstore: VectorStore,
    pairs_per_chunk: int = 2,
    max_chunks: int = 20,
) -> list[dict[str, str]]:
    """Generate a synthetic eval dataset from documents in the vectorstore."""
    collection = vectorstore.get_or_create_collection(name="documents")

    # Get some chunks from the collection
    stored = collection.get(
        limit=max_chunks,
        include=["documents", "metadatas"],
    )

    if not stored["documents"]:
        print("No documents found in vectorstore. Upload documents first.", file=sys.stderr)
        return []

    chunks_input = []
    for doc, meta in zip(stored["documents"], stored["metadatas"]):
        chunk_id = f"{meta.get('document_id', 'unknown')}_{meta.get('chunk_index', 0)}"
        chunks_input.append({"chunk_id": chunk_id, "text": doc})

    pairs = await generate_qa_pairs(chunks_input, pairs_per_chunk)
    return qa_pairs_to_dicts(pairs)


def parse_args(argv: list[str] | None = None) -> argparse.Namespace:
    parser = argparse.ArgumentParser(description="Codex RAG Evaluation Harness")
    parser.add_argument(
        "--dataset",
        type=str,
        default=None,
        help="Path to eval dataset JSON file",
    )
    parser.add_argument(
        "--generate",
        action="store_true",
        help="Generate synthetic dataset from uploaded documents",
    )
    parser.add_argument(
        "--top-k",
        type=int,
        default=4,
        help="Number of chunks to retrieve per query",
    )
    parser.add_argument(
        "--output",
        type=str,
        default="eval_results.json",
        help="Output path for evaluation report",
    )
    parser.add_argument(
        "--pairs-per-chunk",
        type=int,
        default=2,
        help="Q&A pairs per chunk when generating synthetic data",
    )
    return parser.parse_args(argv)


async def main(argv: list[str] | None = None) -> None:
    args = parse_args(argv)

    client = chromadb.HttpClient(
        host=settings.chroma_host,
        port=settings.chroma_port,
    )
    vectorstore = VectorStore(client)

    # Load or generate dataset
    if args.dataset:
        with open(args.dataset, encoding="utf-8") as f:
            dataset = json.load(f)
        print(f"Loaded {len(dataset)} eval items from {args.dataset}", file=sys.stderr)
    elif args.generate:
        print("Generating synthetic eval dataset...", file=sys.stderr)
        dataset = await generate_synthetic_dataset(
            vectorstore, pairs_per_chunk=args.pairs_per_chunk
        )
        if not dataset:
            sys.exit(1)
        # Save generated dataset for reuse
        gen_path = "eval_dataset_generated.json"
        with open(gen_path, "w", encoding="utf-8") as f:
            json.dump(dataset, f, indent=2)
        print(f"Saved generated dataset to {gen_path} ({len(dataset)} items)", file=sys.stderr)
    else:
        print("Error: provide --dataset or --generate", file=sys.stderr)
        sys.exit(1)

    # Run evaluation
    report = await evaluate_dataset(vectorstore, dataset, top_k=args.top_k)

    # Output
    report_json = json.dumps(report, indent=2)
    print(report_json)

    with open(args.output, "w", encoding="utf-8") as f:
        f.write(report_json)

    print(f"\nReport saved to {args.output}", file=sys.stderr)

    # Print summary
    s = report["summary"]
    print(f"\n--- Eval Summary ---", file=sys.stderr)
    print(f"Questions:          {s['total_questions']}", file=sys.stderr)
    print(f"Mean Faithfulness:  {s['mean_faithfulness']}", file=sys.stderr)
    print(f"Mean Relevance:     {s['mean_relevance']}", file=sys.stderr)
    print(f"Mean Citation Acc:  {s['mean_citation_accuracy']}", file=sys.stderr)


if __name__ == "__main__":
    asyncio.run(main())
