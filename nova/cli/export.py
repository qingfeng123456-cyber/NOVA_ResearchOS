from __future__ import annotations

import hashlib
import json
import shutil
from datetime import UTC, datetime
from pathlib import Path

from nova.settings import PROJECT_ROOT, settings


EXCLUDED_NAMES = {
    ".env",
    ".git",
    ".idea",
    ".venv",
    "__pycache__",
    ".pytest_cache",
    ".ruff_cache",
    "logs",
    "runtime",
}


def _ignore(_directory: str, names: list[str]) -> set[str]:
    return {name for name in names if name in EXCLUDED_NAMES or name.endswith((".pyc", ".pyo"))}


def _hashes(root: Path) -> list[str]:
    lines: list[str] = []
    for path in sorted(item for item in root.rglob("*") if item.is_file()):
        digest = hashlib.sha256(path.read_bytes()).hexdigest()
        lines.append(f"{digest}  {path.relative_to(root).as_posix()}")
    return lines


def export_bundle() -> int:
    stamp = datetime.now(UTC).strftime("%Y%m%dT%H%M%SZ")
    export_root = settings.runtime_dir / "exports" / f"NOVA_ResearchOS_{stamp}"
    source = export_root / "source"
    export_root.mkdir(parents=True, exist_ok=False)
    shutil.copytree(PROJECT_ROOT, source, ignore=_ignore)
    result_dir = settings.runtime_dir / "experiments"
    included_results: list[str] = []
    if result_dir.exists():
        production_pointer = settings.runtime_dir / "policies" / "production.json"
        production = (
            json.loads(production_pointer.read_text(encoding="utf-8"))["version"]
            if production_pointer.exists()
            else "v0"
        )
        final_results = export_root / "experiment_results"
        for name in ("s0_s4", "final_compare", "performance", f"{production}_test"):
            candidate = result_dir / name
            if candidate.exists():
                final_results.mkdir(exist_ok=True)
                shutil.copytree(candidate, final_results / name)
                included_results.append(name)
    probe = settings.runtime_dir / "sdk_probe.json"
    if probe.exists():
        (export_root / "environment").mkdir()
        shutil.copy2(probe, export_root / "environment" / "sdk_probe.json")
    manifest = {
        "schema_version": "1.0",
        "created_at": datetime.now(UTC).isoformat(),
        "source_root": "source",
        "excluded": sorted(EXCLUDED_NAMES),
        "included_results": included_results,
        "credentials_included": False,
    }
    (export_root / "bundle_manifest.json").write_text(
        json.dumps(manifest, ensure_ascii=False, indent=2), encoding="utf-8"
    )
    (export_root / "SHA256SUMS.txt").write_text("\n".join(_hashes(export_root)) + "\n", encoding="utf-8")
    archive = shutil.make_archive(str(export_root), "zip", root_dir=export_root)
    print(
        json.dumps(
            {"status": "PASS", "directory": str(export_root), "archive": archive},
            ensure_ascii=False,
            indent=2,
        )
    )
    return 0
