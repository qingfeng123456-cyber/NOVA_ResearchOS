from __future__ import annotations

from typing import Any, Literal

from pydantic import Field, model_validator

from nova.schemas.task import StrictModel


NodeType = Literal["paper", "passage", "claim", "hypothesis", "experiment", "finding"]
EdgeType = Literal["contains", "supports", "contradicts", "insufficient", "motivates", "tests", "derived_from", "affects"]


class EvidenceNode(StrictModel):
    node_id: str
    node_type: NodeType
    label: str
    status: str = ""
    metadata: dict[str, Any] = Field(default_factory=dict)


class EvidenceEdge(StrictModel):
    edge_id: str
    source: str
    target: str
    relation: EdgeType
    provenance: dict[str, Any]
    confidence: float = Field(default=1, ge=0, le=1)
    verified: bool = False

    @model_validator(mode="after")
    def provenance_must_locate_source(self) -> "EvidenceEdge":
        if self.relation in {"supports", "contradicts", "insufficient"}:
            required = {"paper_id", "passage_id", "created_by"}
            if not required.issubset(self.provenance):
                raise ValueError("evidence edges require paper_id, passage_id and created_by")
        return self


class EvidenceGraph(StrictModel):
    run_id: str
    nodes: list[EvidenceNode]
    edges: list[EvidenceEdge]

    @model_validator(mode="after")
    def endpoints_exist(self) -> "EvidenceGraph":
        node_ids = {node.node_id for node in self.nodes}
        for edge in self.edges:
            if edge.source not in node_ids or edge.target not in node_ids:
                raise ValueError(f"edge {edge.edge_id} references a missing node")
        return self
