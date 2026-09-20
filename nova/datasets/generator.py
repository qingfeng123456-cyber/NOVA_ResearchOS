from __future__ import annotations

import hashlib
import json
import random
from pathlib import Path

from nova.datasets.manifest import BenchmarkCaseRef, BenchmarkManifest
from nova.settings import PROJECT_ROOT


COUNTS = {"train": 6, "dev": 3, "validation": 3, "test": 3}
KINDS = {
    "lit_audit": PROJECT_ROOT / "data" / "demo" / "lit_case.json",
    "exp_doctor": PROJECT_ROOT / "data" / "demo" / "exp_case.json",
    "idea_forge": PROJECT_ROOT / "data" / "demo" / "idea_case.json",
}


def _encoded(value: object) -> bytes:
    return json.dumps(value, ensure_ascii=False, sort_keys=True, separators=(",", ":")).encode("utf-8")


def _digest(value: object) -> str:
    return hashlib.sha256(_encoded(value)).hexdigest()


def build_benchmark(root: Path | None = None, seed: int = 20260913) -> BenchmarkManifest:
    destination = root or PROJECT_ROOT / "data" / "benchmark"
    destination.mkdir(parents=True, exist_ok=True)
    answers_root = destination / "_answers"
    rng = random.Random(seed)
    case_refs: list[BenchmarkCaseRef] = []
    split_inputs: dict[str, list[str]] = {name: [] for name in COUNTS}
    templates = {
        kind: json.loads(path.read_text(encoding="utf-8")) for kind, path in KINDS.items()
    }
    for split, count in COUNTS.items():
        (destination / split).mkdir(parents=True, exist_ok=True)
        (answers_root / split).mkdir(parents=True, exist_ok=True)
        for kind, template in templates.items():
            for index in range(count):
                case_id = f"{split}_{kind}_{index + 1:03d}"
                materials = json.loads(json.dumps(template["materials"]))
                answer = materials.pop("gold")
                if split == "test" and index == count - 1 and kind == "lit_audit":
                    materials["target_claims"][0]["evidence_ids"] = ["p01:s1", "p03:s1"]
                    answer["claim_labels"] = {"c01": "verified"}
                    answer["valid_evidence_ids"] = ["p01:s1"]
                    answer["contradicting_evidence_ids"] = []
                if split == "test" and index == count - 1 and kind == "idea_forge":
                    materials["hypothesis_candidates"] = materials["hypothesis_candidates"][:2]
                    answer["constraints"]["hypothesis_count"] = 2
                input_payload = {
                    "case_id": case_id,
                    "objective": f"{template['objective']} [synthetic variant {index + 1}; nonce {rng.randrange(10_000, 99_999)}]",
                    "task_kind": kind,
                    "budget_class": "medium",
                    "constraints": template.get("constraints", {}),
                    "materials": materials,
                    "bundle_rel": "data/demo/experiment" if kind == "exp_doctor" else null_value(),
                    "namespace": f"benchmark/{split}",
                }
                input_payload = {key: value for key, value in input_payload.items() if value is not None}
                input_bytes, answer_bytes = _encoded(input_payload), _encoded(answer)
                input_path = destination / split / f"{case_id}.json"
                answer_path = answers_root / split / f"{case_id}.json"
                input_path.write_bytes(input_bytes)
                answer_path.write_bytes(answer_bytes)
                split_inputs[split].append(hashlib.sha256(input_bytes).hexdigest())
                case_refs.append(
                    BenchmarkCaseRef(
                        case_id=case_id,
                        split=split,
                        task_kind=kind,
                        input_path=input_path.relative_to(PROJECT_ROOT).as_posix(),
                        input_sha256=hashlib.sha256(input_bytes).hexdigest(),
                        answer_sha256=hashlib.sha256(answer_bytes).hexdigest(),
                    )
                )
    split_hashes = {
        split: hashlib.sha256("".join(sorted(hashes)).encode()).hexdigest()
        for split, hashes in split_inputs.items()
    }
    manifest = BenchmarkManifest(
        seed=seed,
        generator_version="1.0",
        generator_commit="NOT_GIT_REPOSITORY",
        cases=case_refs,
        split_hashes=split_hashes,
    )
    (destination / "manifest.json").write_text(manifest.model_dump_json(indent=2), encoding="utf-8")
    return manifest


def null_value() -> None:
    return None
