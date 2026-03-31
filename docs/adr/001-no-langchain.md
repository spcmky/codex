# ADR-001: Direct Anthropic SDK Instead of LangChain

## Status

Accepted

## Context

Most RAG tutorials and quickstarts use LangChain as an orchestration layer. It provides high-level abstractions for document loaders, text splitters, vector stores, and chain composition. The question was whether to adopt LangChain or build directly against the Anthropic SDK and ChromaDB client.

Our requirements:

- A single ingestion pipeline (PDF to chunks to vectors)
- A single query pipeline (retrieve, build prompt, stream response)
- Full control over the SSE streaming protocol for real-time token delivery
- Ability to debug and reason about every step of the RAG pipeline
- Minimal dependency surface for a containerized deployment

## Decision

We use the Anthropic Python SDK directly for LLM interaction, the ChromaDB HTTP client for vector storage, and sentence-transformers for embedding -- with no LangChain dependency.

The RAG pipeline is implemented in approximately 200 lines across `rag_pipeline.py`, `retriever.py`, `llm.py`, and `chunker.py`. Each module has a single responsibility and is independently testable.

## Consequences

**Benefits:**

- **Debuggability** -- Every step (chunking, embedding, retrieval, prompt construction, streaming) is visible in our own code. No framework internals to trace through when something goes wrong.
- **Streaming control** -- We have full ownership of the 3-layer SSE protocol (SDK events to FastAPI generator to browser). LangChain's streaming abstractions would have added an intermediate layer with its own buffering behavior.
- **Dependency footprint** -- The backend has ~15 direct dependencies. LangChain alone pulls in 50+ transitive packages, increasing image size, build time, and CVE surface area.
- **API stability** -- LangChain's API has historically been unstable across minor versions. Pinning to a specific version creates upgrade pressure; not pinning creates breakage risk.

**Tradeoffs:**

- We own more code. Chunking, retrieval, and prompt construction are implemented from scratch rather than delegated to framework abstractions.
- Adding a second LLM provider (e.g., OpenAI) requires writing a new client module rather than swapping a LangChain config value.
- New team members familiar with LangChain need to read our pipeline code rather than recognizing framework patterns.

For a focused application with one LLM provider and one vector store, the direct approach keeps complexity proportional to the actual problem.
