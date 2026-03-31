# ADR-005: LLM-as-Judge Eval Harness

## Status

Accepted

## Context

RAG systems are difficult to evaluate with traditional metrics. Retrieval quality (did we find the right chunks?) and generation quality (is the answer accurate, well-cited, and grounded in the context?) are both subjective. The standard approaches:

1. **Manual review** -- Gold standard for accuracy, but does not scale and cannot run in CI.
2. **BLEU/ROUGE/BERTScore** -- Automated text similarity metrics. Require reference answers and correlate poorly with human judgment for open-ended Q&A.
3. **LLM-as-judge** -- Use a language model to evaluate responses against criteria (faithfulness, relevance, citation accuracy). Correlates well with human judgment, scales automatically, and can run in CI.

Our requirements:

- Detect regressions when chunking, retrieval, or prompt logic changes
- Run without human intervention
- Produce a pass/fail signal suitable for CI gating
- Evaluate multiple quality dimensions (not just "is the answer correct?")

## Decision

We build an eval harness that:

1. Defines a set of test cases as `(document, question, expected_criteria)` tuples
2. Runs each question through the full RAG pipeline (retrieval + generation)
3. Sends the question, retrieved context, and generated answer to an LLM evaluator
4. The evaluator scores the response on:
   - **Faithfulness** -- Is the answer grounded in the provided context? Does it avoid hallucination?
   - **Relevance** -- Does the answer address the question asked?
   - **Citation accuracy** -- Are `[Source N]` references present and do they correspond to the correct retrieved chunks?
   - **Completeness** -- Does the answer cover the key points available in the context?
5. Each dimension is scored on a 1-5 scale. A test case fails if any dimension falls below a configurable threshold.

The eval harness lives in `codex.eval` and can be invoked via a CLI command or as part of the test suite.

## Consequences

**Benefits:**

- **Regression detection** -- Changes to chunking parameters, retrieval logic, or prompt construction that degrade answer quality will be caught before merge.
- **Multi-dimensional evaluation** -- A single "good/bad" metric hides important distinctions. Scoring faithfulness and citation accuracy separately reveals whether a regression is in retrieval (wrong chunks) or generation (wrong answer from right chunks).
- **Reproducible** -- Test cases are version-controlled. The same eval suite runs locally and in CI.
- **Extensible** -- Adding new test cases is just adding a new tuple. Adding new evaluation dimensions is adding a new rubric item to the judge prompt.

**Tradeoffs:**

- **Cost** -- Each eval run makes LLM API calls for both generation and judging. For a suite of 20 test cases, this is ~40 API calls. Running on every commit is expensive; running on PR or nightly is more practical.
- **Non-determinism** -- LLM judges are not perfectly consistent. The same response may score 4 on one run and 3 on another. Mitigated by setting the threshold conservatively (e.g., fail on score < 3, not < 5) and averaging multiple judge runs if needed.
- **Circular dependency** -- Using an LLM to judge LLM output has a bootstrapping problem: the judge can have blind spots that match the generator's blind spots. Mitigated by using explicit rubrics and periodically validating judge scores against human review.
- **Maintenance** -- Test cases need to be updated when documents change. Stale test cases will produce false failures.
