from __future__ import annotations

from scripts import benchmark


def test_summarize_latencies_reports_percentiles_and_throughput():
    summary = benchmark.summarize_latencies(
        [0.01, 0.02, 0.03, 0.04],
        elapsed_seconds=1,
    )

    assert summary == {
        "requests": 4,
        "p50_ms": 25.0,
        "p95_ms": 38.5,
        "p99_ms": 39.7,
        "throughput_rps": 4.0,
    }


def test_cache_hit_speedup_is_cold_over_warm_latency():
    assert benchmark.cache_hit_speedup(0.2, 0.05) == 4.0
    assert benchmark.cache_hit_speedup(0.2, 0) is None


def test_measure_endpoint_runs_requests_concurrently(monkeypatch):
    calls = []

    def fake_request_latency(url, payload, timeout):
        calls.append(url)
        return 0.01

    monkeypatch.setattr(benchmark, "request_latency", fake_request_latency)

    result = benchmark.measure_endpoint(
        "http://example.test/healthz",
        request_count=4,
        concurrency=2,
    )

    assert calls == ["http://example.test/healthz"] * 4
    assert result["requests"] == 4
    assert result["p50_ms"] == 10.0
    assert result["throughput_rps"] > 0
