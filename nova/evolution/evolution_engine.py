from __future__ import annotations

import json
from pathlib import Path

from nova.datasets.split import DatasetStore
from nova.evaluation.benchmark_runner import BenchmarkRunner, summarize
from nova.evolution.attribution import summarize_attribution
from nova.evolution.candidate_runner import CandidateRunner
from nova.evolution.failure_miner import mine_failures
from nova.evolution.prompt_optimizer import propose_prompt_patch, render_prompt_patch
from nova.evolution.promotion_gate import promotion_gate
from nova.evolution.tool_policy_optimizer import propose_tool_policy_patch
from nova.evolution.team_policy_optimizer import learn_team_policy
from nova.evolution.skill_distiller import distill_skill
from nova.evolution.version_store import VersionStore
from nova.orchestration.task_profiler import profile_task
from nova.schemas import PolicyVersion
from nova.settings import settings
from nova.storage import Database, NovaRepository


TASK_BUCKETS = {
    "lit_audit": "lit_audit_conflict",
    "exp_doctor": "exp_doctor_bundle",
    "idea_forge": "idea_forge_grounded",
}


class EvolutionEngine:
    def __init__(self, version_store: VersionStore | None = None) -> None:
        self.versions = version_store or VersionStore()
        self.benchmark = BenchmarkRunner(DatasetStore())
        self.candidates = CandidateRunner(self.benchmark)
        self.repository = NovaRepository(Database())

    def run_epoch(self, epoch: int = 1) -> dict:
        train = self.benchmark.run("train", "v0", evolution_context=True)
        failures = []
        for result in train:
            failures.extend(mine_failures(result, TASK_BUCKETS[result.task_kind]))
        for failure in failures:
            self.repository.add_failure(failure)
        attribution = summarize_attribution(failures)

        baseline_dev = self.candidates.replay("dev", "v0")
        prompt_patch = propose_prompt_patch(failures)
        rejected_version = self.versions.next_version()
        rejected_candidate = PolicyVersion(
            version=rejected_version,
            parent_version=self.versions.production_version(),
            status="candidate",
            change_type="prompt",
            change_summary="Prompt-only novelty/citation wording candidate",
            patch=prompt_patch.model_dump(mode="json") if prompt_patch else {},
            source_failure_ids=prompt_patch.source_failure_ids if prompt_patch else [],
        )
        if prompt_patch:
            before, after = render_prompt_patch(prompt_patch)
            rejected_candidate.patch["dry_run_changed"] = before != after
        unchanged_dev = self.candidates.replay("dev", "v0")
        rejected_candidate.gate = promotion_gate(baseline_dev, unchanged_dev)
        rejected_candidate.dev_metrics = {
            "baseline_score": summarize(baseline_dev)["primary_score"],
            "candidate_score": summarize(unchanged_dev)["primary_score"],
        }
        self.versions.save(rejected_candidate)
        self.repository.save_policy(rejected_candidate)
        self.versions.reject(rejected_version)

        tool_patch = propose_tool_policy_patch(failures)
        candidate_version = self.versions.next_version()
        evolved_dev = self.candidates.replay("dev", candidate_version)
        dev_gate = promotion_gate(baseline_dev, evolved_dev)
        candidate = PolicyVersion(
            version=candidate_version,
            parent_version=self.versions.production_version(),
            status="candidate",
            change_type="tool_policy",
            change_summary="Contradiction-first evidence and configuration-activation verification",
            patch={
                "runtime_policy": "contradiction_first",
                "primary_patch": tool_patch.model_dump(mode="json") if tool_patch else {},
                "workflow": [
                    "normalize_claim",
                    "search_supporting_evidence",
                    "search_contradictory_evidence",
                    "verify_exact_passage",
                    "synthesize_claim",
                ],
            },
            source_failure_ids=tool_patch.source_failure_ids if tool_patch else [],
            dev_metrics={
                "baseline_score": summarize(baseline_dev)["primary_score"],
                "candidate_score": summarize(evolved_dev)["primary_score"],
                "gate_passed": float(dev_gate.passed),
            },
        )
        self.versions.save(candidate)
        self.repository.save_policy(candidate)
        if not dev_gate.passed:
            candidate.gate = dev_gate
            self.versions.save(candidate)
            self.versions.reject(candidate_version)
            outcome = "REJECT_DEV"
        else:
            baseline_validation = self.candidates.replay("validation", "v0")
            evolved_validation = self.candidates.replay("validation", candidate_version)
            candidate.gate = promotion_gate(baseline_validation, evolved_validation)
            candidate.validation_metrics = {
                "baseline_score": summarize(baseline_validation)["primary_score"],
                "candidate_score": summarize(evolved_validation)["primary_score"],
            }
            self.versions.save(candidate)
            self.repository.save_policy(candidate)
            if candidate.gate.passed:
                self.versions.promote(candidate_version)
                outcome = "PROMOTE"
            else:
                self.versions.reject(candidate_version)
                outcome = "REJECT_VALIDATION"
        skill_summary = None
        team_summary = None
        if outcome == "PROMOTE":
            skill_summary, team_summary = self._evolve_skill_and_team(
                candidate_version, evolved_validation
            )
        summary = {
            "epoch": epoch,
            "training_runs": len(train),
            "failure_attribution": attribution,
            "rejected_candidate": rejected_version,
            "candidate": candidate_version,
            "outcome": outcome,
            "production": self.versions.production_version(),
            "gate": candidate.gate.model_dump(mode="json") if candidate.gate else None,
            "skill": skill_summary,
            "team_policy": team_summary,
        }
        output = settings.runtime_dir / "evolution"
        output.mkdir(parents=True, exist_ok=True)
        (output / f"epoch_{epoch}.json").write_text(json.dumps(summary, ensure_ascii=False, indent=2), encoding="utf-8")
        return summary

    def _evolve_skill_and_team(self, candidate_version: str, parent_validation: list) -> tuple[dict | None, dict]:
        evolved_train = self.benchmark.run(
            "train", candidate_version, evolution_context=True, task_kind="lit_audit"
        )
        skill = distill_skill(
            [
                {
                    "run_id": item.run_id,
                    "task_bucket": "lit_audit_conflict",
                }
                for item in evolved_train
                if item.primary_score >= 0.85
            ]
        )
        lite = self.benchmark.run(
            "train",
            candidate_version,
            evolution_context=True,
            task_kind="lit_audit",
            team_template_override="lite_lit",
        )
        deep = self.benchmark.run(
            "train",
            candidate_version,
            evolution_context=True,
            task_kind="lit_audit",
            team_template_override="deep_lit",
        )
        team_version = f"team-{self.versions.next_version()}"
        policy = learn_team_policy(
            {"lite_lit": lite, "deep_lit": deep},
            task_bucket="lit_audit_conflict",
            version=team_version,
        )
        candidate_dir = settings.runtime_dir / "policies" / "team_candidates"
        candidate_dir.mkdir(parents=True, exist_ok=True)
        policy.save(candidate_dir / f"{team_version}.json")
        for bucket, arms in policy.state.arms.items():
            for template, arm in arms.items():
                self.repository.save_team_arm(policy.state.version, bucket, template, arm)

        team_candidate_results = self.benchmark.run(
            "validation",
            candidate_version,
            evolution_context=True,
            team_policy=policy,
        )
        # A team-only child must beat its immediate validated parent. Comparing
        # again with v0 would incorrectly credit the team for the parent's tool
        # improvement and could promote a redundant, more expensive topology.
        team_gate = promotion_gate(parent_validation, team_candidate_results)
        policy_version = self.versions.next_version()
        team_candidate = PolicyVersion(
            version=policy_version,
            parent_version=candidate_version,
            status="candidate",
            change_type="team_policy",
            change_summary="Cost-sensitive Thompson policy learned from controlled team-template runs",
            patch=policy.state.model_dump(mode="json"),
            validation_metrics={
                "parent_score": summarize(parent_validation)["primary_score"],
                "candidate_score": summarize(team_candidate_results)["primary_score"],
            },
            gate=team_gate,
        )
        self.versions.save(team_candidate)
        self.repository.save_policy(team_candidate)
        if team_gate.passed:
            self.versions.promote(policy_version)
            policy.state.compatible_policy_versions = [policy_version]
            policy.state.frozen = True
            policy.save(settings.runtime_dir / "policies" / "team_policy.json")
            team_outcome = "PROMOTE"
        else:
            self.versions.reject(policy_version)
            team_outcome = "REJECT"
        skill_summary = None
        if skill:
            skill_pass_rate = sum(item.primary_score >= 0.85 for item in team_candidate_results) / len(team_candidate_results)
            skill.status = "promoted" if skill_pass_rate >= 0.83 else "rejected"
            skill.validation_history = {
                "pass_rate": skill_pass_rate,
                "mean_score": summarize(team_candidate_results)["primary_score"],
            }
            skill_dir = settings.runtime_dir / "policies" / "skills"
            skill_dir.mkdir(parents=True, exist_ok=True)
            (skill_dir / f"{skill.skill_id}_v{skill.version}.json").write_text(
                skill.model_dump_json(indent=2), encoding="utf-8"
            )
            self.repository.save_skill(skill)
            skill_summary = skill.model_dump(mode="json")
        team_summary = {
            "version": policy.state.version,
            "candidate_policy_version": policy_version,
            "outcome": team_outcome,
            "selected_after_learning": policy.select_team(
                profile_task(self.benchmark.store.load_cases("validation")[0].task)
            )[0],
            "gate": team_gate.model_dump(mode="json"),
        }
        return skill_summary, team_summary
