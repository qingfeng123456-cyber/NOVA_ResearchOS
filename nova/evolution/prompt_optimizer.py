from __future__ import annotations

from nova.evolution.patch_schema import resolve_patch_target
from nova.schemas import FailureRecord, PromptPatch
from nova.settings import PROJECT_ROOT


def propose_prompt_patch(failures: list[FailureRecord]) -> PromptPatch | None:
    matching = [item for item in failures if item.failure_code == "citation_scope_mismatch"]
    if matching:
        return PromptPatch(
            patch_id="prompt-citation-scope-v1",
            target="prompts/literature_scout.md",
            operation="insert_rule",
            anchor="## Citation rules",
            content="Before returning evidence, verify the exact claim scope, population, dataset and metric against the cited passage.",
            reason="Repeated citation-scope mismatch in training tasks",
            source_failure_ids=[item.failure_id for item in matching],
        )
    matching = [item for item in failures if item.failure_code == "novelty_grounding_missing"]
    if matching:
        return PromptPatch(
            patch_id="prompt-novelty-grounding-v1",
            target="prompts/hypothesis.md",
            operation="insert_rule",
            anchor="# Hypothesis Agent",
            content="Reject a candidate unless it names prior-work evidence and a plausible functional-equivalent novelty risk.",
            reason="Repeated missing novelty grounding in training tasks",
            source_failure_ids=[item.failure_id for item in matching],
        )
    matching = [item for item in failures if item.failure_code == "proposal_constraint_violation"]
    if matching:
        return PromptPatch(
            patch_id="prompt-proposal-completeness-v1",
            target="prompts/experiment_architect.md",
            operation="insert_rule",
            anchor="# Experiment Architect",
            content="Reject incomplete proposals: evidence, novelty risk, falsification, minimal experiment, expected observation and failure condition are mandatory.",
            reason="Training cases repeatedly produced incomplete research proposals",
            source_failure_ids=[item.failure_id for item in matching],
        )
    return None


def render_prompt_patch(patch: PromptPatch) -> tuple[str, str]:
    path = resolve_patch_target(PROJECT_ROOT, patch.target)
    before = path.read_text(encoding="utf-8")
    if patch.anchor not in before:
        raise ValueError(f"patch anchor not found: {patch.anchor}")
    if patch.content in before:
        return before, before
    after = before.replace(patch.anchor, f"{patch.anchor}\n\n{patch.content}", 1)
    return before, after


def apply_prompt_patch(patch: PromptPatch) -> str:
    path = resolve_patch_target(PROJECT_ROOT, patch.target)
    before, after = render_prompt_patch(patch)
    path.write_text(after, encoding="utf-8")
    return before


def rollback_prompt_patch(patch: PromptPatch, original: str) -> None:
    resolve_patch_target(PROJECT_ROOT, patch.target).write_text(original, encoding="utf-8")
