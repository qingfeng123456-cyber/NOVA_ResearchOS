from __future__ import annotations

import json
import random
from pathlib import Path

import yaml

from nova.schemas import TaskProfile, TeamPolicyState
from nova.schemas.evolution import TeamArmState
from nova.schemas.task import TaskKind
from nova.settings import PROJECT_ROOT


class TeamPolicy:
    def __init__(self, state: TeamPolicyState | None = None, seed: int = 20260913) -> None:
        self.state = state or TeamPolicyState(version="team-v0")
        self.rng = random.Random(seed)
        config = yaml.safe_load((PROJECT_ROOT / "config" / "teams.yaml").read_text(encoding="utf-8"))
        self.templates: dict[str, list[str]] = {
            name: value["roles"] for name, value in config["team_templates"].items()
        }

    def candidates(self, profile: TaskProfile) -> list[str]:
        if profile.task_kind == TaskKind.LIT_AUDIT:
            return ["lite_lit", "deep_lit"] if profile.needs_hypothesis or profile.risk_level >= 2 else ["lite_lit"]
        if profile.task_kind == TaskKind.EXP_DOCTOR:
            return ["experiment", "full_research"] if profile.risk_level >= 3 else ["experiment"]
        return ["idea_team", "full_research"]

    def select_team(self, profile: TaskProfile, frozen: bool = True) -> tuple[str, list[str], str]:
        candidates = self.candidates(profile)
        if self.state.version == "team-v0" or profile.task_bucket not in self.state.arms:
            selected = candidates[0]
            reason = f"baseline rule maps {profile.task_bucket} to {selected}"
            return selected, self.templates[selected], reason
        utilities: dict[str, float] = {}
        for template in candidates:
            arm = self.state.arms.get(profile.task_bucket, {}).get(template, TeamArmState())
            sampled_success = self.rng.betavariate(arm.success_count + 1, arm.failure_count + 1)
            normalized_cost = min(arm.mean_cost / 10, 1)
            normalized_latency = min(arm.mean_latency / 10000, 1)
            utilities[template] = sampled_success - 0.15 * normalized_cost - 0.10 * normalized_latency
        selected = max(utilities, key=utilities.get)
        reason = f"cost-sensitive Thompson sample selected {selected}: {utilities[selected]:.4f}"
        return selected, self.templates[selected], reason

    def update(
        self,
        task_bucket: str,
        template: str,
        *,
        success: bool,
        score: float,
        cost: float,
        latency: float,
        split: str,
    ) -> None:
        if self.state.frozen or split == "test":
            raise PermissionError("team policy updates are forbidden while frozen or on test")
        bucket = self.state.arms.setdefault(task_bucket, {})
        arm = bucket.setdefault(template, TeamArmState())
        count = arm.success_count + arm.failure_count
        arm.success_count += int(success)
        arm.failure_count += int(not success)
        arm.mean_score = (arm.mean_score * count + score) / (count + 1)
        arm.mean_cost = (arm.mean_cost * count + cost) / (count + 1)
        arm.mean_latency = (arm.mean_latency * count + latency) / (count + 1)

    def save(self, path: Path) -> None:
        path.parent.mkdir(parents=True, exist_ok=True)
        path.write_text(self.state.model_dump_json(indent=2), encoding="utf-8")

    @classmethod
    def load(cls, path: Path, seed: int = 20260913) -> "TeamPolicy":
        return cls(TeamPolicyState.model_validate_json(path.read_text(encoding="utf-8")), seed=seed)
