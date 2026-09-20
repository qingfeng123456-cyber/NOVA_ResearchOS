from __future__ import annotations

from typing import Any
from uuid import uuid4

from nova.agents.base import AgentContext, NovaAgent
from nova.schemas import AuditFinding
from nova.schemas.task import TaskKind


class ReviewerAgent(NovaAgent):
    role = "reviewer"

    async def run(self, context: AgentContext, node_id: str) -> dict[str, Any]:
        state = context.blackboard.snapshot()
        findings: list[AuditFinding] = []
        if context.profile.task_kind == TaskKind.LIT_AUDIT:
            evidence = {
                span.evidence_id: span
                for paper in state.papers.values()
                for span in paper.passages
            }
            targets = {
                item["claim_id"]: item
                for item in context.task.materials.get("target_claims", [])
            }
            for claim in state.claims.values():
                available_contradictions = [
                    evidence_id
                    for evidence_id in targets.get(claim.claim_id, {}).get("evidence_ids", [])
                    if evidence_id in evidence
                    and evidence[evidence_id].relation == "contradicts"
                ]
                if available_contradictions and not claim.contradicting_evidence:
                    verified: list[str] = []
                    for evidence_id in available_contradictions:
                        span = evidence[evidence_id]
                        check = context.call_tool(
                            self.role,
                            "verify_passage",
                            {
                                "claim": claim.text,
                                "passage": span.text,
                                "annotated_relation": span.relation,
                            },
                        )
                        if check["relation"] == "contradicts":
                            verified.append(evidence_id)
                    if not verified:
                        continue
                    claim.contradicting_evidence = sorted(set(claim.contradicting_evidence + verified))
                    claim.status = "qualified"
                    findings.append(
                        AuditFinding(
                            finding_id=f"review_{uuid4().hex[:12]}",
                            code="claim_scope_challenge",
                            severity="high",
                            target_id=claim.claim_id,
                            message="Reviewer verified and incorporated an omitted contradiction; claim scope was qualified.",
                            evidence_ids=verified,
                            veto=False,
                            resolved=True,
                        )
                    )
        else:
            for hypothesis in state.hypotheses.values():
                if not hypothesis.novelty_risk or not hypothesis.evidence_ids:
                    findings.append(
                        AuditFinding(
                            finding_id=f"review_{uuid4().hex[:12]}",
                            code="novelty_grounding_missing",
                            severity="high",
                            target_id=hypothesis.hypothesis_id,
                            message="Novelty cannot be claimed without functional-equivalent risk and evidence.",
                            evidence_ids=hypothesis.evidence_ids,
                            veto=True,
                        )
                    )

        def mutate(updated):
            updated.claims = state.claims
            updated.audit_findings.extend(findings)

        context.blackboard.update(state.version, mutate)
        context.message(
            self.role,
            "evidence_auditor",
            "challenge" if findings else "audit",
            {"summary": f"Reviewer raised {len(findings)} scope/novelty/validity challenges"},
            [node_id],
        )
        for finding in findings:
            context.events.append(
                context.run_id,
                "audit_challenge",
                agent=self.role,
                node_id=node_id,
                payload=finding.model_dump(mode="json"),
            )
        return {"challenges": len(findings)}
