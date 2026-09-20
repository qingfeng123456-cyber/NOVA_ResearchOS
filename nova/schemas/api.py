from __future__ import annotations

from typing import Literal

from pydantic import Field

from nova.schemas.task import BudgetClass, StrictModel, TaskKind


class CreateTaskRequest(StrictModel):
    query: str = Field(min_length=3)
    task_kind: TaskKind = TaskKind.AUTO
    material_refs: list[str] = Field(default_factory=list)
    budget: BudgetClass = BudgetClass.MEDIUM


class CreateTaskResponse(StrictModel):
    task_id: str
    status: Literal["created"] = "created"


class DemoTaskRequest(StrictModel):
    query: str | None = Field(default=None, min_length=3)
    collaboration: Literal["auto", "static", "risk", "always", "never"] = "auto"


class StudioTaskResponse(StrictModel):
    task_id: str
    run_id: str
    status: Literal["queued", "running"]
