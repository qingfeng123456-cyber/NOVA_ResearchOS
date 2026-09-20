from __future__ import annotations

from functools import lru_cache
from typing import Any

from nova.jiuwen.sdk_probe import probe_sdk


class JiuwenUnavailable(RuntimeError):
    pass


@lru_cache(maxsize=1)
def capabilities() -> dict[str, Any]:
    """Cache the expensive SDK contract inspection for one process.

    The doctor still calls ``probe_sdk`` directly and therefore always produces
    a fresh machine report. Runtime callers only need an immutable capability
    snapshot; repeatedly inspecting every public signature added hundreds of
    milliseconds to short research missions.
    """
    return probe_sdk()["openjiuwen"]


def require_sdk() -> dict[str, Any]:
    result = capabilities()
    if not result["installed"]:
        raise JiuwenUnavailable(
            "live mode requires openJiuwen, but the SDK is not installed; run `python main.py doctor --sdk`"
        )
    if result["import_error"]:
        raise JiuwenUnavailable(f"openJiuwen import failed: {result['import_error']}")
    return result
