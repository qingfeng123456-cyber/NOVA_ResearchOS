from __future__ import annotations

from fastapi import APIRouter, BackgroundTasks, HTTPException

from nova.api.service import service
from nova.evolution.evolution_engine import EvolutionEngine


router = APIRouter(prefix="/api/evolution", tags=["evolution"])


@router.get("/versions")
async def versions():
    return service.evolution_summary()


@router.get("/summary")
async def summary():
    return service.evolution_summary()


@router.post("/train")
async def train(background: BackgroundTasks, epochs: int = 1):
    if not 1 <= epochs <= 5:
        raise HTTPException(status_code=400, detail="epochs must be 1..5")
    background.add_task(_run_evolution, epochs)
    return {"status": "queued", "epochs": epochs}


def _run_evolution(epochs: int) -> None:
    engine = EvolutionEngine()
    for epoch in range(epochs):
        engine.run_epoch(epoch + 1)


@router.post("/{version}/promote")
async def promote(version: str):
    try:
        return service.versions.promote(version).model_dump(mode="json")
    except (FileNotFoundError, PermissionError) as exc:
        raise HTTPException(status_code=409, detail=str(exc)) from None
