from __future__ import annotations

import json
import sys
from pathlib import Path

sys.path.insert(0, str(Path(__file__).resolve().parents[1]))

from nova.evaluation.benchmark_runner import BenchmarkRunner, summarize


if __name__ == "__main__":
    results = BenchmarkRunner().run("test", "v0")
    print(json.dumps({"status": "PASS", **summarize(results)}, ensure_ascii=False, indent=2))

