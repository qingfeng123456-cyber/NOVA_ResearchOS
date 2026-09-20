from __future__ import annotations

from fastapi import APIRouter, HTTPException

from nova.api.service import service


router = APIRouter(prefix="/api/runs", tags=["runs"])


@router.get("")
async def list_runs(limit: int = 30):
    return [item.model_dump(mode="json") for item in service.repository.list_runs(min(max(limit, 1), 100))]


@router.get("/{run_id}")
async def get_run(run_id: str):
    run = service.repository.get_run(run_id)
    if run is None:
        raise HTTPException(status_code=404, detail="run not found")
    return run.model_dump(mode="json")


@router.get("/{run_id}/events")
async def get_events(run_id: str, after: int = -1):
    return service.repository.list_events(run_id, after)


def _artifact(run_id: str, name: str):
    try:
        return service.artifact(run_id, name)
    except FileNotFoundError:
        raise HTTPException(status_code=404, detail=f"{name} not available") from None


@router.get("/{run_id}/graph")
async def get_graph(run_id: str):
    return _artifact(run_id, "evidence_graph.json")


@router.get("/{run_id}/report")
async def get_report(run_id: str):
    return _artifact(run_id, "report.json")


@router.get("/{run_id}/blackboard")
async def get_blackboard(run_id: str):
    return _artifact(run_id, "blackboard.json")


@router.get("/{run_id}/evaluation")
async def get_evaluation(run_id: str):
    return _artifact(run_id, "evaluation.json")

