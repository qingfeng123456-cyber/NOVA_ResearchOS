from __future__ import annotations

from datetime import UTC, datetime
from typing import Any, Literal

from pydantic import Field

from nova.schemas.task import StrictModel


class EvaluationResult(StrictModel):
    evaluation_id: str
    run_id: str
    task_kind: str
    policy_version: str
    split: Literal["train", "dev", "validation", "test", "demo"]
    primary_score: float = Field(ge=0, le=1)
    metrics: dict[str, float]
    severe_error_count: int = Field(default=0, ge=0)
    cost_units: float = Field(default=0, ge=0)
    latency_ms: float = Field(default=0, ge=0)
    evaluator_version: str = "1.0"
    case_id: str


class FailureRecord(StrictModel):
    failure_id: str
    run_id: str
    failure_code: str
    role: str
    task_bucket: str
    evidence: list[str]
    attributable_to: Literal[
        "prompt",
        "tool_ordering",
        "missing_specialist",
        "budget",
        "retrieval",
        "schema_parse",
        "model_stochasticity",
        "external_failure",
    ]
    reusable: bool = True
    split: Literal["train", "dev", "validation"] = "train"


class PromptPatch(StrictModel):
    patch_id: str
    target: str
    operation: Literal["insert_rule", "replace_block"]
    anchor: str
    content: str
    reason: str
    source_failure_ids: list[str]


class ToolPolicyPatch(StrictModel):
    patch_id: str
    task_bucket: str
    operation: Literal["insert_step", "remove_step", "set_parameter"]
    step: str
    before: str | None = None
    parameters: dict[str, Any] = Field(default_factory=dict)
    reason: str
    source_failure_ids: list[str]


class SkillVersion(StrictModel):
    skill_id: str
    version: int = Field(ge=1)
    scope: str
    triggers: list[str]
    steps: list[str]
    anti_patterns: list[str]
    source_run_ids: list[str]
    validation_history: dict[str, float] = Field(default_factory=dict)
    status: Literal["candidate", "promoted", "rejected", "rolled_back"] = "candidate"


class TeamArmState(StrictModel):
    success_count: int = Field(default=0, ge=0)
    failure_count: int = Field(default=0, ge=0)
    mean_score: float = Field(default=0, ge=0, le=1)
    mean_cost: float = Field(default=0, ge=0)
    mean_latency: float = Field(default=0, ge=0)


class TeamPolicyState(StrictModel):
    version: str
    frozen: bool = False
    compatible_policy_versions: list[str] = Field(default_factory=list)
    arms: dict[str, dict[str, TeamArmState]] = Field(default_factory=dict)


class GateDecision(StrictModel):
    passed: bool
    reasons: list[str]
    primary_score_delta: float
    severe_error_delta: float
    cost_ratio: float
    latency_ratio: float
    non_degradation_rate: float


class PolicyVersion(StrictModel):
    version: str
    parent_version: str | None
    status: Literal["baseline", "candidate", "promoted", "rejected", "rolled_back"]
    change_type: Literal["baseline", "prompt", "tool_policy", "skill", "team_policy", "collaboration"]
    change_summary: str
    patch: dict[str, Any] = Field(default_factory=dict)
    source_failure_ids: list[str] = Field(default_factory=list)
    dev_metrics: dict[str, float] = Field(default_factory=dict)
    validation_metrics: dict[str, float] = Field(default_factory=dict)
    gate: GateDecision | None = None
    created_at: datetime = Field(default_factory=lambda: datetime.now(UTC))
    published_at: datetime | None = None
