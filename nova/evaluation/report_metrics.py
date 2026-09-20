from __future__ import annotations

import json
from pathlib import Path


def write_metrics_report(output: Path, comparison: dict) -> Path:
    output.mkdir(parents=True, exist_ok=True)
    (output / "summary.json").write_text(
        json.dumps(comparison, ensure_ascii=False, indent=2), encoding="utf-8"
    )
    summary = comparison["summary"]
    counts = comparison["win_tie_loss"]
    text = (
        "# Baseline vs Evolved\n\n"
        f"Mean paired delta: {summary['mean']:.4f} "
        f"(bootstrap 95% CI {summary['low']:.4f} to {summary['high']:.4f}).\n\n"
        f"Win / tie / loss: {counts['win']} / {counts['tie']} / {counts['loss']}.\n"
    )
    (output / "report.md").write_text(text, encoding="utf-8")
    return output / "report.md"

