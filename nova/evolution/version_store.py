from __future__ import annotations

import json
from datetime import UTC, datetime
from pathlib import Path

from nova.schemas import PolicyVersion
from nova.settings import settings


class VersionStore:
    def __init__(self, root: Path | None = None) -> None:
        self.root = root or settings.runtime_dir / "policies"
        self.root.mkdir(parents=True, exist_ok=True)
        if not (self.root / "v0.json").exists():
            self.save(
                PolicyVersion(
                    version="v0",
                    parent_version=None,
                    status="baseline",
                    change_type="baseline",
                    change_summary="Frozen baseline: search → summarize → cite",
                )
            )
        if not (self.root / "production.json").exists():
            self._write_pointer("v0")

    def save(self, version: PolicyVersion) -> None:
        (self.root / f"{version.version}.json").write_text(version.model_dump_json(indent=2), encoding="utf-8")

    def get(self, version: str) -> PolicyVersion:
        if version == "production":
            version = self.production_version()
        return PolicyVersion.model_validate_json((self.root / f"{version}.json").read_text(encoding="utf-8"))

    def list(self) -> list[PolicyVersion]:
        return sorted(
            (
                PolicyVersion.model_validate_json(path.read_text(encoding="utf-8"))
                for path in self.root.glob("v*.json")
            ),
            key=lambda item: int(item.version.removeprefix("v")),
        )

    def production_version(self) -> str:
        return json.loads((self.root / "production.json").read_text(encoding="utf-8"))["version"]

    def next_version(self) -> str:
        versions = [int(item.version.removeprefix("v")) for item in self.list()]
        return f"v{max(versions, default=0) + 1}"

    def promote(self, version: str) -> PolicyVersion:
        candidate = self.get(version)
        if candidate.gate is None or not candidate.gate.passed:
            raise PermissionError("candidate cannot be promoted without a passing validation gate")
        candidate.status = "promoted"
        candidate.published_at = datetime.now(UTC)
        self.save(candidate)
        self._write_pointer(candidate.version)
        return candidate

    def reject(self, version: str) -> PolicyVersion:
        candidate = self.get(version)
        candidate.status = "rejected"
        self.save(candidate)
        return candidate

    def rollback(self, version: str | None = None) -> str:
        current = self.get(version or self.production_version())
        if current.parent_version is None:
            raise ValueError("baseline has no parent to roll back to")
        current.status = "rolled_back"
        self.save(current)
        self._write_pointer(current.parent_version)
        return current.parent_version

    def _write_pointer(self, version: str) -> None:
        (self.root / "production.json").write_text(
            json.dumps({"version": version}, ensure_ascii=False, indent=2), encoding="utf-8"
        )

