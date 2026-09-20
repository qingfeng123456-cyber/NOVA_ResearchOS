from __future__ import annotations

from collections import defaultdict

from nova.schemas import SkillVersion

MIN_INDEPENDENT_SUCCESSFUL_TRACES = 6


def distill_skill(successful_runs: list[dict]) -> SkillVersion | None:
    grouped: dict[str, list[dict]] = defaultdict(list)
    for run in successful_runs:
        grouped[run["task_bucket"]].append(run)
    eligible = [
        (bucket, runs)
        for bucket, runs in grouped.items()
        if len({run["run_id"] for run in runs}) >= MIN_INDEPENDENT_SUCCESSFUL_TRACES
    ]
    if not eligible:
        return None
    bucket, runs = max(eligible, key=lambda item: len(item[1]))
    if bucket.startswith("lit_audit"):
        return SkillVersion(
            skill_id="contradiction_first_literature_review",
            version=1,
            scope=bucket,
            triggers=["multiple sources address the same scoped claim", "conflicting metric or population"],
            steps=[
                "normalize claim scope",
                "retrieve supporting evidence",
                "retrieve contradictory evidence",
                "verify exact passages",
                "compare dataset, population and metric",
                "assign qualified confidence",
            ],
            anti_patterns=["majority vote by paper count", "abstract wording as causal proof"],
            source_run_ids=sorted({run["run_id"] for run in runs}),
        )
    return None
