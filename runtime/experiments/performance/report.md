# NOVA Performance Report

Generated: `2026-09-13T10:01:28.227614+00:00` · Python `3.11.15` · policy `v9`.

Cold start includes the real openJiuwen SDK import/contract path. Warm metrics exclude only the first mission and include orchestration, Agent execution, whitelisted tools, SQLite trace persistence, evidence graph, report artifacts and evaluation.

| Metric | Value |
|---|---:|
| Cold first mission | 3605.365 ms |
| Warm mean | 155.024 ms |
| Warm median | 147.307 ms |
| Warm p95 | 191.184 ms |
| Sequential warm throughput | 6.451 mission/s |
| Mean task score | 0.9900 |
| Severe errors | 0 |

These are deterministic teaching-fixture measurements on this machine, not live-LLM latency claims. Parallel throughput and external-provider latency are intentionally not inferred.
