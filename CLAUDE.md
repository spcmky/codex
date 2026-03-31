# CLAUDE.md

This file provides guidance when working with code in this repository.

## Project

Codex is a RAG-powered document Q&A application. Users upload PDFs, ask questions, and receive cited answers streamed in real time. Built with FastAPI, React (Next.js), ChromaDB, and the Anthropic SDK.

## Build Commands

- **Build all images:** `docker compose build`
- **Run full stack:** `docker compose up`
- **Run dev mode (backend + chroma):** `./scripts/dev.sh`
- **Run tests:** `docker compose run --rm --build backend-test`
- **Run lint + typecheck:** `docker compose --profile lint up --build --abort-on-container-exit`
- **Seed sample data:** `./scripts/seed.sh`
- **Frontend tests:** `docker compose run --rm frontend npm test`

## Project Conventions

- **Framework:** FastAPI with dependency injection (`Depends()`) for vectorstore and other services
- **Logging:** structlog with JSON output, configured in `codex.observability.logging`
- **Streaming:** 3-layer SSE protocol (SDK events -> FastAPI async generator -> React fetch + ReadableStream)
- **Configuration:** Pydantic `BaseSettings` with `CODEX_` env prefix, loaded from `.env`. Frontend reads public config via `GET /api/v1/config` at runtime
- **Chunking:** Semantic paragraph/sentence splitting, configurable token target and overlap
- **Security:** Prompt injection guard, upload validation, filename sanitization
- **Testing:** pytest with unit tests in `backend/tests/unit/`, integration tests in `backend/tests/integration/`
- **Linting:** ruff for format + lint, mypy for type checking
- **Docker:** Multi-stage Dockerfile with dev, test, lint, and production targets
- **CI:** GitHub Actions with lint, typecheck, test, and image build jobs

## Key Directories

```
backend/src/codex/
  api/           FastAPI routers (health, documents, query, config)
  core/          RAG pipeline, chunker, embeddings, LLM client, retriever
  ingestion/     PDF parsing and ingestion processor
  security/      Prompt guard, file validation
  eval/          RAG quality eval harness
  observability/ Structured logging, request tracing, token cost metrics
frontend/src/    Next.js React application
scripts/         Dev and seed helper scripts
docs/            Architecture docs and ADRs
```
