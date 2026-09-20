"""Runtime inspection for the locally installed openJiuwen distribution.

The root openjiuwen package intentionally exports only its version in 0.1.18.
Probing only that module therefore produces false negatives. All
version-specific import locations live in this integration package.
"""

from __future__ import annotations

import contextlib
import importlib
import importlib.metadata
import importlib.util
import inspect
import io
import json
import os
import platform
import sys
from datetime import UTC, datetime
from pathlib import Path
from typing import Any

from nova.settings import settings


SYMBOL_IMPORTS: dict[str, tuple[str, str]] = {
    "BaseAgent": ("openjiuwen.core.single_agent", "BaseAgent"),
    "AgentCard": ("openjiuwen.core.single_agent", "AgentCard"),
    "BaseTeam": ("openjiuwen.core.multi_agent", "BaseTeam"),
    "TeamCard": ("openjiuwen.core.multi_agent", "TeamCard"),
    "TeamRuntime": ("openjiuwen.core.multi_agent.team_runtime", "TeamRuntime"),
    "RuntimeConfig": ("openjiuwen.core.multi_agent.team_runtime", "RuntimeConfig"),
    "CommunicableAgent": (
        "openjiuwen.core.multi_agent.team_runtime",
        "CommunicableAgent",
    ),
    "MessageEnvelope": (
        "openjiuwen.core.multi_agent.team_runtime",
        "MessageEnvelope",
    ),
    "Runner": ("openjiuwen.core.runner", "Runner"),
    "Model": ("openjiuwen.core.foundation.llm", "Model"),
    "ModelClientConfig": ("openjiuwen.core.foundation.llm", "ModelClientConfig"),
    "ModelRequestConfig": ("openjiuwen.core.foundation.llm", "ModelRequestConfig"),
}

METHODS = (
    "configure",
    "invoke",
    "stream",
    "start",
    "stop",
    "register_agent",
    "send",
    "publish",
    "run_agent",
    "run_agent_team",
)


def _version(distribution: str) -> str | None:
    try:
        return importlib.metadata.version(distribution)
    except importlib.metadata.PackageNotFoundError:
        return None


def _safe_signature(obj: object) -> str | None:
    try:
        return str(inspect.signature(obj))
    except (TypeError, ValueError):
        return None


def _inspect_symbols() -> tuple[dict[str, dict[str, Any]], int]:
    found: dict[str, dict[str, Any]] = {}
    capture = io.StringIO()
    with contextlib.redirect_stdout(capture), contextlib.redirect_stderr(capture):
        for public_name, (module_name, attribute) in SYMBOL_IMPORTS.items():
            try:
                module = importlib.import_module(module_name)
                value = getattr(module, attribute)
                methods = {
                    name: _safe_signature(getattr(value, name))
                    for name in METHODS
                    if hasattr(value, name)
                }
                found[public_name] = {
                    "available": True,
                    "import_path": f"{module_name}.{attribute}",
                    "module": getattr(value, "__module__", module_name),
                    "qualname": getattr(value, "__qualname__", attribute),
                    "signature": _safe_signature(value),
                    "methods": methods,
                }
            except Exception as exc:  # doctor reports partial SDKs instead of crashing
                found[public_name] = {
                    "available": False,
                    "import_path": f"{module_name}.{attribute}",
                    "error": f"{type(exc).__name__}: {exc}",
                }
    return found, len([line for line in capture.getvalue().splitlines() if line.strip()])


def probe_sdk() -> dict[str, Any]:
    spec = importlib.util.find_spec("openjiuwen")
    installed = spec is not None
    symbols = {name: {"available": False} for name in SYMBOL_IMPORTS}
    import_error: str | None = None
    module_path: str | None = None
    suppressed_import_log_lines = 0
    if installed:
        try:
            package = importlib.import_module("openjiuwen")
            module_path = getattr(package, "__file__", None)
            symbols, suppressed_import_log_lines = _inspect_symbols()
        except Exception as exc:  # doctor must report broken installations, not crash
            import_error = f"{type(exc).__name__}: {exc}"
    credential_names = (
        "NOVA_LLM_API_KEY",
        "OPENAI_API_KEY",
        "DASHSCOPE_API_KEY",
        "DEEPSEEK_API_KEY",
    )
    credentials_configured = [name for name in credential_names if os.getenv(name, "").strip()]
    required_symbols = ("BaseAgent", "AgentCard", "TeamRuntime", "Runner", "Model")
    sdk_contract_ok = all(symbols[name].get("available") for name in required_symbols)
    return {
        "schema_version": "1.1",
        "checked_at": datetime.now(UTC).isoformat(),
        "platform": platform.platform(),
        "python": {
            "version": platform.python_version(),
            "executable": sys.executable,
            "supported": (3, 11) <= sys.version_info[:2] < (3, 14),
        },
        "openjiuwen": {
            "installed": installed,
            "version": _version("openjiuwen"),
            "module_path": module_path,
            "import_error": import_error,
            "sdk_contract_ok": sdk_contract_ok,
            "symbols": symbols,
            "suppressed_import_log_lines": suppressed_import_log_lines,
        },
        "dependencies": {
            name: {"installed": importlib.util.find_spec(name) is not None, "version": _version(dist)}
            for name, dist in (
                ("pydantic", "pydantic"),
                ("yaml", "PyYAML"),
                ("fastapi", "fastapi"),
                ("uvicorn", "uvicorn"),
                ("pytest", "pytest"),
            )
        },
        "credentials": {
            "configured_names": credentials_configured,
            "api_key_values_logged": False,
        },
        "checks": {
            "sdk_import": "PASS" if installed and not import_error else "NOT_RUN_NO_SDK",
            "sdk_contract": "PASS" if sdk_contract_ok else "FAIL_MISSING_SYMBOLS",
            "team_roundtrip": "NOT_RUN_NOT_REQUESTED",
            "model_live_call": (
                "NOT_RUN_NO_CREDENTIALS"
                if not credentials_configured
                else "NOT_RUN_NOT_REQUESTED"
            ),
        },
    }


def write_probe(report: dict[str, Any], output: Path | None = None) -> Path:
    settings.ensure_runtime()
    target = output or settings.runtime_dir / "sdk_probe.json"
    target.parent.mkdir(parents=True, exist_ok=True)
    target.write_text(json.dumps(report, ensure_ascii=False, indent=2), encoding="utf-8")
    return target
