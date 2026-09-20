from __future__ import annotations

import math
import random
import statistics
from collections import defaultdict
from typing import Any


def _numbers(rows: list[dict[str, Any]], column: str) -> list[float]:
    values: list[float] = []
    for row in rows:
        value = row.get(column)
        if value not in (None, ""):
            values.append(float(value))
    return values


def describe(rows: list[dict[str, Any]], column: str) -> dict[str, float]:
    values = _numbers(rows, column)
    if not values:
        raise ValueError(f"no numeric values in {column}")
    return {
        "count": float(len(values)),
        "mean": statistics.fmean(values),
        "std": statistics.stdev(values) if len(values) > 1 else 0.0,
        "min": min(values),
        "max": max(values),
    }


def group_mean_std(rows: list[dict[str, Any]], group: str, value: str) -> dict[str, dict[str, float]]:
    groups: dict[str, list[float]] = defaultdict(list)
    for row in rows:
        if row.get(value) not in (None, ""):
            groups[str(row.get(group))].append(float(row[value]))
    return {
        name: {
            "count": float(len(values)),
            "mean": statistics.fmean(values),
            "std": statistics.stdev(values) if len(values) > 1 else 0.0,
        }
        for name, values in sorted(groups.items())
    }


def paired_delta(a: list[float], b: list[float]) -> dict[str, Any]:
    if len(a) != len(b) or not a:
        raise ValueError("paired samples must be non-empty and equal length")
    deltas = [float(y) - float(x) for x, y in zip(a, b, strict=True)]
    return {"deltas": deltas, "mean_delta": statistics.fmean(deltas)}


def bootstrap_ci(values: list[float], seed: int = 20260913, samples: int = 2000) -> dict[str, float]:
    if not values or samples < 100:
        raise ValueError("bootstrap requires values and at least 100 samples")
    rng = random.Random(seed)
    means = sorted(statistics.fmean(rng.choices(values, k=len(values))) for _ in range(samples))
    return {
        "mean": statistics.fmean(values),
        "low": means[int(samples * 0.025)],
        "high": means[min(samples - 1, int(samples * 0.975))],
    }


def check_missing(rows: list[dict[str, Any]]) -> dict[str, int]:
    columns = sorted({column for row in rows for column in row})
    return {column: sum(row.get(column) in (None, "") for row in rows) for column in columns}


def check_duplicates(rows: list[dict[str, Any]], keys: list[str]) -> list[int]:
    seen: set[tuple[Any, ...]] = set()
    duplicates: list[int] = []
    for index, row in enumerate(rows):
        key = tuple(row.get(name) for name in keys)
        if key in seen:
            duplicates.append(index)
        seen.add(key)
    return duplicates


def compare_runs(rows: list[dict[str, Any]], model_col: str, metric_col: str) -> dict[str, dict[str, float]]:
    return group_mean_std(rows, model_col, metric_col)


def compute_effect_size(a: list[float], b: list[float]) -> float:
    if len(a) < 2 or len(b) < 2:
        raise ValueError("effect size needs two values per group")
    pooled = math.sqrt((statistics.variance(a) + statistics.variance(b)) / 2)
    return 0.0 if pooled == 0 else (statistics.fmean(b) - statistics.fmean(a)) / pooled

