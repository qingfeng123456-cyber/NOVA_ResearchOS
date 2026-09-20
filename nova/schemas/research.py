from __future__ import annotations

from typing import Any, Literal

from pydantic import Field, model_validator

from nova.schemas.task import PlanNode, StrictModel, TaskKind


EvidenceRelation = Literal["supports", "contradicts", "insufficient"]
ClaimStatus = Literal["unverified", "verified", "qualified", "rejected"]


class EvidenceSpan(StrictModel):
    evidence_id: str
    paper_id: str
    passage_id: str
    text: str = Field(min_length=1)
    relation: EvidenceRelation
    confidence: float = Field(ge=0, le=1)
    locator: str
    source_url: str | None = None
    synthetic: bool = False


class PaperCard(StrictModel):
    paper_id: str
    title: str
    year: int | None = Field(default=None, ge=1800, le=2200)
    abstract: str = ""
    source: str
    source_url: str | None = None
    synthetic: bool = False
    passages: list[EvidenceSpan] = Field(default_factory=list)


class ClaimRecord(StrictModel):
    claim_id: str
    text: str = Field(min_length=1)
    scope: str
    status: ClaimStatus = "unverified"
    supporting_evidence: list[str] = Field(default_factory=list)
    contradicting_evidence: list[str] = Field(default_factory=list)
    insufficient_evidence: list[str] = Field(default_factory=list)
    confidence: float = Field(default=0, ge=0, le=1)
    source_agent: str
    verified_by: str | None = None

    @model_validator(mode="after")
    def verified_requires_provenance(self) -> "ClaimRecord":
        if self.status in {"verified", "qualified"} and not (
            self.supporting_evidence or self.contradicting_evidence
        ):
            raise ValueError("verified/qualified claims require evidence provenance")
        return self


class HypothesisRecord(StrictModel):
    hypothesis_id: str
    text: str
    prior_work: list[str]
    research_gap: str
    novelty_risk: str
    falsification_criterion: str
    minimal_experiment: str
    expected_observation: str
    failure_condition: str
    evidence_ids: list[str] = Field(default_factory=list)
    status: Literal["proposed", "qualified", "rejected"] = "proposed"


class ExperimentFinding(StrictModel):
    finding_id: str
    issue_code: str
    severity: Literal["info", "low", "medium", "high", "critical"]
    description: str
    evidence: list[str] = Field(default_factory=list)
    affected_claims: list[str] = Field(default_factory=list)
    recommendation: str
    numeric_details: dict[str, float] = Field(default_factory=dict)


class AuditFinding(StrictModel):
    finding_id: str
    code: str
    severity: Literal["info", "low", "medium", "high", "critical"]
    target_id: str
    message: str
    evidence_ids: list[str] = Field(default_factory=list)
    veto: bool = False
    resolved: bool = False


class ArtifactRef(StrictModel):
    artifact_id: str
    kind: str
    path: str
    sha256: str


class ResearchBlackboard(StrictModel):
    task_id: str
    run_id: str
    objective: str
    version: int = Field(default=0, ge=0)
    plan_nodes: list[PlanNode] = Field(default_factory=list)
    papers: dict[str, PaperCard] = Field(default_factory=dict)
    claims: dict[str, ClaimRecord] = Field(default_factory=dict)
    hypotheses: dict[str, HypothesisRecord] = Field(default_factory=dict)
    experiment_findings: list[ExperimentFinding] = Field(default_factory=list)
    audit_findings: list[AuditFinding] = Field(default_factory=list)
    artifacts: list[ArtifactRef] = Field(default_factory=list)
    notes: dict[str, Any] = Field(default_factory=dict)
    final_status: Literal["working", "audited", "completed", "failed"] = "working"


class ResearchReport(StrictModel):
    run_id: str
    task_id: str
    task_kind: TaskKind
    title: str
    summary: str
    team_roles: list[str]
    claims: list[ClaimRecord] = Field(default_factory=list)
    hypotheses: list[HypothesisRecord] = Field(default_factory=list)
    experiment_findings: list[ExperimentFinding] = Field(default_factory=list)
    audit_findings: list[AuditFinding] = Field(default_factory=list)
    trustworthy_conclusions: list[str] = Field(default_factory=list)
    withdrawn_conclusions: list[str] = Field(default_factory=list)
    required_followups: list[str] = Field(default_factory=list)
    confidence: float = Field(default=0, ge=0, le=1)
    human_review_recommended: bool = True
    disclaimer: str = "Generated research assistance; hypotheses are not verified scientific facts."

