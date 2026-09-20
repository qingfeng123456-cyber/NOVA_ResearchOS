from __future__ import annotations

from collections.abc import Callable
from typing import Any

from nova.tools import csv_stats


SAFE_CALLABLES: dict[str, Callable[..., Any]] = {
    "describe": csv_stats.describe,
    "group_mean_std": csv_stats.group_mean_std,
    "paired_delta": csv_stats.paired_delta,
    "bootstrap_ci": csv_stats.bootstrap_ci,
    "check_missing": csv_stats.check_missing,
    "check_duplicates": csv_stats.check_duplicates,
    "compare_runs": csv_stats.compare_runs,
    "compute_effect_size": csv_stats.compute_effect_size,
}


def run_registered(function_name: str, arguments: dict[str, Any]) -> Any:
    if function_name not in SAFE_CALLABLES:
        raise PermissionError(f"analysis function is not whitelisted: {function_name}")
    return SAFE_CALLABLES[function_name](**arguments)

