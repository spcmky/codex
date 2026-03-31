from pydantic_settings import BaseSettings


class Settings(BaseSettings):
    model_config = {"env_prefix": "CODEX_", "env_file": ".env", "extra": "ignore"}

    # Anthropic
    anthropic_api_key: str
    llm_model: str = "claude-sonnet-4-6"
    max_tokens: int = 4096

    # Chroma
    chroma_host: str = "localhost"
    chroma_port: int = 8000

    # Embeddings
    embedding_model: str = "all-MiniLM-L6-v2"

    # Ingestion
    max_file_size_mb: int = 50
    chunk_target_tokens: int = 512
    chunk_overlap_sentences: int = 2

    # Rate limiting
    rate_limit_rpm: int = 60

    # Cost tracking (USD per 1M tokens)
    cost_input_rate: float = 3.00
    cost_output_rate: float = 15.00

    # Server
    host: str = "0.0.0.0"
    port: int = 8080
    log_level: str = "info"
    log_format: str = "json"

    # CORS
    cors_origins: list[str] = ["http://localhost:3000"]

    # Trusted proxies for X-Forwarded-For
    trusted_proxies: list[str] = []


settings = Settings()
