from __future__ import annotations

import hashlib
import json
from pathlib import Path
from typing import Any

from nova.settings import settings


class ArtifactStore:
    def __init__(self, root: Path | None = None) -> None:
        self.root = (root or settings.runtime_dir / "runs").resolve()

    def run_dir(self, run_id: str) -> Path:
        if not run_id or any(char not in "abcdefghijklmnopqrstuvwxyzABCDEFGHIJKLMNOPQRSTUVWXYZ0123456789_-" for char in run_id):
            raise ValueError("unsafe run id")
        target = (self.root / run_id).resolve()
        if self.root not in target.parents:
            raise ValueError("artifact path escapes root")
        target.mkdir(parents=True, exist_ok=True)
        return target

    def write_json(self, run_id: str, name: str, value: Any) -> tuple[Path, str]:
        if not name.endswith(".json") or Path(name).name != name:
            raise ValueError("artifact name must be a simple .json filename")
        path = self.run_dir(run_id) / name
        if hasattr(value, "model_dump"):
            value = value.model_dump(mode="json")
        encoded = json.dumps(value, ensure_ascii=False, indent=2, default=str).encode("utf-8")
        path.write_bytes(encoded)
        return path, hashlib.sha256(encoded).hexdigest()

    def write_text(self, run_id: str, name: str, text: str) -> tuple[Path, str]:
        if Path(name).name != name:
            raise ValueError("unsafe artifact name")
        encoded = text.encode("utf-8")
        path = self.run_dir(run_id) / name
        path.write_bytes(encoded)
        return path, hashlib.sha256(encoded).hexdigest()

