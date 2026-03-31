# ADR-003: Local all-MiniLM-L6-v2 Embeddings

## Status

Accepted

## Context

Embedding generation is needed at two points: ingestion (batch encoding of document chunks) and query time (single query encoding). The options were:

1. **API-based embeddings** (e.g., OpenAI `text-embedding-3-small`, Cohere `embed-english-v3.0`) -- Higher quality, zero local compute, but adds per-request cost, latency, and an external dependency.
2. **Local model** (e.g., `all-MiniLM-L6-v2` via sentence-transformers) -- Runs in-process, no API calls, no per-token cost, but increases Docker image size and requires CPU/GPU compute in the container.

Key constraints:

- The application already has one external API dependency (Anthropic for generation). Adding a second increases failure modes.
- Ingestion is a batch operation where latency is less critical than cost. A 100-page PDF produces ~200 chunks; at API embedding prices this is cheap but adds up during development and testing.
- Query-time embedding is latency-sensitive but involves only a single short string.

## Decision

We use `all-MiniLM-L6-v2` loaded locally via sentence-transformers. The model is pre-downloaded during the Docker image build so the container is fully self-contained.

The model produces 384-dimensional vectors, which is sufficient for our retrieval needs. It runs on CPU in ~10ms for a single query embedding and ~1-2 seconds for a batch of 200 chunks.

## Consequences

**Benefits:**

- **Zero embedding cost** -- No per-token charges for ingestion or queries. Development, testing, and CI can run without any API keys for the embedding step.
- **No external dependency for embeddings** -- Chroma queries work even if the internet is unreachable. Only LLM generation requires an external API call.
- **Deterministic** -- Same input always produces the same vector. No model version drift from an API provider silently changing their model.
- **Fast query embedding** -- In-process inference for a single query avoids the network round-trip that API-based embeddings require.

**Tradeoffs:**

- **Image size** -- The sentence-transformers library and model weights add ~500MB to the Docker image. This is mitigated by multi-stage builds (the production image only carries the installed packages and cached model).
- **Embedding quality** -- `all-MiniLM-L6-v2` is a general-purpose model from 2021. Newer API-based models may produce better retrieval quality for domain-specific content. If retrieval quality becomes a bottleneck, switching to a better local model (e.g., `bge-small-en-v1.5`) or an API is a straightforward change in the config.
- **No GPU acceleration** -- The current setup runs on CPU. For large-scale ingestion (thousands of documents), GPU acceleration or batched API calls would be faster.
