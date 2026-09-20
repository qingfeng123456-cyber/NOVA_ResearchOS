from __future__ import annotations

import pytest

import nova.evolution.prompt_optimizer as prompt_optimizer
from nova.evolution.patch_schema import validate_patch_target
from nova.evolution.promotion_gate import promotion_gate
from nova.evolution.skill_distiller import distill_skill
from nova.evolution.team_policy_optimizer import learn_team_policy
from nova.evolution.version_store import VersionStore
from nova.orchestration.task_profiler import profile_task
from nova.schemas import EvaluationResult, PolicyVersion, PromptPatch, TaskSpec


def _evaluation(case: str, score: float, severe: int = 0, cost: float = 1, latency: float = 10):
    return EvaluationResult(
        evaluation_id=f"eval_{case}_{score}",
        run_id=f"run_{case}_{score}",
        task_kind="lit_audit",
        policy_version="v0",
        split="validation",
        primary_score=score,
        metrics={"score": score},
        severe_error_count=severe,
        cost_units=cost,
        latency_ms=latency,
        case_id=case,
    )


def test_promotion_gate_accepts_improvement_and_rejects_cost_regression():
    baseline = [_evaluation("a", 0.6, severe=1), _evaluation("b", 0.7)]
    candidate = [_evaluation("a", 0.8), _evaluation("b", 0.8)]
    assert promotion_gate(baseline, candidate).passed is True
    expensive = [_evaluation("a", 0.9, cost=2), _evaluation("b", 0.9, cost=2)]
    decision = promotion_gate(baseline, expensive)
    assert decision.passed is False
    assert any("FAIL: cost_ratio" in reason for reason in decision.reasons)


def test_prompt_patch_dry_run_apply_and_rollback(tmp_path, monkeypatch):
    prompts = tmp_path / "prompts"
    prompts.mkdir()
    target = prompts / "literature_scout.md"
    target.write_text("# Scout\n\n## Citation rules\n\nOld rule.\n", encoding="utf-8")
    monkeypatch.setattr(prompt_optimizer, "PROJECT_ROOT", tmp_path)
    patch = PromptPatch(
        patch_id="p1",
        target="prompts/literature_scout.md",
        operation="insert_rule",
        anchor="## Citation rules",
        content="Verify exact scope.",
        reason="test",
        source_failure_ids=["f1"],
    )
    before, after = prompt_optimizer.render_prompt_patch(patch)
    assert "Verify exact scope." not in before and "Verify exact scope." in after
    original = prompt_optimizer.apply_prompt_patch(patch)
    assert "Verify exact scope." in target.read_text(encoding="utf-8")
    prompt_optimizer.rollback_prompt_patch(patch, original)
    assert target.read_text(encoding="utf-8") == before


def test_version_store_requires_gate_and_can_rollback(tmp_path):
    store = VersionStore(tmp_path / "policies")
    candidate = PolicyVersion(
        version="v1",
        parent_version="v0",
        status="candidate",
        change_type="tool_policy",
        change_summary="test candidate",
    )
    store.save(candidate)
    with pytest.raises(PermissionError):
        store.promote("v1")
    candidate.gate = promotion_gate([_evaluation("a", 0.5)], [_evaluation("a", 0.8)])
    store.save(candidate)
    assert store.promote("v1").status == "promoted"
    assert store.production_version() == "v1"
    assert store.rollback() == "v0"


def test_skill_needs_six_independent_successes_and_team_policy_learns():
    assert distill_skill([{"run_id": "r1", "task_bucket": "lit_audit_conflict"}]) is None
    assert distill_skill(
        [
            {"run_id": f"r{index}", "task_bucket": "lit_audit_conflict"}
            for index in range(1, 6)
        ]
    ) is None
    skill = distill_skill(
        [
            {"run_id": f"r{index}", "task_bucket": "lit_audit_conflict"}
            for index in range(1, 7)
        ]
    )
    assert skill and skill.skill_id == "contradiction_first_literature_review"
    observations = {
        "lite_lit": [_evaluation(f"l{i}", 0.7, severe=1) for i in range(6)],
        "deep_lit": [_evaluation(f"d{i}", 1.0, cost=1.1) for i in range(6)],
    }
    policy = learn_team_policy(observations, task_bucket="lit_audit_conflict", version="team-v1")
    profile = profile_task(TaskSpec(task_id="task1", objective="audit conflicting papers", task_kind="lit_audit"))
    assert policy.select_team(profile)[0] == "deep_lit"


@pytest.mark.parametrize(
    "target",
    ["nova/evaluation/lit_audit_eval.py", "data/benchmark/test/x.json", "data/benchmark/_answers/test/x.json", "config/evolution.yaml", "../escape"],
)
def test_protected_evolution_targets_are_rejected(target):
    with pytest.raises(PermissionError):
        validate_patch_target(target)
