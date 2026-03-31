# ADR-002: Semantic Paragraph-Based Chunking with Sentence Overlap

## Status

Accepted

## Context

Text chunking directly impacts retrieval quality. The two dominant approaches are:

1. **Naive character/token splitting** -- Split every N characters with a fixed overlap window. Simple to implement, but splits mid-sentence and mid-paragraph, destroying semantic coherence.
2. **Semantic-aware splitting** -- Respect paragraph and sentence boundaries, accumulating sentences into chunks up to a token target. More complex, but produces chunks that represent coherent ideas.

Our documents are technical PDFs where a single paragraph often contains a complete concept. Splitting mid-paragraph means a retrieval hit might return half a thought, degrading both the context provided to the LLM and the citation quality for the user.

## Decision

We implement a paragraph-first, sentence-granular chunking strategy:

1. Split page text on double newlines to identify paragraph boundaries
2. Split paragraphs into sentences using punctuation-based regex (`(?<=[.!?])\s+`)
3. Accumulate sentences into a chunk until the token target is reached (~512 tokens, estimated at ~4 chars/token)
4. When a chunk is full, carry the last 2 sentences into the next chunk as overlap
5. Track which page numbers are represented in each chunk for citation metadata

The token target and overlap count are configurable via environment variables (`CODEX_CHUNK_TARGET_TOKENS`, `CODEX_CHUNK_OVERLAP_SENTENCES`).

## Consequences

**Benefits:**

- Chunks align with semantic boundaries, so retrieval hits return coherent passages
- Sentence-level overlap preserves cross-chunk context, reducing information loss at boundaries
- Page number tracking enables accurate source citations in the generated answer
- Token target is tunable per deployment without code changes

**Tradeoffs:**

- The sentence regex is English-centric and may misfire on abbreviations (e.g., "Dr. Smith") or non-standard punctuation. For a PDF Q&A tool targeting English technical documents, this is acceptable.
- Token estimation via character count (~4 chars/token) is approximate. Actual token counts will vary, but precision here is not critical -- the target is a soft guideline, not a hard limit.
- Short documents with few sentences may produce a single large chunk rather than multiple focused chunks. This is fine for retrieval since the entire document will be returned.
