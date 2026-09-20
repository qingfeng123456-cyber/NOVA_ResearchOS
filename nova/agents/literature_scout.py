from __future__ import annotations

from typing import Any

from nova.agents.base import AgentContext, NovaAgent
from nova.schemas import ClaimRecord, PaperCard


class LiteratureScoutAgent(NovaAgent):
    role = "literature_scout"

    async def run(self, context: AgentContext, node_id: str) -> dict[str, Any]:
        papers = [PaperCard.model_validate(item) for item in context.task.materials.get("papers", [])]
        targets = context.task.materials.get("target_claims", [])
        evidence_by_id = {
            span.evidence_id: span for paper in papers for span in paper.passages
        }
        claims: dict[str, ClaimRecord] = {}
        contradiction_skill = context.has_skill("contradiction_first_literature_review")
        use_contradiction_first = context.evolved or contradiction_skill
        for target in targets:
            query = target["text"]
            context.call_tool(
                self.role,
                "search_corpus",
                {"query": query, "papers": [paper.model_dump(mode="json") for paper in papers], "top_k": 5},
            )
            available = [evidence_by_id[item] for item in target.get("evidence_ids", []) if item in evidence_by_id]
            support = [item.evidence_id for item in available if item.relation == "supports"]
            contradict = [
                item.evidence_id for item in available if item.relation == "contradicts"
            ] if use_contradiction_first else []
            insufficient = [item.evidence_id for item in available if item.relation == "insufficient"]
            for item in available:
                if use_contradiction_first:
                    context.call_tool(
                        self.role,
                        "verify_passage",
                        {"claim": query, "passage": item.text, "annotated_relation": item.relation},
                    )
            status = "qualified" if contradict else ("verified" if support else "unverified")
            claims[target["claim_id"]] = ClaimRecord(
                claim_id=target["claim_id"],
                text=query,
                scope=target.get("scope", "unspecified"),
                status=status,
                supporting_evidence=support,
                contradicting_evidence=contradict,
                insufficient_evidence=insufficient,
                confidence=0.72 if support else 0.25,
                source_agent=self.role,
            )

        def mutate(state):
            state.papers.update({paper.paper_id: paper for paper in papers})
            state.claims.update(claims)

        snapshot = context.blackboard.snapshot()
        context.blackboard.update(snapshot.version, mutate)
        roles = context.task.materials.get("selected_team_roles", [])
        recipient = "hypothesis" if context.profile.needs_hypothesis and "hypothesis" in roles else (
            self.role if context.profile.needs_hypothesis else "evidence_auditor"
        )
        context.message(
            self.role,
            recipient,
            "evidence",
            {"summary": f"Mapped {len(claims)} claims across {len(papers)} paper cards"},
            [node_id],
        )
        return {
            "claims": len(claims),
            "papers": len(papers),
            "experience_applied": contradiction_skill,
        }
