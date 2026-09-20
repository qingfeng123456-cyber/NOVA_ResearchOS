from __future__ import annotations

import asyncio

from fastapi import APIRouter, BackgroundTasks, HTTPException

from nova.api.service import service
from nova.evaluation.benchmark_runner import BenchmarkRunner


router = APIRouter(prefix="/api/benchmark", tags=["benchmark"])


@router.post("/run")
async def run_benchmark(background: BackgroundTasks, split: str = "test", policy: str = "v0"):
    if split not in {"train", "dev", "validation", "test"}:
        raise HTTPException(status_code=400, detail="invalid split")
    background.add_task(
        BenchmarkRunner().run,
        split,
        policy,
    )
    return {"status": "queued", "split": split, "policy": policy}


@router.get("/compare/{experiment_id}")
async def compare(experiment_id: str, baseline: str = "v0", candidate: str = "production", split: str = "test"):
    if experiment_id != "latest":
        raise HTTPException(status_code=404, detail="only latest live comparison is exposed")
    return await asyncio.to_thread(service.benchmark_compare, baseline, candidate, split)
