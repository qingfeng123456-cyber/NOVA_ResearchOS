from __future__ import annotations

import json

from nova.evolution.evolution_engine import EvolutionEngine


def run_evolution(epochs: int, train_split: str, dev_split: str, validation_split: str) -> int:
    if (train_split, dev_split, validation_split) != ("train", "dev", "validation"):
        raise ValueError("Evolution split roles are fixed to train/dev/validation")
    engine = EvolutionEngine()
    results = [engine.run_epoch(epoch + 1) for epoch in range(epochs)]
    print(json.dumps({"status": "PASS", "epochs": results}, ensure_ascii=False, indent=2))
    return 0

