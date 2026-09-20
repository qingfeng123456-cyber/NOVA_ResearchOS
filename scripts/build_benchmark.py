from __future__ import annotations

import argparse
import json
import sys
from pathlib import Path

sys.path.insert(0, str(Path(__file__).resolve().parents[1]))

from nova.datasets.generator import build_benchmark
from nova.datasets.validators import validate_manifest


def main() -> int:
    parser = argparse.ArgumentParser()
    parser.add_argument("--seed", type=int, default=20260913)
    args = parser.parse_args()
    manifest = build_benchmark(seed=args.seed)
    errors = validate_manifest(manifest)
    print(
        json.dumps(
            {
                "status": "PASS" if not errors else "FAIL",
                "cases": len(manifest.cases),
                "split_hashes": manifest.split_hashes,
                "errors": errors,
            },
            ensure_ascii=False,
            indent=2,
        )
    )
    return int(bool(errors))


if __name__ == "__main__":
    raise SystemExit(main())
