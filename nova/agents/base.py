from __future__ import annotations

from abc import ABC, abstractmethod
from dataclasses import dataclass
from pathlib import Path
from typing import Any
from uuid import uuid4

from nova.orchestration.blackboard import Blackboard
from nova.schemas import AgentMessage, SkillVersion, TaskProfile, TaskSpec
from nova.storage import EventStore, NovaRepository
from nova.storage.event_store import append_jsonl
from nova.tools.registry import ToolRegistry


@dataclass(slots=True)
class AgentContext:
    task: TaskSpec
    profile: TaskProfile
    blackboard: Blackboard
    repository: NovaRepository
    events: EventStore
    tools: ToolRegistry
    run_id: str
    run_dir: Path
    mode: str
    policy_version: str
    skills: tuple[SkillVersion, ...] = ()
    tool_cost_units: float = 0.0

    @property
    def evolved(self) -> bool:
        deep_lit_team = (
            self.task.task_kind.value == "lit_audit"
            and "reviewer" in self.task.materials.get("selected_team_roles", [])
        )
        return self.policy_version not in {"baseline", "v0", "s0", "S0"} or deep_lit_team

    def has_skill(self, skill_id: str) -> bool:
        return any(skill.skill_id == skill_id and skill.status == "promoted" for skill in self.skills)

    def message(
        self,
        sender: str,
        recipient: str,
        message_type: str,
        payload: dict[str, Any],
        related_node_ids: list[str] | None = None,
    ) -> AgentMessage:
        message = AgentMessage(
            message_id=f"msg_{uuid4().hex}",
            task_id=self.task.task_id,
            run_id=self.run_id,
            sender=sender,
            recipient=recipient,
            message_type=message_type,
            payload=payload,
            related_node_ids=related_node_ids or [],
        )
        self.repository.add_message(message)
        append_jsonl(self.run_dir / "messages.jsonl", message)
        self.events.append(
            self.run_id,
            "agent_message",
            agent=sender,
            payload={
                "message_id": message.message_id,
                "sender": sender,
                "recipient": recipient,
                "message_type": message_type,
                "summary": payload.get("summary", payload.get("reason", "structured handoff")),
            },
        )
        return message

    def call_tool(self, agent: str, name: str, arguments: dict[str, Any]) -> Any:
        call = self.tools.invoke(name, arguments)
        self.tool_cost_units += 0.1
        record = {**call, "run_id": self.run_id, "agent": agent}
        self.repository.add_tool_call(record)
        append_jsonl(self.run_dir / "tool_calls.jsonl", record)
        self.events.append(
            self.run_id,
            "tool_completed",
            agent=agent,
            payload={"tool_name": name, "call_id": call["call_id"], "status": call["status"]},
        )
        return call["result"]


class NovaAgent(ABC):
    role: str

    @abstractmethod
    async def run(self, context: AgentContext, node_id: str) -> dict[str, Any]:
        raise NotImplementedError
