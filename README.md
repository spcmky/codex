# Codex

RAG-powered document Q&A -- upload PDFs, ask questions, get cited answers streamed in real time.

[![CI](https://github.com/your-org/codex/actions/workflows/ci.yml/badge.svg)](https://github.com/your-org/codex/actions/workflows/ci.yml)
![Python 3.12](https://img.shields.io/badge/python-3.12-blue)
![License: MIT](https://img.shields.io/badge/license-MIT-green)

---

## Architecture

```mermaid
graph LR
    User([User]) --> Frontend[Next.js Frontend<br/>:3000]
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
- **Health checks** with liveness and readiness probes (Chroma dependency)
- **Eval harness** with LLM-as-judge for automated RAG quality regression detection
- **Multi-stage Docker build** with dev, test, lint, and production targets
- **CI pipeline** with lint, typecheck, unit tests, and image build stages

---

## Quick Start

```bash
# 1. Clone and configure
git clone <repo-url> && cd codex
cp .env.example .env   # Add your CODEX_ANTHROPIC_API_KEY

# 2. Start everything
docker compose up --build

# 3. Open the UI
open http://localhost:3000
```

The backend API is available at `http://localhost:8080/docs` (Swagger UI).

---

## API Reference

All endpoints are prefixed with `/api/v1`.

| Method   | Endpoint               | Description                          | Request Body              | Response                     |
|----------|------------------------|--------------------------------------|---------------------------|------------------------------|
| `GET`    | `/health`              | Liveness probe                       | --                        | `{"status": "ok"}`           |
| `GET`    | `/health/ready`        | Readiness probe (checks Chroma)      | --                        | `{"status", "checks"}`       |
| `POST`   | `/documents`           | Upload a PDF for ingestion           | `multipart/form-data`     | `{id, name, page_count, chunk_count}` |
| `GET`    | `/documents`           | List all ingested documents          | --                        | `{items, total}`             |
| `DELETE` | `/documents/{id}`      | Remove a document and its chunks     | --                        | `204 No Content`             |
| `POST`   | `/query`               | Query documents (SSE stream)         | `{query, document_ids?, top_k?}` | SSE: `sources`, `token`, `metadata` events |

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

# Frontend tests
cd frontend && npm test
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
      observability/  # Structured logging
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
