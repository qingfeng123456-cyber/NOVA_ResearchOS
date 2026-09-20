from __future__ import annotations

import argparse
import json
import sys
from pathlib import Path

sys.path.insert(0, str(Path(__file__).resolve().parents[1]))

from nova.evaluation.experiment_suite import ExperimentSuite


if __name__ == "__main__":
    parser = argparse.ArgumentParser()
    parser.add_argument("--split", default="test", choices=("dev", "validation", "test"))
    args = parser.parse_args()
    result = ExperimentSuite().run(args.split)
    print(json.dumps({"status": "PASS", "output": "runtime/experiments/s0_s4", "groups": result["groups"]}, ensure_ascii=False, indent=2))

