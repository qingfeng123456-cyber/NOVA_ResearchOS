"""Agent-level preflight for the validated openJiuwen adapter."""

from __future__ import annotations

from collections.abc import AsyncIterator
import logging
import os
from typing import Any
from uuid import uuid4

from nova.jiuwen.compatibility import JiuwenUnavailable, require_sdk
from nova.settings import settings


VALIDATED_SDK_VERSION = "0.1.18"


def _configure_sdk_logging() -> None:
    if os.getenv("NOVA_JIUWEN_VERBOSE", "").lower() in {"1", "true", "yes"}:
        return
    from openjiuwen.core.common import logging as jiuwen_logging

    for name in (
        "logger",
        "agent_logger",
        "multi_agent_logger",
        "session_logger",
        "runner_logger",
        "llm_logger",
    ):
        getattr(jiuwen_logging, name).set_level(logging.ERROR)


def assert_sdk_adapter_available() -> None:
    sdk = require_sdk()
    if sdk["version"] != VALIDATED_SDK_VERSION:
        raise JiuwenUnavailable(
            f"openJiuwen {sdk['version']} is installed; "
            f"validated adapter requires {VALIDATED_SDK_VERSION}"
        )
    required = ("BaseAgent", "AgentCard", "TeamRuntime", "Runner", "Model")
    missing = [name for name in required if not sdk["symbols"].get(name, {}).get("available")]
    if missing:
        raise JiuwenUnavailable(f"installed SDK lacks required symbols: {missing}")


def assert_live_available() -> None:
    assert_sdk_adapter_available()
    if not settings.api_key_configured:
        raise JiuwenUnavailable("NOT_RUN_NO_CREDENTIALS")
    if not settings.model:
        raise JiuwenUnavailable("NOT_RUN_NO_MODEL_CONFIGURED")


def build_domain_agent_adapter(domain_agent: Any) -> Any:
    """Wrap a NOVA domain agent in a real openJiuwen BaseAgent."""
    assert_sdk_adapter_available()
    _configure_sdk_logging()
    from openjiuwen.core.single_agent import AgentCard, BaseAgent

    card = AgentCard(
        id=f"nova_{domain_agent.role}_{uuid4().hex[:10]}",
        name=domain_agent.role,
        description=f"NOVA ResearchOS role adapter: {domain_agent.role}",
        input_params={"type": "object"},
        output_params={"type": "object"},
    )

    class DomainAgentAdapter(BaseAgent):
        def __init__(self) -> None:
            super().__init__(card=card)

        def configure(self, config: Any) -> "DomainAgentAdapter":
            self._config = config
            return self

        async def invoke(self, inputs: Any, session: Any = None) -> Any:
            del session
            return await domain_agent.run(inputs["context"], inputs["node_id"])

        async def stream(
            self,
            inputs: Any,
            session: Any = None,
            stream_modes: Any = None,
        ) -> AsyncIterator[Any]:
            del stream_modes
            yield await self.invoke(inputs, session)

    return DomainAgentAdapter()
