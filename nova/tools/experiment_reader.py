from __future__ import annotations

import csv
import hashlib
import json
from pathlib import Path
from typing import Any

import yaml


ALLOWED_FILES = {"metrics.csv", "config.yaml", "config.yml", "config.json", "run.log", "experiment_manifest.json"}


def sha256_file(path: Path) -> str:
    digest = hashlib.sha256()
    with path.open("rb") as stream:
        for chunk in iter(lambda: stream.read(65536), b""):
            digest.update(chunk)
    return digest.hexdigest()


def _read(path: Path) -> Any:
    if path.suffix == ".csv":
        with path.open(encoding="utf-8-sig", newline="") as stream:
            return list(csv.DictReader(stream))
    if path.suffix in {".yaml", ".yml"}:
        return yaml.safe_load(path.read_text(encoding="utf-8")) or {}
    if path.suffix == ".json":
        return json.loads(path.read_text(encoding="utf-8"))
    return path.read_text(encoding="utf-8")


def read_experiment_bundle(bundle_path: str, allowed_root: str) -> dict[str, Any]:
    root = Path(allowed_root).resolve()
    bundle = Path(bundle_path).resolve()
    if root != bundle and root not in bundle.parents:
        raise PermissionError("experiment bundle is outside the authorized root")
    if not bundle.is_dir():
        raise FileNotFoundError(bundle)
    files: dict[str, Any] = {}
    hashes: dict[str, str] = {}
    for path in sorted(bundle.iterdir()):
        if path.is_file() and path.name in ALLOWED_FILES:
            files[path.name] = _read(path)
            hashes[path.name] = sha256_file(path)
    if "metrics.csv" not in files:
        raise ValueError("experiment bundle requires metrics.csv")
    return {"files": files, "hashes": hashes, "bundle": str(bundle)}


def diagnose_bundle(bundle: dict[str, Any]) -> list[dict[str, Any]]:
    files = bundle["files"]
    rows = files.get("metrics.csv", [])
    config = files.get("config.yaml") or files.get("config.yml") or files.get("config.json") or {}
    manifest = files.get("experiment_manifest.json", {})
    log = files.get("run.log", "")
    issues: list[dict[str, Any]] = []
    split_seeds = {row.get("split_seed") for row in rows if row.get("split_seed") not in (None, "")}
    if len(split_seeds) > 1:
        issues.append({"code": "split_inconsistency", "severity": "critical", "evidence": sorted(split_seeds)})
    if str(config.get("selection_split", "")).lower() == "test":
        issues.append({"code": "test_leakage", "severity": "critical", "evidence": ["config.selection_split"]})
    seeds = {row.get("seed") for row in rows if row.get("seed") not in (None, "")}
    if len(seeds) <= 1:
        issues.append({"code": "insufficient_seeds", "severity": "high", "evidence": sorted(seeds)})
    if config.get("early_stopping_metric") and manifest.get("reported_metric") and config["early_stopping_metric"] != manifest["reported_metric"]:
        issues.append({"code": "metric_mismatch", "severity": "high", "evidence": ["config", "manifest"]})
    if "ablation_enabled=false" in str(log).replace(" ", "").lower() and manifest.get("run_type") == "ablation":
        issues.append({"code": "ablation_no_effect", "severity": "critical", "evidence": ["run.log", "manifest"]})
    return issues

