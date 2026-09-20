from __future__ import annotations

from nova.schemas import TaskProfile, TaskSpec
from nova.schemas.task import TaskKind


def profile_task(task: TaskSpec) -> TaskProfile:
    kind = task.task_kind
    text = task.objective.lower()
    if kind == TaskKind.AUTO:
        if any(token in text for token in ("metrics", "experiment", "实验", "seed", "baseline")):
            kind = TaskKind.EXP_DOCTOR
        elif any(token in text for token in ("idea", "hypothesis", "创新", "假设", "方案")):
            kind = TaskKind.IDEA_FORGE
        else:
            kind = TaskKind.LIT_AUDIT
    material_count = len(task.material_refs) + len(task.materials.get("papers", []))
    if kind == TaskKind.LIT_AUDIT:
        conflict = bool(task.constraints.get("find_contradictions", True))
        return TaskProfile(
            task_kind=kind,
            task_bucket="lit_audit_conflict" if conflict else "lit_audit_simple",
            needs_literature=True,
            needs_hypothesis=bool(task.constraints.get("include_hypotheses", False)),
            risk_level=2 if conflict else 1,
            material_count=material_count,
            budget_class=task.budget_class,
        )
    if kind == TaskKind.EXP_DOCTOR:
        return TaskProfile(
            task_kind=kind,
            task_bucket="exp_doctor_bundle",
            needs_statistics=True,
            needs_experiment=True,
            risk_level=3,
            material_count=material_count,
            budget_class=task.budget_class,
        )
    return TaskProfile(
        task_kind=kind,
        task_bucket="idea_forge_grounded",
        needs_literature=True,
        needs_hypothesis=True,
        needs_experiment=True,
        risk_level=2,
        material_count=material_count,
        budget_class=task.budget_class,
    )

