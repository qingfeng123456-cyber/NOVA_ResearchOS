from __future__ import annotations

from nova.schemas import ResearchReport


def report_to_markdown(report: ResearchReport) -> str:
    sections = [f"# {report.title}", "", report.summary, "", "## Trustworthy conclusions", ""]
    sections.extend(f"- {item}" for item in report.trustworthy_conclusions or ["No unconditional conclusion passed audit."])
    sections.extend(["", "## Claims", ""])
    sections.extend(
        f"- **{claim.status.upper()}** {claim.text} (confidence {claim.confidence:.2f})"
        for claim in report.claims
    )
    sections.extend(["", "## Experiment findings", ""])
    sections.extend(
        f"- **{finding.severity.upper()}** `{finding.issue_code}` — {finding.description} {finding.recommendation}"
        for finding in report.experiment_findings
    )
    sections.extend(["", "## Hypotheses", ""])
    sections.extend(
        f"- **{item.hypothesis_id}** {item.text}\n  - Gap: {item.research_gap}\n  - Novelty risk: {item.novelty_risk}\n  - Falsification: {item.falsification_criterion}\n  - Minimal experiment: {item.minimal_experiment}"
        for item in report.hypotheses
    )
    sections.extend(["", "## Required follow-ups", ""])
    sections.extend(f"- {item}" for item in report.required_followups or ["Human review before scientific use."])
    sections.extend(["", f"> {report.disclaimer}", ""])
    return "\n".join(sections)

