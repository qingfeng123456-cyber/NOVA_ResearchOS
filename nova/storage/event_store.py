from __future__ import annotations

import json
from pathlib import Path
from uuid import uuid4

from nova.schemas import AgentEvent
from nova.settings import settings
from nova.storage.repositories import NovaRepository


class EventStore:
    def __init__(self, repository: NovaRepository, runs_dir: Path | None = None) -> None:
        self.repository = repository
        self.runs_dir = runs_dir or settings.runtime_dir / "runs"
        self._next_sequence: dict[str, int] = {}

    def append(
        self,
        run_id: str,
        event_type: str,
        *,
        agent: str | None = None,
        node_id: str | None = None,
        payload: dict | None = None,
    ) -> AgentEvent:
        sequence = self._next_sequence.get(run_id)
        if sequence is None:
            sequence = self.repository.next_event_sequence(run_id)
        event = AgentEvent(
            event_id=f"evt_{uuid4().hex}",
            run_id=run_id,
            event_type=event_type,
            agent=agent,
            node_id=node_id,
            payload=payload or {},
            sequence=sequence,
        )
        self.repository.add_event(event)
        self._next_sequence[run_id] = sequence + 1
        run_dir = self.runs_dir / run_id
        run_dir.mkdir(parents=True, exist_ok=True)
        with (run_dir / "events.jsonl").open("a", encoding="utf-8") as stream:
            stream.write(event.model_dump_json() + "\n")
        return event


def append_jsonl(path: Path, value: object) -> None:
    path.parent.mkdir(parents=True, exist_ok=True)
    if hasattr(value, "model_dump_json"):
        encoded = value.model_dump_json()  # type: ignore[union-attr]
    else:
        encoded = json.dumps(value, ensure_ascii=False, default=str)
    with path.open("a", encoding="utf-8") as stream:
        stream.write(encoded + "\n")
