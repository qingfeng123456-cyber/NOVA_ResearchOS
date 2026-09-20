from nova.cli.performance import summarize_performance


def test_performance_summary_separates_cold_and_warm_samples():
    samples = [
        {"latency_ms": 900, "primary_score": 1.0, "severe_errors": 0},
        {"latency_ms": 100, "primary_score": 0.9, "severe_errors": 0},
        {"latency_ms": 200, "primary_score": 0.8, "severe_errors": 1},
    ]
    summary = summarize_performance(samples)
    assert summary["cold_start_ms"] == 900
    assert summary["warm_mean_ms"] == 150
    assert summary["warm_p95_ms"] == 200
    assert summary["warm_throughput_missions_per_second"] == 6.667
    assert summary["severe_errors"] == 1
