from __future__ import annotations

from typing import Any

from nova.agents.base import AgentContext, NovaAgent
from nova.agents.data_analyst import DataAnalystAgent
from nova.agents.director import ResearchDirectorAgent
from nova.agents.evidence_auditor import EvidenceAuditorAgent
from nova.agents.experiment_architect import ExperimentArchitectAgent
from nova.agents.hypothesis import HypothesisAgent
from nova.agents.literature_scout import LiteratureScoutAgent
from nova.agents.reviewer import ReviewerAgent
from nova.agents.synthesis import SynthesisAgent


CAPABILITY_BY_NODE = {
    "profile": ResearchDirectorAgent,
    "search": LiteratureScoutAgent,
    "analyze": DataAnalystAgent,
    "rerun": ExperimentArchitectAgent,
    "hypotheses": HypothesisAgent,
    "experiments": ExperimentArchitectAgent,
    "review": ReviewerAgent,
    "audit": EvidenceAuditorAgent,
    "synthesis": SynthesisAgent,
}


class ResearchGeneralistAgent(NovaAgent):
    """One Agent identity executing several deterministic capability modules."""

    role = "research_generalist"

    async def run(self, context: AgentContext, node_id: str) -> dict[str, Any]:
        implementation = CAPABILITY_BY_NODE[node_id]()
        implementation.role = self.role
        return await implementation.run(context, node_id)


class SingleResearchAgent(ResearchGeneralistAgent):
    role = "single_agent"

