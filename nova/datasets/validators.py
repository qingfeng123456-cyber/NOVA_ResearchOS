from __future__ import annotations

import hashlib
from pathlib import Path

from nova.datasets.manifest import BenchmarkManifest
from nova.settings import PROJECT_ROOT


def validate_manifest(manifest: BenchmarkManifest, root: Path | None = None) -> list[str]:
    benchmark_root = root or PROJECT_ROOT / "data" / "benchmark"
    errors: list[str] = []
    case_ids = [case.case_id for case in manifest.cases]
    if len(case_ids) != len(set(case_ids)):
        errors.append("duplicate_case_id")
    seen_inputs: set[str] = set()
    for case in manifest.cases:
        path = PROJECT_ROOT / case.input_path if root is None else benchmark_root / case.split / f"{case.case_id}.json"
        digest = hashlib.sha256(path.read_bytes()).hexdigest()
        if digest != case.input_sha256:
            errors.append(f"input_hash_mismatch:{case.case_id}")
        marker = f"{case.split}:{case.input_sha256}"
        if marker in seen_inputs:
            errors.append(f"duplicate_input:{case.case_id}")
        seen_inputs.add(marker)
    return errors

