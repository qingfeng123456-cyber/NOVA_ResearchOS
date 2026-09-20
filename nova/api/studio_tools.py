from __future__ import annotations

from uuid import uuid4

from fastapi import APIRouter, BackgroundTasks, HTTPException

from nova.api.service import service
from nova.schemas.api import CreateTaskRequest, StudioTaskResponse


router = APIRouter(prefix="/api/studio", tags=["openJiuwen Studio tools"])


@router.post("/research-task", response_model=StudioTaskResponse, operation_id="nova_submit_research_task")
async def nova_submit_research_task(request: CreateTaskRequest, background: BackgroundTasks):
    task = service.create_task(request)
    run_id = f"run_{uuid4().hex[:16]}"
    background.add_task(service.run_task, task, run_id, "production")
    return StudioTaskResponse(task_id=task.task_id, run_id=run_id, status="queued")


@router.get("/runs/{run_id}", operation_id="nova_get_run_status")
async def nova_get_run_status(run_id: str):
    run = service.repository.get_run(run_id)
    return run.model_dump(mode="json") if run else {"run_id": run_id, "status": "queued"}


@router.get("/runs/{run_id}/report", operation_id="nova_get_research_report")
async def nova_get_research_report(run_id: str):
    try:
        return service.artifact(run_id, "report.json")
    except FileNotFoundError:
        raise HTTPException(status_code=404, detail="report not ready") from None


@router.get("/evolution/summary", operation_id="nova_get_evolution_summary")
async def nova_get_evolution_summary():
    return service.evolution_summary()

