from __future__ import annotations

from nova.agents.base import NovaAgent
from nova.agents.data_analyst import DataAnalystAgent
from nova.agents.director import ResearchDirectorAgent
from nova.agents.evidence_auditor import EvidenceAuditorAgent
from nova.agents.experiment_architect import ExperimentArchitectAgent
from nova.agents.hypothesis import HypothesisAgent
from nova.agents.generalist import ResearchGeneralistAgent, SingleResearchAgent
from nova.agents.literature_scout import LiteratureScoutAgent
from nova.agents.reviewer import ReviewerAgent
from nova.agents.synthesis import SynthesisAgent


AGENT_TYPES: dict[str, type[NovaAgent]] = {
    "single_agent": SingleResearchAgent,
    "research_generalist": ResearchGeneralistAgent,
    "director": ResearchDirectorAgent,
    "literature_scout": LiteratureScoutAgent,
    "hypothesis": HypothesisAgent,
    "experiment_architect": ExperimentArchitectAgent,
    "data_analyst": DataAnalystAgent,
    "reviewer": ReviewerAgent,
    "evidence_auditor": EvidenceAuditorAgent,
    "synthesis": SynthesisAgent,
}


def build_agents(roles: list[str]) -> dict[str, NovaAgent]:
    unknown = set(roles) - set(AGENT_TYPES)
    if unknown:
        raise KeyError(f"unknown agent roles: {sorted(unknown)}")
    return {role: AGENT_TYPES[role]() for role in roles}
