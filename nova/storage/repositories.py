from __future__ import annotations

import json
from datetime import UTC, datetime
from typing import Any

from pydantic import BaseModel

from nova.schemas import (
    AgentEvent,
    AgentMessage,
    EvaluationResult,
    FailureRecord,
    PolicyVersion,
    RunManifest,
    SkillVersion,
    TaskSpec,
)
from nova.storage.db import Database


def _dump(value: BaseModel | dict[str, Any] | list[Any]) -> str:
    if isinstance(value, BaseModel):
        return value.model_dump_json()
    return json.dumps(value, ensure_ascii=False, separators=(",", ":"), default=str)


def _now() -> str:
    return datetime.now(UTC).isoformat()


class NovaRepository:
    def __init__(self, db: Database) -> None:
        self.db = db
        self.db.initialize()

    def create_task(self, task: TaskSpec) -> None:
        with self.db.connect() as connection:
            connection.execute(
                "INSERT OR REPLACE INTO tasks VALUES (?, ?, ?, ?, ?, ?)",
                (
                    task.task_id,
                    task.task_kind.value,
                    task.objective,
                    task.namespace,
                    task.model_dump_json(),
                    task.created_at.isoformat(),
                ),
            )

    def get_task(self, task_id: str) -> TaskSpec | None:
        with self.db.connect() as connection:
            row = connection.execute("SELECT payload_json FROM tasks WHERE task_id=?", (task_id,)).fetchone()
        return TaskSpec.model_validate_json(row["payload_json"]) if row else None

    def create_run(self, manifest: RunManifest) -> None:
        now = _now()
        with self.db.connect() as connection:
            connection.execute(
                "INSERT OR REPLACE INTO runs VALUES (?, ?, ?, ?, ?, ?, ?)",
                (
                    manifest.run_id,
                    manifest.task_id,
                    manifest.status,
                    manifest.policy_version,
                    manifest.model_dump_json(),
                    now,
                    now,
                ),
            )

    def update_run(self, manifest: RunManifest) -> None:
        with self.db.connect() as connection:
            connection.execute(
                "UPDATE runs SET status=?, policy_version=?, manifest_json=?, updated_at=? WHERE run_id=?",
                (manifest.status, manifest.policy_version, manifest.model_dump_json(), _now(), manifest.run_id),
            )

    def get_run(self, run_id: str) -> RunManifest | None:
        with self.db.connect() as connection:
            row = connection.execute("SELECT manifest_json FROM runs WHERE run_id=?", (run_id,)).fetchone()
        return RunManifest.model_validate_json(row["manifest_json"]) if row else None

    def list_runs(self, limit: int = 50) -> list[RunManifest]:
        with self.db.connect() as connection:
            rows = connection.execute(
                "SELECT manifest_json FROM runs ORDER BY created_at DESC LIMIT ?", (limit,)
            ).fetchall()
        return [RunManifest.model_validate_json(row["manifest_json"]) for row in rows]

    def add_event(self, event: AgentEvent) -> None:
        with self.db.connect() as connection:
            connection.execute(
                "INSERT INTO agent_events VALUES (?, ?, ?, ?, ?, ?, ?, ?)",
                (
                    event.event_id,
                    event.run_id,
                    event.sequence,
                    event.event_type,
                    event.agent,
                    event.node_id,
                    _dump(event.payload),
                    event.created_at.isoformat(),
                ),
            )

    def next_event_sequence(self, run_id: str) -> int:
        with self.db.connect() as connection:
            row = connection.execute(
                "SELECT COALESCE(MAX(sequence), -1) + 1 AS next_sequence "
                "FROM agent_events WHERE run_id=?",
                (run_id,),
            ).fetchone()
        return int(row["next_sequence"])

    def list_events(self, run_id: str, after: int = -1) -> list[dict[str, Any]]:
        with self.db.connect() as connection:
            rows = connection.execute(
                "SELECT * FROM agent_events WHERE run_id=? AND sequence>? ORDER BY sequence",
                (run_id, after),
            ).fetchall()
        return [
            {
                "event_id": row["event_id"],
                "run_id": row["run_id"],
                "sequence": row["sequence"],
                "event_type": row["event_type"],
                "agent": row["agent"],
                "node_id": row["node_id"],
                "payload": json.loads(row["payload_json"]),
                "created_at": row["created_at"],
            }
            for row in rows
        ]

    def add_message(self, message: AgentMessage) -> None:
        with self.db.connect() as connection:
            connection.execute(
                "INSERT INTO messages VALUES (?, ?, ?, ?, ?, ?, ?)",
                (
                    message.message_id,
                    message.run_id,
                    message.sender,
                    message.recipient,
                    message.message_type,
                    _dump(message.payload),
                    message.created_at.isoformat(),
                ),
            )

    def add_tool_call(self, call: dict[str, Any]) -> None:
        with self.db.connect() as connection:
            connection.execute(
                "INSERT INTO tool_calls VALUES (?, ?, ?, ?, ?, ?, ?, ?)",
                (
                    call["call_id"],
                    call["run_id"],
                    call["tool_name"],
                    _dump(call.get("arguments", {})),
                    _dump(call.get("result", {})),
                    call.get("status", "success"),
                    float(call.get("latency_ms", 0)),
                    call.get("created_at", _now()),
                ),
            )

    def replace_claims(self, run_id: str, claims: list[BaseModel]) -> None:
        with self.db.connect() as connection:
            connection.execute("DELETE FROM claims WHERE run_id=?", (run_id,))
            connection.executemany(
                "INSERT INTO claims VALUES (?, ?, ?)",
                [(claim.claim_id, run_id, claim.model_dump_json()) for claim in claims],
            )

    def add_evaluation(self, result: EvaluationResult) -> None:
        with self.db.connect() as connection:
            connection.execute(
                "INSERT OR REPLACE INTO evaluation_results VALUES (?, ?, ?, ?, ?, ?, ?)",
                (
                    result.evaluation_id,
                    result.run_id,
                    result.split,
                    result.policy_version,
                    result.primary_score,
                    result.model_dump_json(),
                    _now(),
                ),
            )

    def add_artifact(self, run_id: str, artifact_id: str, kind: str, path: str, sha256: str) -> None:
        with self.db.connect() as connection:
            connection.execute(
                "INSERT OR REPLACE INTO artifacts VALUES (?, ?, ?, ?, ?, ?)",
                (artifact_id, run_id, kind, path, sha256, _now()),
            )

    def add_failure(self, failure: FailureRecord) -> None:
        with self.db.connect() as connection:
            connection.execute(
                "INSERT OR REPLACE INTO failures VALUES (?, ?, ?, ?, ?)",
                (failure.failure_id, failure.run_id, failure.failure_code, failure.model_dump_json(), _now()),
            )

    def list_failures(self, split: str = "train") -> list[FailureRecord]:
        with self.db.connect() as connection:
            rows = connection.execute("SELECT payload_json FROM failures ORDER BY created_at").fetchall()
        return [
            item
            for row in rows
            if (item := FailureRecord.model_validate_json(row["payload_json"])).split == split
        ]

    def save_policy(self, policy: PolicyVersion) -> None:
        with self.db.connect() as connection:
            connection.execute(
                "INSERT OR REPLACE INTO policy_versions VALUES (?, ?, ?, ?, ?)",
                (policy.version, policy.parent_version, policy.status, policy.model_dump_json(), _now()),
            )

    def list_policies(self) -> list[PolicyVersion]:
        with self.db.connect() as connection:
            rows = connection.execute(
                "SELECT payload_json FROM policy_versions ORDER BY created_at"
            ).fetchall()
        return [PolicyVersion.model_validate_json(row["payload_json"]) for row in rows]

    def save_skill(self, skill: SkillVersion) -> None:
        with self.db.connect() as connection:
            connection.execute(
                "INSERT OR REPLACE INTO skill_versions VALUES (?, ?, ?, ?, ?)",
                (skill.skill_id, skill.version, skill.status, skill.model_dump_json(), _now()),
            )

    def save_team_arm(self, policy_version: str, task_bucket: str, template: str, payload: BaseModel) -> None:
        with self.db.connect() as connection:
            connection.execute(
                "INSERT OR REPLACE INTO team_policy_stats VALUES (?, ?, ?, ?, ?)",
                (policy_version, task_bucket, template, payload.model_dump_json(), _now()),
            )
