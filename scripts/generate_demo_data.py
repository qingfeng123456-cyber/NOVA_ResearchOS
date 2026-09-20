"""Validate committed teaching fixtures and generate their reproducibility manifest."""

from __future__ import annotations

import hashlib
import json
import sys
from pathlib import Path

ROOT = Path(__file__).resolve().parents[1]
sys.path.insert(0, str(ROOT))


DEMO_FILES = (
    "lit_case.json",
    "idea_case.json",
    "exp_case.json",
    "experiment/metrics.csv",
    "experiment/config.yaml",
    "experiment/run.log",
    "experiment/experiment_manifest.json",
)


def main() -> int:
    demo = ROOT / "data" / "demo"
    missing = [name for name in DEMO_FILES if not (demo / name).is_file()]
    if missing:
        raise FileNotFoundError(f"missing committed demo inputs: {missing}")
    for name in ("lit_case.json", "idea_case.json"):
        payload = json.loads((demo / name).read_text(encoding="utf-8"))
        papers = payload.get("materials", {}).get("papers", [])
        if not papers or not all(paper.get("synthetic") is True for paper in papers):
            raise ValueError(f"{name} contains an unlabeled or empty paper fixture")
    exp_manifest = json.loads(
        (demo / "experiment" / "experiment_manifest.json").read_text(encoding="utf-8")
    )
    if exp_manifest.get("synthetic") is not True:
        raise ValueError("experiment manifest must explicitly declare synthetic=true")
    hashes = {
        name: hashlib.sha256((demo / name).read_bytes()).hexdigest()
        for name in DEMO_FILES
    }
    manifest = {
        "schema_version": "1.0",
        "fixture_type": "teaching_synthetic",
        "files": hashes,
        "case_count": 3,
    }
    target = demo / "manifest.json"
    target.write_text(json.dumps(manifest, indent=2, sort_keys=True) + "\n", encoding="utf-8")
    print(json.dumps({"status": "PASS", "manifest": str(target), **manifest}, indent=2))
    return 0


if __name__ == "__main__":
    raise SystemExit(main())
