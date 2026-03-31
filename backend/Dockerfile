# Stage 1: Base with all dependencies (used for dev, test, and build)
FROM python:3.12-slim AS base
WORKDIR /app

RUN pip install --no-cache-dir --upgrade pip

# Copy dependencies first for better layer caching
COPY pyproject.toml .
COPY src/codex/__init__.py src/codex/__init__.py
RUN pip install --no-cache-dir -e ".[dev]"

# Copy full source after deps are installed
COPY src/ src/
COPY tests/ tests/

# Pre-download embedding model so the image is self-contained
RUN python -c "from sentence_transformers import SentenceTransformer; SentenceTransformer('all-MiniLM-L6-v2')"

# Stage 2: Dev target — source mounted at runtime for hot reload
FROM base AS dev
ENV PYTHONUNBUFFERED=1
EXPOSE 8080
CMD ["uvicorn", "codex.main:app", "--host", "0.0.0.0", "--port", "8080", "--reload"]

# Stage 3: Test target — runs pytest
FROM base AS test
CMD ["pytest", "tests/", "-v", "--cov=codex"]

# Stage 4: Lint target — runs ruff + mypy
FROM base AS lint
CMD ["sh", "-c", "ruff check src/ tests/ && ruff format --check src/ tests/ && mypy src/"]

# Stage 5: Production runtime — minimal image with non-root user
FROM python:3.12-slim AS production
WORKDIR /app

# Create non-root user
RUN groupadd -r appuser && useradd -r -g appuser -u 1001 appuser

# Install only production dependencies
COPY pyproject.toml .
RUN pip install --no-cache-dir -e .

# Copy application code
COPY --from=base /app/src /app/src

# Copy huggingface cache and adjust ownership
COPY --from=base /root/.cache/huggingface /home/appuser/.cache/huggingface
RUN chown -R appuser:appuser /app /home/appuser/.cache

# Switch to non-root user
USER appuser

ENV PYTHONUNBUFFERED=1
ENV HF_HOME=/home/appuser/.cache/huggingface
EXPOSE 8080
CMD ["uvicorn", "codex.main:app", "--host", "0.0.0.0", "--port", "8080"]
