"""Validated openJiuwen 0.1.18 TeamRuntime adapter."""

from __future__ import annotations

from collections.abc import AsyncIterator, Callable
from typing import Any
from uuid import uuid4

from nova.jiuwen.compatibility import JiuwenUnavailable, require_sdk


class JiuwenTeamRuntime:
    """Small stable facade over openJiuwen P2P messaging."""

    def __init__(self, team_id: str | None = None, timeout: float = 10.0) -> None:
        sdk = require_sdk()
        if sdk["version"] != "0.1.18":
            raise JiuwenUnavailable(
                f"openJiuwen {sdk['version']} is installed; this adapter is validated for 0.1.18"
            )
        from openjiuwen.core.multi_agent.team_runtime import RuntimeConfig, TeamRuntime

        self._runtime = TeamRuntime(
            RuntimeConfig(team_id=team_id or f"nova_{uuid4().hex[:12]}", p2p_timeout=timeout)
        )
        self._agent_types: dict[str, type] = {}

    def register_handler(
        self,
        agent_id: str,
        handler: Callable[[Any, Any, Any], Any],
    ) -> None:
        """Register a real openJiuwen BaseAgent backed by a handler."""
        from openjiuwen.core.multi_agent.team_runtime import CommunicableAgent
        from openjiuwen.core.single_agent import AgentCard, BaseAgent

        class HandlerAgent(CommunicableAgent, BaseAgent):
            def __init__(self, card: AgentCard) -> None:
                super().__init__(card=card)

            def configure(self, config: Any) -> "HandlerAgent":
                self._config = config
                return self

            async def invoke(self, inputs: Any, session: Any = None) -> Any:
                result = handler(self, inputs, session)
                if hasattr(result, "__await__"):
                    return await result
                return result

            async def stream(
                self,
                inputs: Any,
                session: Any = None,
                stream_modes: Any = None,
            ) -> AsyncIterator[Any]:
                del stream_modes
                yield await self.invoke(inputs, session)

        card = AgentCard(
            id=agent_id,
            name=agent_id,
            description="NOVA openJiuwen adapter agent",
            input_params={"type": "object"},
            output_params={"type": "object"},
        )
        self._agent_types[agent_id] = HandlerAgent
        self._runtime.register_agent(card, lambda: HandlerAgent(card))

    async def send(
        self,
        message: Any,
        *,
        recipient: str,
        sender: str,
        session_id: str | None = None,
    ) -> Any:
        return await self._runtime.send(
            message,
            recipient=recipient,
            sender=sender,
            session_id=session_id,
        )

    async def __aenter__(self) -> "JiuwenTeamRuntime":
        await self._runtime.start()
        return self

    async def __aexit__(self, exc_type: Any, exc: Any, tb: Any) -> None:
        await self._runtime.stop()


async def run_team_roundtrip() -> dict[str, Any]:
    """Exercise Director -> Scout -> Auditor through SDK P2P routing, no LLM."""
    suffix = uuid4().hex[:10]
    ids = {
        "director": f"nova_director_{suffix}",
        "scout": f"nova_scout_{suffix}",
        "auditor": f"nova_auditor_{suffix}",
    }
    runtime = JiuwenTeamRuntime(team_id=f"nova_probe_{suffix}", timeout=10.0)

    def session_id(session: Any) -> str | None:
        getter = getattr(session, "get_session_id", None)
        return getter() if callable(getter) else None

    async def director(agent: Any, payload: Any, session: Any) -> Any:
        updated = {**payload, "route": [*payload.get("route", []), "director"]}
        return await agent.send(
            updated,
            ids["scout"],
            session_id=session_id(session),
            timeout=10.0,
        )

    async def scout(agent: Any, payload: Any, session: Any) -> Any:
        updated = {**payload, "route": [*payload.get("route", []), "literature_scout"]}
        return await agent.send(
            updated,
            ids["auditor"],
            session_id=session_id(session),
            timeout=10.0,
        )

    async def auditor(_agent: Any, payload: Any, _session: Any) -> Any:
        return {
            **payload,
            "route": [*payload.get("route", []), "evidence_auditor"],
            "audited": True,
        }

    runtime.register_handler(ids["director"], director)
    runtime.register_handler(ids["scout"], scout)
    runtime.register_handler(ids["auditor"], auditor)
    async with runtime:
        response = await runtime.send(
            {"claim_id": "probe_claim", "route": []},
            recipient=ids["director"],
            sender="nova_doctor",
            session_id=f"probe_session_{suffix}",
        )
    expected = ["director", "literature_scout", "evidence_auditor"]
    passed = response.get("route") == expected and response.get("audited") is True
    return {
        "status": "PASS" if passed else "FAIL",
        "sdk_version": require_sdk()["version"],
        "transport": "openjiuwen.TeamRuntime.P2P",
        "route": response.get("route"),
        "audited": response.get("audited"),
        "model_called": False,
    }
