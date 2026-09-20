from __future__ import annotations

import pytest

from nova.datasets.split import DatasetStore, EvolutionDatasetView


def test_benchmark_case_ids_are_disjoint_and_answers_are_not_agent_inputs():
    store = DatasetStore()
    split_ids = {
        split: {case.ref.case_id for case in store.load_cases(split)}
        for split in ("train", "dev", "validation", "test")
    }
    for left, left_ids in split_ids.items():
        for right, right_ids in split_ids.items():
            if left != right:
                assert left_ids.isdisjoint(right_ids)
    assert all("gold" not in case.task.materials for split in split_ids for case in store.load_cases(split))

    with pytest.raises(PermissionError):
        store.load_answer(next(iter(split_ids["train"])), "train", purpose="agent")
    with pytest.raises(PermissionError):
        store.load_answer(next(iter(split_ids["test"])), "test", purpose="validation_gate")
    with pytest.raises(PermissionError):
        EvolutionDatasetView(store).cases("test")

