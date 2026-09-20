from __future__ import annotations

from nova.schemas import EvidenceEdge, EvidenceGraph, EvidenceNode, ResearchBlackboard


def build_evidence_graph(state: ResearchBlackboard) -> EvidenceGraph:
    nodes: dict[str, EvidenceNode] = {}
    edges: list[EvidenceEdge] = []
    evidence = {span.evidence_id: span for paper in state.papers.values() for span in paper.passages}
    referenced_evidence = {
        evidence_id
        for claim in state.claims.values()
        for evidence_id in (
            claim.supporting_evidence
            + claim.contradicting_evidence
            + claim.insufficient_evidence
        )
    }
    referenced_evidence.update(
        evidence_id
        for hypothesis in state.hypotheses.values()
        for evidence_id in hypothesis.evidence_ids
    )
    for paper in state.papers.values():
        nodes[paper.paper_id] = EvidenceNode(
            node_id=paper.paper_id,
            node_type="paper",
            label=paper.title,
            status="synthetic" if paper.synthetic else "source",
            metadata={
                "year": paper.year,
                "source": paper.source,
                "source_url": paper.source_url,
                "synthetic": paper.synthetic,
            },
        )
    for evidence_id in sorted(referenced_evidence):
        span = evidence.get(evidence_id)
        if span is None or span.paper_id not in nodes:
            continue
        passage_node_id = f"passage:{evidence_id}"
        nodes[passage_node_id] = EvidenceNode(
            node_id=passage_node_id,
            node_type="passage",
            label=span.text,
            status="synthetic" if span.synthetic else "source",
            metadata={
                "evidence_id": evidence_id,
                "paper_id": span.paper_id,
                "passage_id": span.passage_id,
                "locator": span.locator,
                "source_url": span.source_url,
                "synthetic": span.synthetic,
                "span_confidence": span.confidence,
            },
        )
        edges.append(
            EvidenceEdge(
                edge_id=f"contains:{span.paper_id}:{evidence_id}",
                source=span.paper_id,
                target=passage_node_id,
                relation="contains",
                provenance={
                    "paper_id": span.paper_id,
                    "passage_id": span.passage_id,
                    "evidence_id": evidence_id,
                    "locator": span.locator,
                    "synthetic": span.synthetic,
                },
            )
        )
    for claim in state.claims.values():
        nodes[claim.claim_id] = EvidenceNode(
            node_id=claim.claim_id,
            node_type="claim",
            label=claim.text,
            status=claim.status,
            metadata={"scope": claim.scope, "confidence": claim.confidence},
        )
        for relation, ids in (
            ("supports", claim.supporting_evidence),
            ("contradicts", claim.contradicting_evidence),
            ("insufficient", claim.insufficient_evidence),
        ):
            for evidence_id in ids:
                span = evidence.get(evidence_id)
                if span is None or f"passage:{evidence_id}" not in nodes:
                    continue
                edges.append(
                    EvidenceEdge(
                        edge_id=f"edge_{evidence_id}_{claim.claim_id}_{relation}",
                        source=f"passage:{evidence_id}",
                        target=claim.claim_id,
                        relation=relation,
                        provenance={
                            "paper_id": span.paper_id,
                            "passage_id": span.passage_id,
                            "evidence_id": span.evidence_id,
                            "locator": span.locator,
                            "passage": span.text,
                            "created_by": claim.source_agent,
                            "verified_by": claim.verified_by,
                        },
                        confidence=span.confidence,
                        verified=claim.verified_by is not None,
                    )
                )
    for hypothesis in state.hypotheses.values():
        nodes[hypothesis.hypothesis_id] = EvidenceNode(
            node_id=hypothesis.hypothesis_id,
            node_type="hypothesis",
            label=hypothesis.text,
            status=hypothesis.status,
            metadata={
                "gap": hypothesis.research_gap,
                "novelty_risk": hypothesis.novelty_risk,
                "falsification": hypothesis.falsification_criterion,
                "minimal_experiment": hypothesis.minimal_experiment,
            },
        )
        linked_claims = [claim for claim in state.claims.values() if set(claim.supporting_evidence) & set(hypothesis.evidence_ids)]
        for claim in linked_claims:
            edges.append(
                EvidenceEdge(
                    edge_id=f"edge_{claim.claim_id}_{hypothesis.hypothesis_id}_motivates",
                    source=claim.claim_id,
                    target=hypothesis.hypothesis_id,
                    relation="motivates",
                    provenance={"evidence_ids": hypothesis.evidence_ids, "created_by": "hypothesis"},
                    verified=hypothesis.status == "qualified",
                )
            )
    for finding in state.experiment_findings:
        nodes[finding.finding_id] = EvidenceNode(
            node_id=finding.finding_id,
            node_type="finding",
            label=finding.issue_code,
            status=finding.severity,
            metadata={
                "description": finding.description,
                "recommendation": finding.recommendation,
                "evidence": finding.evidence,
                "affected_claims": finding.affected_claims,
                "numeric_details": finding.numeric_details,
            },
        )
        for claim_id in finding.affected_claims:
            if claim_id in nodes and nodes[claim_id].node_type == "claim":
                edges.append(
                    EvidenceEdge(
                        edge_id=f"affects:{finding.finding_id}:{claim_id}",
                        source=finding.finding_id,
                        target=claim_id,
                        relation="affects",
                        provenance={"finding_id": finding.finding_id, "claim_id": claim_id},
                    )
                )
    return EvidenceGraph(run_id=state.run_id, nodes=list(nodes.values()), edges=edges)
