from __future__ import annotations

from typing import Any
from uuid import uuid4

from nova.agents.base import AgentContext, NovaAgent
from nova.schemas import AuditFinding
from nova.schemas.task import TaskKind


class EvidenceAuditorAgent(NovaAgent):
    role = "evidence_auditor"

    async def run(self, context: AgentContext, node_id: str) -> dict[str, Any]:
        state = context.blackboard.snapshot()
        findings: list[AuditFinding] = []
        if context.profile.task_kind == TaskKind.LIT_AUDIT:
            evidence = {span.evidence_id: span for paper in state.papers.values() for span in paper.passages}
            targets = {item["claim_id"]: item for item in context.task.materials.get("target_claims", [])}
            for claim in state.claims.values():
                target = targets.get(claim.claim_id, {})
                available_contradictions = [
                    item for item in target.get("evidence_ids", []) if item in evidence and evidence[item].relation == "contradicts"
                ]
                if available_contradictions and not claim.contradicting_evidence:
                    findings.append(
                        AuditFinding(
                            finding_id=f"audit_{uuid4().hex[:12]}",
                            code="contradiction_missed",
                            severity="high",
                            target_id=claim.claim_id,
                            message="A material contradiction was omitted; the conclusion must be qualified.",
                            evidence_ids=available_contradictions,
                        )
                    )
                    claim.status = "qualified"
                claim.verified_by = self.role
        elif context.profile.task_kind == TaskKind.EXP_DOCTOR:
            raw_codes = {item["code"] for item in state.notes.get("raw_experiment_issues", [])}
            reported_codes = {item.issue_code for item in state.experiment_findings}
            for code in sorted(raw_codes - reported_codes):
                findings.append(
                    AuditFinding(
                        finding_id=f"audit_{uuid4().hex[:12]}",
                        code="diagnostic_omission",
                        severity="critical" if code == "ablation_no_effect" else "high",
                        target_id=code,
                        message=f"Experiment diagnosis omitted {code}; affected claims cannot be retained.",
                        evidence_ids=["experiment_bundle"],
                        veto=True,
                    )
                )
        else:
            for hypothesis in state.hypotheses.values():
                if not hypothesis.evidence_ids:
                    hypothesis.status = "rejected"
                else:
                    hypothesis.status = "qualified"

        def mutate(updated):
            updated.claims = state.claims
            updated.hypotheses = state.hypotheses
            updated.audit_findings.extend(findings)
            updated.final_status = "audited"

        context.blackboard.update(state.version, mutate)
        context.message(
            self.role,
            "synthesis",
            "challenge" if findings else "audit",
            {"summary": f"Independent audit emitted {len(findings)} new findings"},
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
        return {"findings": len(findings)}

