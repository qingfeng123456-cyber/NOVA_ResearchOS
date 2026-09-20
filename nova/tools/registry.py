from __future__ import annotations

import inspect
import time
from collections.abc import Callable
from typing import Any
from uuid import uuid4


class ToolRegistry:
    def __init__(self) -> None:
        self._tools: dict[str, Callable[..., Any]] = {}

    def register(self, name: str, function: Callable[..., Any]) -> None:
        if not name.replace("_", "").isalnum() or name.startswith("_"):
            raise ValueError("invalid tool name")
        if name in self._tools:
            raise ValueError(f"tool already registered: {name}")
        self._tools[name] = function

    def names(self) -> tuple[str, ...]:
        return tuple(sorted(self._tools))

    def invoke(self, name: str, arguments: dict[str, Any]) -> dict[str, Any]:
        if name not in self._tools:
            raise PermissionError(f"tool is not whitelisted: {name}")
        function = self._tools[name]
        inspect.signature(function).bind(**arguments)
        started = time.perf_counter()
        result = function(**arguments)
        return {
            "call_id": f"tool_{uuid4().hex}",
            "tool_name": name,
            "arguments": arguments,
            "result": result,
            "status": "success",
            "latency_ms": round((time.perf_counter() - started) * 1000, 3),
        }


default_registry = ToolRegistry()


def build_default_registry() -> ToolRegistry:
    from nova.tools.constraint_checker import check_constraints
    from nova.tools.corpus_search import search_corpus
    from nova.tools.csv_stats import (
        bootstrap_ci,
        check_duplicates,
        check_missing,
        compare_runs,
        compute_effect_size,
        describe,
        group_mean_std,
        paired_delta,
    )
    from nova.tools.experiment_reader import diagnose_bundle, read_experiment_bundle
    from nova.tools.passage_verifier import verify_passage

    registry = ToolRegistry()
    for name, function in {
        "search_corpus": search_corpus,
        "verify_passage": verify_passage,
        "read_experiment_bundle": read_experiment_bundle,
        "diagnose_bundle": diagnose_bundle,
        "describe": describe,
        "group_mean_std": group_mean_std,
        "paired_delta": paired_delta,
        "bootstrap_ci": bootstrap_ci,
        "check_missing": check_missing,
        "check_duplicates": check_duplicates,
        "compare_runs": compare_runs,
        "compute_effect_size": compute_effect_size,
        "check_constraints": check_constraints,
    }.items():
        registry.register(name, function)
    return registry
