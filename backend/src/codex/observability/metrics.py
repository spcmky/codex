"""Token usage tracking, cost calculation, and query latency metrics."""

from __future__ import annotations

import time
from dataclasses import dataclass, field
from threading import Lock
from typing import Any

from codex.config import settings


# Default pricing per 1M tokens (configurable via settings)
DEFAULT_INPUT_RATE = 3.00   # USD per 1M input tokens
DEFAULT_OUTPUT_RATE = 15.00  # USD per 1M output tokens


@dataclass
class TokenUsage:
    """Token counts and cost for a single query."""

    input_tokens: int
    output_tokens: int
    model: str
    input_cost_usd: float
    output_cost_usd: float

    @property
    def total_tokens(self) -> int:
        return self.input_tokens + self.output_tokens

    @property
    def total_cost_usd(self) -> float:
        return round(self.input_cost_usd + self.output_cost_usd, 8)

    def to_dict(self) -> dict[str, Any]:
        return {
            "input_tokens": self.input_tokens,
            "output_tokens": self.output_tokens,
            "total_tokens": self.total_tokens,
            "model": self.model,
            "input_cost_usd": self.input_cost_usd,
            "output_cost_usd": self.output_cost_usd,
            "total_cost_usd": self.total_cost_usd,
        }


def calculate_cost(
    input_tokens: int,
    output_tokens: int,
    model: str,
    input_rate_per_million: float | None = None,
    output_rate_per_million: float | None = None,
) -> TokenUsage:
    """Calculate cost for a query based on token counts and model pricing."""
    in_rate = input_rate_per_million if input_rate_per_million is not None else settings.cost_input_rate
    out_rate = output_rate_per_million if output_rate_per_million is not None else settings.cost_output_rate

    input_cost = round((input_tokens / 1_000_000) * in_rate, 8)
    output_cost = round((output_tokens / 1_000_000) * out_rate, 8)

    return TokenUsage(
        input_tokens=input_tokens,
        output_tokens=output_tokens,
        model=model,
        input_cost_usd=input_cost,
        output_cost_usd=output_cost,
    )


@dataclass
class _LatencyRecord:
    count: int = 0
    total_ms: float = 0.0
    min_ms: float = float("inf")
    max_ms: float = 0.0


@dataclass
class MetricsSummary:
    """Aggregated metrics across queries (in-memory, resets on restart)."""

    total_queries: int = 0
    total_input_tokens: int = 0
    total_output_tokens: int = 0
    total_cost_usd: float = 0.0
    latency: _LatencyRecord = field(default_factory=_LatencyRecord)
    _lock: Lock = field(default_factory=Lock, repr=False)

    def record_query(self, usage: TokenUsage, latency_ms: float) -> None:
        with self._lock:
            self.total_queries += 1
            self.total_input_tokens += usage.input_tokens
            self.total_output_tokens += usage.output_tokens
            self.total_cost_usd = round(self.total_cost_usd + usage.total_cost_usd, 8)
            self.latency.count += 1
            self.latency.total_ms += latency_ms
            self.latency.min_ms = min(self.latency.min_ms, latency_ms)
            self.latency.max_ms = max(self.latency.max_ms, latency_ms)

    @property
    def avg_latency_ms(self) -> float:
        if self.latency.count == 0:
            return 0.0
        return round(self.latency.total_ms / self.latency.count, 2)

    def to_dict(self) -> dict[str, Any]:
        return {
            "total_queries": self.total_queries,
            "total_input_tokens": self.total_input_tokens,
            "total_output_tokens": self.total_output_tokens,
            "total_cost_usd": self.total_cost_usd,
            "latency": {
                "count": self.latency.count,
                "avg_ms": self.avg_latency_ms,
                "min_ms": self.latency.min_ms if self.latency.count > 0 else 0.0,
                "max_ms": self.latency.max_ms,
            },
        }


# Module-level singleton
metrics_summary = MetricsSummary()


class QueryTimer:
    """Context manager to measure query latency in milliseconds."""

    def __init__(self) -> None:
        self._start: float = 0.0
        self.elapsed_ms: float = 0.0

    def __enter__(self) -> "QueryTimer":
        self._start = time.monotonic()
        return self

    def __exit__(self, *args: Any) -> None:
        self.elapsed_ms = round((time.monotonic() - self._start) * 1000, 2)
