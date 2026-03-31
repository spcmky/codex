"""Unit tests for observability metrics: cost calculation, token tracking, latency."""

from codex.observability.metrics import (
    MetricsSummary,
    QueryTimer,
    calculate_cost,
)


class TestCalculateCost:
    def test_basic_cost_calculation(self) -> None:
        usage = calculate_cost(
            input_tokens=1_000_000,
            output_tokens=1_000_000,
            model="test-model",
            input_rate_per_million=3.0,
            output_rate_per_million=15.0,
        )
        assert usage.input_tokens == 1_000_000
        assert usage.output_tokens == 1_000_000
        assert usage.total_tokens == 2_000_000
        assert usage.input_cost_usd == 3.0
        assert usage.output_cost_usd == 15.0
        assert usage.total_cost_usd == 18.0

    def test_fractional_tokens(self) -> None:
        usage = calculate_cost(
            input_tokens=500,
            output_tokens=100,
            model="test-model",
            input_rate_per_million=3.0,
            output_rate_per_million=15.0,
        )
        assert usage.input_cost_usd == 0.0015
        assert usage.output_cost_usd == 0.0015
        assert usage.total_cost_usd == 0.003

    def test_zero_tokens(self) -> None:
        usage = calculate_cost(
            input_tokens=0,
            output_tokens=0,
            model="test-model",
            input_rate_per_million=3.0,
            output_rate_per_million=15.0,
        )
        assert usage.total_tokens == 0
        assert usage.total_cost_usd == 0.0

    def test_to_dict_shape(self) -> None:
        usage = calculate_cost(
            input_tokens=100,
            output_tokens=50,
            model="test-model",
            input_rate_per_million=3.0,
            output_rate_per_million=15.0,
        )
        d = usage.to_dict()
        expected_keys = {
            "input_tokens", "output_tokens", "total_tokens",
            "model", "input_cost_usd", "output_cost_usd", "total_cost_usd",
        }
        assert set(d.keys()) == expected_keys
        assert d["model"] == "test-model"

    def test_custom_rates(self) -> None:
        usage = calculate_cost(
            input_tokens=1_000_000,
            output_tokens=1_000_000,
            model="cheap-model",
            input_rate_per_million=0.25,
            output_rate_per_million=1.25,
        )
        assert usage.input_cost_usd == 0.25
        assert usage.output_cost_usd == 1.25


class TestMetricsSummary:
    def test_record_single_query(self) -> None:
        summary = MetricsSummary()
        usage = calculate_cost(
            input_tokens=1000,
            output_tokens=200,
            model="test",
            input_rate_per_million=3.0,
            output_rate_per_million=15.0,
        )
        summary.record_query(usage, latency_ms=150.0)

        assert summary.total_queries == 1
        assert summary.total_input_tokens == 1000
        assert summary.total_output_tokens == 200
        assert summary.avg_latency_ms == 150.0

    def test_record_multiple_queries(self) -> None:
        summary = MetricsSummary()
        for i in range(3):
            usage = calculate_cost(
                input_tokens=100,
                output_tokens=50,
                model="test",
                input_rate_per_million=3.0,
                output_rate_per_million=15.0,
            )
            summary.record_query(usage, latency_ms=100.0 * (i + 1))

        assert summary.total_queries == 3
        assert summary.total_input_tokens == 300
        assert summary.latency.min_ms == 100.0
        assert summary.latency.max_ms == 300.0
        assert summary.avg_latency_ms == 200.0

    def test_to_dict_shape(self) -> None:
        summary = MetricsSummary()
        d = summary.to_dict()
        assert "total_queries" in d
        assert "latency" in d
        assert d["latency"]["avg_ms"] == 0.0
        assert d["latency"]["min_ms"] == 0.0

    def test_empty_summary_defaults(self) -> None:
        summary = MetricsSummary()
        assert summary.total_queries == 0
        assert summary.avg_latency_ms == 0.0


class TestQueryTimer:
    def test_timer_measures_elapsed(self) -> None:
        with QueryTimer() as timer:
            total = sum(range(10000))
        assert timer.elapsed_ms > 0
        assert isinstance(timer.elapsed_ms, float)
