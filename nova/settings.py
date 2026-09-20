"""Central settings and path boundaries for NOVA ResearchOS."""

from __future__ import annotations

import os
from dataclasses import dataclass
from pathlib import Path


PROJECT_ROOT = Path(__file__).resolve().parents[1]


@dataclass(frozen=True, slots=True)
class Settings:
    project_root: Path = PROJECT_ROOT
    runtime_dir: Path = PROJECT_ROOT / "runtime"
    db_path: Path = PROJECT_ROOT / os.getenv("NOVA_DB_PATH", "runtime/db/nova.db")
    provider: str = os.getenv("NOVA_LLM_PROVIDER", "openai_compatible")
    model: str = os.getenv("NOVA_LLM_MODEL", "")
    api_base: str = os.getenv("NOVA_LLM_API_BASE", "")
    api_key_configured: bool = bool(os.getenv("NOVA_LLM_API_KEY", "").strip())

    def ensure_runtime(self) -> None:
        for path in (
            self.runtime_dir / "db",
            self.runtime_dir / "runs",
            self.runtime_dir / "artifacts",
            self.runtime_dir / "policies",
            self.runtime_dir / "cache",
            self.runtime_dir / "experiments",
        ):
            path.mkdir(parents=True, exist_ok=True)


settings = Settings()

