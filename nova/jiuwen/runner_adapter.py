"""Stable Runner entry points for openJiuwen 0.1.18."""

from __future__ import annotations

from typing import Any

from nova.jiuwen.agent_adapter import assert_sdk_adapter_available
from nova.jiuwen.compatibility import require_sdk


def require_runner_signature() -> str:
    assert_sdk_adapter_available()
    runner = require_sdk()["symbols"]["Runner"]
    signature = runner.get("methods", {}).get("run_agent")
    if not signature:
        raise RuntimeError("Runner.run_agent signature could not be inspected")
    return str(signature)


async def run_agent(agent: Any, inputs: Any, *, session: str | None = None) -> Any:
    assert_sdk_adapter_available()
    from openjiuwen.core.runner import Runner

    return await Runner.run_agent(agent=agent, inputs=inputs, session=session)
