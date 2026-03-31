# Codex

RAG-powered document Q&A -- upload PDFs, ask questions, get cited answers streamed in real time.

[![CI](https://github.com/spcmky/codex/actions/workflows/ci.yml/badge.svg)](https://github.com/spcmky/codex/actions/workflows/ci.yml)
![Python 3.12](https://img.shields.io/badge/python-3.12-blue)
![License: MIT](https://img.shields.io/badge/license-MIT-green)

---

## Architecture

```mermaid
graph LR
    User([User]) --> Frontend[Nginx<br/>serves Next.js static build<br/>:3000]
    Frontend -->|REST + SSE| Backend[FastAPI Backend<br/>:8080]
    Backend --> Chroma[(Chroma VectorDB<br/>:8000)]
    Backend --> Anthropic[Anthropic API]
    Backend --> Embeddings[sentence-transformers<br/>all-MiniLM-L6-v2]
```

See [docs/architecture.md](docs/architecture.md) for detailed diagrams and data flow.

---

## Features

- **PDF ingestion** with semantic paragraph-based chunking and sentence overlap
- **RAG query pipeline** with retrieval, prompt construction, and citation enforcement
- **3-layer SSE streaming** from Anthropic SDK through FastAPI to React frontend
- **Prompt injection guard** with regex-based pattern detection
- **File validation** with MIME type checking, size limits, and filename sanitization
- **Structured logging** via structlog in JSON format
- **Request tracing** with correlation IDs (X-Request-ID header) and per-request duration logging
- **Token cost tracking** with per-query and aggregate usage metrics (input/output tokens, USD cost)
- **Per-IP rate limiting** with sliding window (configurable RPM, returns 429 with Retry-After)
- **Health checks** with liveness and readiness probes (Chroma dependency)
- **Eval harness** with LLM-as-judge for automated RAG quality regression detection
- **Multi-stage Docker build** with dev, test, lint, and production targets
- **CI pipeline** with lint, typecheck, unit tests, and image build stages

---

## Quick Start

**Prerequisites:** Docker and Docker Compose (v2).

```bash
# 1. Clone and configure
git clone <repo-url>
cd <repo-directory>
cp .env.example .env
# Edit .env and set CODEX_ANTHROPIC_API_KEY to your Anthropic API key

# 2. Start everything
docker compose up --build

# 3. Open the UI
open http://localhost:3000
```

The backend API docs (Swagger UI) are at `http://localhost:8080/docs`.

### What happens on first start

1. Docker builds the backend image (~2 min, downloads the embedding model)
2. ChromaDB starts and passes its health check
3. Backend starts, connects to Chroma, loads the embedding model
4. Frontend (nginx) starts once backend is healthy
5. Upload a PDF, ask a question, get a streamed cited answer

### Seed sample data

A sample PDF is included in `samples/`. To upload it:

```bash
./scripts/seed.sh
```

Or upload your own PDFs through the UI or via curl:

```bash
curl -X POST http://localhost:8080/api/v1/documents -F "file=@your-file.pdf"
```

---

## API Reference

All endpoints are prefixed with `/api/v1`.

| Method   | Endpoint               | Description                          | Request Body              | Response                     |
|----------|------------------------|--------------------------------------|---------------------------|------------------------------|
| `GET`    | `/health`              | Liveness probe                       | --                        | `{"status": "ok"}`           |
| `GET`    | `/health/ready`        | Readiness probe (checks Chroma)      | --                        | `{"status": "...", "checks": {...}}`       |
| `POST`   | `/documents`           | Upload a PDF for ingestion           | `multipart/form-data`     | `{id, name, page_count, chunk_count}` |
| `GET`    | `/documents`           | List all ingested documents          | --                        | `{items, total}`             |
| `DELETE` | `/documents/{id}`      | Remove a document and its chunks     | --                        | `204 No Content`             |
| `POST`   | `/query`               | Query documents (SSE stream)         | `{query, document_ids?, top_k?}` | SSE: `sources`, `token`, `metadata` events |
| `GET`    | `/config`              | Public app configuration             | --                        | `{max_file_size_mb, llm_model, ...}` |

### SSE Event Protocol

The `/query` endpoint returns a `text/event-stream` with these event types:

| Event Type   | Payload                                         | When                         |
|--------------|--------------------------------------------------|------------------------------|
| `sources`    | Array of `{index, document_name, page_numbers, text_preview}` | First event, before tokens   |
| `token`      | String (partial response text)                   | During generation            |
| `metadata`   | `{input_tokens, output_tokens, model, stop_reason}` | After generation completes   |
| `warning`    | String message                                   | If prompt guard flags concern|
| `error`      | `{code, message}`                                | On validation or pipeline failure |
| `[DONE]`     | --                                               | Terminal sentinel             |

---

## Development

### Prerequisites

- Docker and Docker Compose
- (Optional) Python 3.12 + Node.js 22 for local development without containers

### Run in Development Mode

```bash
# Full stack with hot reload
./scripts/dev.sh

# Or manually
docker compose up --build backend chroma
```

### Run Tests

```bash
# Backend tests with coverage
docker compose run --rm --build backend-test

# Or with the test profile
docker compose --profile test up --build --abort-on-container-exit

# Frontend tests (inside container)
docker compose build frontend --target test
docker compose run --rm frontend npm test
```

### Lint and Type Check

```bash
docker compose --profile lint up --build --abort-on-container-exit
```

### Seed Sample Data

```bash
# Upload sample PDFs to the running API
./scripts/seed.sh
```

### Run Eval Harness

```bash
# Run RAG quality evaluation (generates synthetic dataset by default)
./scripts/eval.sh

# Or with a custom dataset
./scripts/eval.sh --dataset path/to/dataset.json
```

---

## Configuration

All configuration is via environment variables with the `CODEX_` prefix. Set them in `.env` (see `.env.example` for the full list).

| Variable | Default | Description |
|----------|---------|-------------|
| `CODEX_ANTHROPIC_API_KEY` | *(required)* | Your Anthropic API key |
| `CODEX_LLM_MODEL` | `claude-sonnet-4-6` | LLM model for query responses |
| `CODEX_MAX_FILE_SIZE_MB` | `50` | Maximum PDF upload size |
| `CODEX_CHUNK_TARGET_TOKENS` | `512` | Target token count per chunk |
| `CODEX_RATE_LIMIT_RPM` | `60` | Per-IP requests per minute |
| `CODEX_COST_INPUT_RATE` | `3.00` | USD per 1M input tokens (for cost display) |
| `CODEX_COST_OUTPUT_RATE` | `15.00` | USD per 1M output tokens (for cost display) |
| `CODEX_LOG_LEVEL` | `info` | Logging level |
| `CODEX_CORS_ORIGINS` | `["http://localhost:3000"]` | Allowed CORS origins |

The frontend reads public settings at runtime via `GET /api/v1/config` -- no rebuild needed to change values.

---

## Troubleshooting

**Docker daemon not running**
```
Cannot connect to the Docker daemon
```
Start Docker Desktop or `sudo systemctl start docker`.

**Port already in use**
```
Bind for 0.0.0.0:8080 failed: port is already allocated
```
Stop the conflicting process or change the port mapping in `docker-compose.yml`.

**Anthropic API key errors**
```
anthropic.AuthenticationError: 401
```
Check that `CODEX_ANTHROPIC_API_KEY` in `.env` is a valid key. The retriever and sources will still work without a key, but LLM generation will fail.

**Backend won't start (Chroma not ready)**
The backend waits for Chroma's health check. If Chroma is slow to start, increase `start_period` in `docker-compose.yml`. Check with `docker compose logs chroma`.

**Upload rejected (413 or file too large)**
Nginx limits uploads to 50MB (`client_max_body_size`). The backend also enforces `CODEX_MAX_FILE_SIZE_MB`. To increase, change both.

**SSE stream cuts off mid-response**
Nginx has a 300s read timeout for the `/api/` proxy. For very long responses, increase `proxy_read_timeout` in `frontend/nginx.conf`.

**Frontend shows "Loading configuration..."**
The frontend fetches `GET /api/v1/config` on load. If the backend is unreachable, this will hang. Check that the backend is running and the nginx proxy is configured.

---

## Project Structure

```
codex/
  backend/
    src/codex/
      api/            # FastAPI routers (health, documents, query)
      core/           # RAG pipeline, chunker, embeddings, LLM, retriever
      ingestion/      # PDF parsing and processing
      security/       # Prompt guard, file validation
      eval/           # Eval harness for RAG quality
      observability/  # Structured logging, request tracing, token cost metrics
    tests/            # Unit and integration tests
  frontend/           # Next.js React application
  scripts/            # Dev and seed helper scripts
  docs/               # Architecture docs and ADRs
  docker-compose.yml  # Multi-service orchestration
```

---

## Architecture Decision Records

| ADR | Title | Status |
|-----|-------|--------|
| [001](docs/adr/001-no-langchain.md) | Direct Anthropic SDK over LangChain | Accepted |
| [002](docs/adr/002-chunking-strategy.md) | Semantic paragraph-based chunking | Accepted |
| [003](docs/adr/003-embedding-model.md) | Local all-MiniLM-L6-v2 embeddings | Accepted |
| [004](docs/adr/004-streaming-sse.md) | 3-layer SSE streaming architecture | Accepted |
| [005](docs/adr/005-eval-harness.md) | LLM-as-judge eval harness | Accepted |

---

## License

MIT
