from __future__ import annotations

from datetime import UTC, datetime
from enum import StrEnum
from typing import Any, Literal

from pydantic import BaseModel, ConfigDict, Field, model_validator


class StrictModel(BaseModel):
    model_config = ConfigDict(extra="forbid", validate_assignment=True)


class TaskKind(StrEnum):
    AUTO = "auto"
    LIT_AUDIT = "lit_audit"
    EXP_DOCTOR = "exp_doctor"
    IDEA_FORGE = "idea_forge"


class BudgetClass(StrEnum):
    LOW = "low"
    MEDIUM = "medium"
    HIGH = "high"


class TaskSpec(StrictModel):
    task_id: str = Field(min_length=3)
    objective: str = Field(min_length=3)
    task_kind: TaskKind = TaskKind.AUTO
    material_refs: list[str] = Field(default_factory=list)
    materials: dict[str, Any] = Field(default_factory=dict)
    constraints: dict[str, Any] = Field(default_factory=dict)
    budget_class: BudgetClass = BudgetClass.MEDIUM
    namespace: str = "default"
    created_at: datetime = Field(default_factory=lambda: datetime.now(UTC))


class TaskProfile(StrictModel):
    task_kind: TaskKind
    task_bucket: str
    needs_literature: bool = False
    needs_statistics: bool = False
    needs_hypothesis: bool = False
    needs_experiment: bool = False
    risk_level: int = Field(default=1, ge=0, le=3)
    material_count: int = Field(default=0, ge=0)
    budget_class: BudgetClass = BudgetClass.MEDIUM


class PlanNode(StrictModel):
    node_id: str
    title: str
    owner_capability: str
    dependencies: list[str] = Field(default_factory=list)
    expected_output_schema: str
    retry_limit: int = Field(default=1, ge=0, le=5)
    cost_budget: float = Field(default=1.0, ge=0)
    verification_required: bool = True
    status: Literal["pending", "running", "completed", "failed", "skipped"] = "pending"

    @model_validator(mode="after")
    def no_self_dependency(self) -> "PlanNode":
        if self.node_id in self.dependencies:
            raise ValueError("plan node cannot depend on itself")
        return self


class RunManifest(StrictModel):
    run_id: str
    task_id: str
    task_kind: TaskKind
    mode: Literal["fixture", "mock", "live"]
    status: Literal["queued", "running", "completed", "failed"] = "queued"
    policy_version: str = "v0"
    team_template: str
    team_roles: list[str]
    team_policy_version: str = "team-v0"
    collaboration_strategy: Literal["static", "risk", "always", "never"] = "static"
    collaboration_threshold: float = Field(default=0.6, ge=0, le=1)
    skill_versions: list[str] = Field(default_factory=list)
    seed: int = 20260913
    data_hash: str
    model_provider: str | None = None
    model_name: str | None = None
    sdk_version: str | None = None
    started_at: datetime = Field(default_factory=lambda: datetime.now(UTC))
    finished_at: datetime | None = None
    cost_units: float = Field(default=0, ge=0)
    latency_ms: float = Field(default=0, ge=0)
