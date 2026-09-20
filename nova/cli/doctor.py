"""Environment doctor command."""

from __future__ import annotations

import asyncio
import contextlib
import io
import json
from typing import Any

from nova.jiuwen.sdk_probe import probe_sdk, write_probe


def run_doctor(*, sdk: bool = False, model: bool = False, team: bool = False) -> dict[str, Any]:
    report = probe_sdk()
    report["requested_checks"] = {"sdk": sdk, "model": model, "team": team}
    if team:
        capture = io.StringIO()
        try:
            from nova.jiuwen.team_runtime import run_team_roundtrip

            with contextlib.redirect_stdout(capture), contextlib.redirect_stderr(capture):
                result = asyncio.run(run_team_roundtrip())
            report["team_roundtrip"] = result
            report["checks"]["team_roundtrip"] = result["status"]
        except Exception as exc:
            report["team_roundtrip"] = {
                "status": "FAIL",
                "error_type": type(exc).__name__,
                "message": str(exc),
                "model_called": False,
            }
            report["checks"]["team_roundtrip"] = "FAIL"
        report["team_roundtrip"]["suppressed_sdk_log_lines"] = len(
            [line for line in capture.getvalue().splitlines() if line.strip()]
        )
    if model:
        if not report["credentials"]["configured_names"]:
            report["checks"]["model_live_call"] = "NOT_RUN_NO_CREDENTIALS"
        else:
            report["checks"]["model_live_call"] = "NOT_RUN_USE_DEDICATED_LIVE_DEMO"
    report["probe_file"] = str(write_probe(report))
    print(json.dumps(report, ensure_ascii=False, indent=2))
    return report
