from __future__ import annotations

from uuid import uuid4

from fastapi import APIRouter, BackgroundTasks, HTTPException

from nova.api.service import service
from nova.cli.run import load_demo_task
from nova.schemas.api import (
    CreateTaskRequest,
    CreateTaskResponse,
    DemoTaskRequest,
    StudioTaskResponse,
)


router = APIRouter(prefix="/api/tasks", tags=["tasks"])


@router.post("", response_model=CreateTaskResponse)
async def create_task(request: CreateTaskRequest):
    task = service.create_task(request)
    return CreateTaskResponse(task_id=task.task_id)


@router.post("/{task_id}/run", response_model=StudioTaskResponse)
async def run_task(task_id: str, background: BackgroundTasks, policy: str = "production"):
    task = service.repository.get_task(task_id)
    if task is None:
        raise HTTPException(status_code=404, detail="task not found")
    run_id = f"run_{uuid4().hex[:16]}"
    background.add_task(service.run_task, task, run_id, policy)
    return StudioTaskResponse(task_id=task_id, run_id=run_id, status="queued")


@router.post("/demo/{kind}", response_model=StudioTaskResponse)
async def run_demo(
    kind: str,
    background: BackgroundTasks,
    policy: str = "production",
    request: DemoTaskRequest | None = None,
):
    if kind not in {"lit", "experiment", "idea"}:
        raise HTTPException(status_code=400, detail="kind must be lit, experiment or idea")
    task, case_id = load_demo_task(kind)
    if request is not None and request.query:
        task.objective = request.query
    run_id = f"run_{uuid4().hex[:16]}"
    collaboration = request.collaboration if request is not None else "auto"
    if kind != "lit" and collaboration not in {"auto", "static"}:
        raise HTTPException(status_code=400, detail="review escalation is currently available for LitAudit only")
    background.add_task(service.run_demo, task, case_id, run_id, policy, collaboration)
    return StudioTaskResponse(task_id=task.task_id, run_id=run_id, status="queued")
