from __future__ import annotations

from datetime import UTC, datetime
from typing import Any, Literal

from pydantic import Field

from nova.schemas.task import StrictModel


MessageType = Literal[
    "assignment",
    "result",
    "challenge",
    "revision_request",
    "evidence",
    "audit",
    "handoff",
    "status",
]


class AgentMessage(StrictModel):
    message_id: str
    task_id: str
    run_id: str
    sender: str
    recipient: str
    message_type: MessageType
    payload: dict[str, Any]
    related_node_ids: list[str] = Field(default_factory=list)
    created_at: datetime = Field(default_factory=lambda: datetime.now(UTC))


class AgentEvent(StrictModel):
    event_id: str
    run_id: str
    event_type: str
    agent: str | None = None
    node_id: str | None = None
    payload: dict[str, Any] = Field(default_factory=dict)
    sequence: int = Field(ge=0)
    created_at: datetime = Field(default_factory=lambda: datetime.now(UTC))

