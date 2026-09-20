from __future__ import annotations

from nova.storage.artifact_store import ArtifactStore


def write_report_artifact(run_id: str, name: str, content: str) -> dict[str, str]:
    path, sha256 = ArtifactStore().write_text(run_id, name, content)
    return {"path": str(path), "sha256": sha256}

