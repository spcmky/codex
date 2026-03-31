# Architecture

## System Context

```mermaid
graph TB
    User([User / Browser]) -->|HTTPS| Frontend[Next.js Frontend<br/>Static SPA served via Nginx<br/>:3000]
    Frontend -->|REST + SSE| Backend[FastAPI Backend<br/>:8080]
    Backend -->|HTTP| Chroma[(ChromaDB<br/>Vector Store<br/>:8000)]
    Backend -->|HTTPS| Anthropic[Anthropic API<br/>LLM Provider]
    Backend -->|In-process| STrans[sentence-transformers<br/>all-MiniLM-L6-v2]
```

The system follows a standard three-tier architecture. The frontend is a statically-built Next.js app served by Nginx. The backend is a single FastAPI process that coordinates ingestion, retrieval, and generation. ChromaDB runs as a sidecar container for vector storage. Embeddings are computed locally inside the backend container to avoid external API calls for every chunk and query.

---

## Ingestion Pipeline

```mermaid
flowchart LR
    Upload[PDF Upload<br/>POST /documents] --> Validate[Validate<br/>MIME, size, filename]
    Validate --> Parse[Parse PDF<br/>pypdf]
    Parse --> Chunk[Semantic Chunking<br/>paragraph + sentence split<br/>512 token target<br/>2-sentence overlap]
    Chunk --> Embed[Embed Chunks<br/>all-MiniLM-L6-v2<br/>384-dim vectors]
    Embed --> Store[Store in Chroma<br/>documents collection<br/>with metadata]
    Store --> Response[Return<br/>doc ID, page count,<br/>chunk count]
```

### Pipeline Details

1. **Validation** -- File is checked for PDF MIME type, size limit (configurable, default 50MB), and filename is sanitized to remove dangerous characters.
2. **Parsing** -- PDF bytes are parsed page-by-page, extracting text with page number tracking.
3. **Chunking** -- Text is split into paragraphs (double newline), then sentences (punctuation boundaries). Sentences are accumulated into chunks targeting ~512 tokens (~4 chars/token heuristic). The last 2 sentences of each chunk overlap into the next to preserve context across chunk boundaries.
4. **Embedding** -- Chunks are batch-encoded using the locally loaded `all-MiniLM-L6-v2` model (384 dimensions).
5. **Storage** -- Vectors, raw text, and metadata (document ID, document name, page numbers, chunk index) are written to the `documents` collection in Chroma.

---

## Query Pipeline

```mermaid
flowchart LR
    Question[User Query<br/>POST /query] --> Guard[Prompt Guard<br/>injection detection]
    Guard -->|safe| Retrieve[Retrieve<br/>top-k nearest chunks<br/>via embedding similarity]
    Guard -->|rejected| Error[Error Response<br/>PROMPT_REJECTED]
    Retrieve --> Build[Build Context<br/>numbered source blocks]
    Build --> Stream[Stream LLM Response<br/>Anthropic SDK<br/>with citation instructions]
    Stream --> SSE[SSE Events<br/>sources / tokens / metadata]
```

### Pipeline Details

1. **Prompt Guard** -- Incoming query is checked against regex patterns for common prompt injection techniques (e.g., "ignore previous instructions", "you are now", etc.). Queries exceeding 2000 characters are also rejected.
2. **Retrieval** -- The sanitized query is embedded and used for nearest-neighbor search in Chroma. Optional `document_ids` filter scopes retrieval to specific documents. Returns top-k chunks (default 4, configurable 1-10).
3. **Context Construction** -- Retrieved chunks are formatted into numbered `[Source N]` blocks with document name and page numbers in the header.
4. **Generation** -- The Anthropic SDK streams a response using a system prompt that enforces citation discipline. The model is instructed to cite sources using `[Source N]` notation and to never fabricate information.
5. **SSE Streaming** -- Events flow through three layers:
   - Anthropic SDK `messages.stream()` yields `content_block_delta` events
   - FastAPI async generator transforms these into structured JSON events
   - React frontend consumes the `text/event-stream` and renders incrementally

---

## SSE Streaming Protocol

```mermaid
sequenceDiagram
    participant Browser
    participant FastAPI
    participant Anthropic as Anthropic API

    Browser->>FastAPI: POST /api/v1/query
    FastAPI->>FastAPI: Prompt guard check
    FastAPI->>FastAPI: Retrieve chunks from Chroma
    FastAPI-->>Browser: SSE: {"type": "sources", "data": [...]}

    FastAPI->>Anthropic: messages.stream()
    loop Token streaming
        Anthropic-->>FastAPI: content_block_delta
        FastAPI-->>Browser: SSE: {"type": "token", "data": "..."}
    end

    Anthropic-->>FastAPI: message_stop + usage
    FastAPI-->>Browser: SSE: {"type": "metadata", "data": {...}}
    FastAPI-->>Browser: SSE: data: [DONE]
```

The protocol is designed so the frontend can:
- Render source cards immediately (before any tokens arrive)
- Append tokens to the answer as they stream in
- Display usage metadata after the response is complete
- Handle errors and warnings at any point in the stream

---

## Component Descriptions

| Component | Module | Responsibility |
|-----------|--------|----------------|
| API Layer | `codex.api` | FastAPI routers for health, documents, and query endpoints |
| RAG Pipeline | `codex.core.rag_pipeline` | Orchestrates guard, retrieval, and streaming generation |
| Chunker | `codex.core.chunker` | Semantic paragraph/sentence-based text splitting with overlap |
| Embeddings | `codex.core.embeddings` | Loads and manages the sentence-transformers model |
| Retriever | `codex.core.retriever` | Queries Chroma for nearest-neighbor chunks |
| LLM | `codex.core.llm` | Builds context, manages Anthropic SDK streaming |
| Citations | `codex.core.citations` | Extracts and validates `[Source N]` references |
| VectorStore | `codex.core.vectorstore` | Thin wrapper around Chroma HTTP client |
| PDF Parser | `codex.ingestion.pdf_parser` | Extracts text and page count from PDF bytes |
| Processor | `codex.ingestion.processor` | Full ingestion orchestration (parse, chunk, embed, store) |
| Prompt Guard | `codex.security.prompt_guard` | Regex-based prompt injection detection |
| Validation | `codex.security.validation` | Upload file validation and filename sanitization |
| Eval | `codex.eval` | RAG quality evaluation harness |
| Logging | `codex.observability.logging` | structlog configuration for JSON-formatted logs |
| Request Tracing | `codex.observability.middleware` | Correlation ID injection (X-Request-ID), request timing, structured request logs |
| Metrics | `codex.observability.metrics` | Per-query token usage tracking, cost calculation (USD), latency recording, aggregate summary |
| Config | `codex.config` | Pydantic settings with env var support |

---

## Observability

- **Structured logging** -- All logs are emitted in JSON format via structlog, suitable for aggregation in ELK, Datadog, or similar.
- **Request tracing** -- `RequestTracingMiddleware` injects a correlation ID (`X-Request-ID`) into every request/response cycle. If the client provides one, it is reused; otherwise a UUID is generated. Request method, path, status, and duration (ms) are logged per request.
- **Token cost tracking** -- The `codex.observability.metrics` module calculates per-query costs based on input/output token counts and configurable rates (`CODEX_COST_INPUT_RATE`, `CODEX_COST_OUTPUT_RATE` in USD per 1M tokens). An in-memory `MetricsSummary` singleton tracks aggregate totals (total queries, tokens, cost, latency min/max/avg).

---

## Security Considerations

- **Prompt injection defense** -- Regex-based guard rejects queries matching known injection patterns. This is a first layer of defense; it does not claim to catch all attacks.
- **File validation** -- Uploads are restricted to PDF MIME type with configurable size limits. Filenames are sanitized to prevent path traversal.
- **No persistent credentials in images** -- The Anthropic API key is injected via environment variable at runtime, never baked into Docker images.
- **CORS** -- Restricted to the frontend origin (`localhost:3000`) in development. Should be tightened for production deployment.
- **Rate limiting** -- Per-IP sliding window rate limiter applied globally to all endpoints. Configurable via `CODEX_RATE_LIMIT_RPM` (default 60 requests per minute). Returns `429` with `Retry-After` header when exceeded.
- **No user-supplied code execution** -- The system only processes PDF text content; no arbitrary code paths are exposed through document uploads.
