from __future__ import annotations

import hashlib
import os
import time
from datetime import UTC, datetime
from pathlib import Path
from typing import Any
from uuid import uuid4

from nova.agents.base import AgentContext
from nova.agents.registry import build_agents
from nova.evaluation.exp_doctor_eval import evaluate_exp_doctor
from nova.evaluation.idea_forge_eval import evaluate_idea_forge
from nova.evaluation.lit_audit_eval import evaluate_lit_audit
from nova.evolution.skill_store import SkillStore
from nova.jiuwen.compatibility import JiuwenUnavailable
from nova.orchestration.adaptive_collaboration import ReviewStrategy, assess_review
from nova.orchestration.blackboard import Blackboard
from nova.orchestration.budget import BudgetLedger
from nova.orchestration.planner import create_plan
from nova.orchestration.scheduler import Scheduler
from nova.orchestration.task_profiler import profile_task
from nova.orchestration.team_policy import TeamPolicy
from nova.research.evidence_graph import build_evidence_graph
from nova.research.report_builder import report_to_markdown
from nova.schemas import EvaluationResult, PolicyVersion, ResearchBlackboard, ResearchReport, RunManifest, TaskSpec
from nova.settings import settings
from nova.storage import Database, EventStore, NovaRepository
from nova.storage.artifact_store import ArtifactStore
from nova.tools.registry import build_default_registry


class RunEngine:
    def __init__(
        self,
        database: Database | None = None,
        runs_dir: Path | None = None,
        team_policy: TeamPolicy | None = None,
    ) -> None:
        settings.ensure_runtime()
        self.repository = NovaRepository(database or Database())
        self.runs_dir = runs_dir or settings.runtime_dir / "runs"
        self.events = EventStore(self.repository, self.runs_dir)
        self.artifacts = ArtifactStore(self.runs_dir)
        self.team_policy = team_policy
        self.tools = build_default_registry()

    async def run(
        self,
        task: TaskSpec,
        *,
        mode: str = "fixture",
        policy_version: str = "v0",
        split: str = "demo",
        case_id: str = "demo",
        gold: dict[str, Any] | None = None,
        team_template_override: str | None = None,
        run_id: str | None = None,
        disabled_capabilities: set[str] | None = None,
        load_experience: bool = True,
        collaboration_strategy: ReviewStrategy | str = "auto",
        collaboration_threshold: float = 0.6,
    ) -> dict[str, Any]:
        if task.namespace.startswith("benchmark") and "gold" in task.materials:
            raise PermissionError("benchmark answers must never enter Agent task materials")
        if mode == "live":
            from nova.jiuwen.agent_adapter import assert_live_available

            assert_live_available()
        started = time.perf_counter()
        profile = profile_task(task)
        behavior_policy_version = policy_version
        if policy_version.startswith("v") and policy_version[1:].isdigit():
            policy_file = settings.runtime_dir / "policies" / f"{policy_version}.json"
            if policy_file.exists():
                policy_record = PolicyVersion.model_validate_json(policy_file.read_text(encoding="utf-8"))
                if policy_record.status == "promoted" and policy_record.change_type == "collaboration":
                    behavior_policy_version = policy_record.parent_version or "v0"
                    if collaboration_strategy == "auto" and policy_record.patch.get("scope") == profile.task_kind.value:
                        collaboration_strategy = policy_record.patch["strategy"]
                        collaboration_threshold = float(policy_record.patch["threshold"])
        if collaboration_strategy == "auto":
            collaboration_strategy = "static"
        if collaboration_strategy not in {"static", "risk", "always", "never"}:
            raise ValueError("unknown collaboration strategy")
        if not 0 <= collaboration_threshold <= 1:
            raise ValueError("collaboration threshold must be in [0, 1]")
        if collaboration_strategy != "static" and profile.task_kind.value != "lit_audit":
            raise ValueError("within-mission review escalation currently supports LitAudit only")
        policy_path = settings.runtime_dir / "policies" / "team_policy.json"
        if self.team_policy is not None:
            active_team_policy = self.team_policy
        elif behavior_policy_version not in {"baseline", "v0", "s0", "S0"} and policy_path.exists():
            loaded_team_policy = TeamPolicy.load(policy_path)
            active_team_policy = (
                loaded_team_policy
                if behavior_policy_version in loaded_team_policy.state.compatible_policy_versions
                else TeamPolicy()
            )
        else:
            active_team_policy = TeamPolicy()
        if team_template_override:
            if team_template_override not in active_team_policy.templates:
                raise ValueError(f"unknown team override: {team_template_override}")
            team_template = team_template_override
            team_roles = list(active_team_policy.templates[team_template])
            team_reason = f"controlled benchmark assignment to {team_template}"
        else:
            team_template, selected_roles, team_reason = active_team_policy.select_team(
                profile, frozen=split == "test"
            )
            team_roles = list(selected_roles)
        if collaboration_strategy != "static":
            if team_template_override and team_template_override != "lite_lit":
                raise ValueError("adaptive review requires the lite_lit initial team")
            team_template = "lite_lit"
            team_roles = list(active_team_policy.templates[team_template])
            team_reason = "within-mission policy starts with a minimal team and evaluates evidence risk after search"
        skills = (
            SkillStore().promoted_for(profile.task_bucket)
            if load_experience and behavior_policy_version not in {"baseline", "v0", "s0", "S0"}
            else ()
        )
        task = task.model_copy(deep=True)
        task.task_kind = profile.task_kind
        task.materials["selected_team_roles"] = team_roles
        task.materials["loaded_skill_ids"] = [skill.skill_id for skill in skills]
        self.repository.create_task(task)
        run_id = run_id or f"run_{uuid4().hex[:16]}"
        data_hash = hashlib.sha256(task.model_dump_json().encode("utf-8")).hexdigest()
        manifest = RunManifest(
            run_id=run_id,
            task_id=task.task_id,
            task_kind=profile.task_kind,
            mode=mode,
            status="running",
            policy_version=policy_version,
            team_template=team_template,
            team_roles=team_roles,
            team_policy_version=active_team_policy.state.version,
            collaboration_strategy=collaboration_strategy,
            collaboration_threshold=collaboration_threshold,
            skill_versions=[f"{skill.skill_id}:v{skill.version}" for skill in skills],
            data_hash=data_hash,
            model_provider=settings.provider if mode == "live" else "deterministic_fixture",
            model_name=settings.model if mode == "live" else "fixture-v1",
        )
        self.repository.create_run(manifest)
        run_dir = self.artifacts.run_dir(run_id)
        dag = create_plan(profile, team_roles, adaptive_review=collaboration_strategy != "static")
        blackboard = Blackboard(
            ResearchBlackboard(
                task_id=task.task_id,
                run_id=run_id,
                objective=task.objective,
                plan_nodes=list(dag.nodes.values()),
            )
        )
        agents = build_agents(team_roles)
        sdk_agents: dict[str, Any] = {}
        sdk_version: str | None = None
        if os.getenv("NOVA_USE_JIUWEN_SDK", "auto").lower() != "off":
            try:
                from nova.jiuwen.agent_adapter import build_domain_agent_adapter
                from nova.jiuwen.compatibility import require_sdk

                sdk_agents = {
                    role: build_domain_agent_adapter(agent)
                    for role, agent in agents.items()
                }
                sdk_version = require_sdk()["version"]
            except (JiuwenUnavailable, ImportError, ModuleNotFoundError):
                # SDK absence is an allowed offline mode. Exact diagnostics are
                # exposed by the doctor command; domain execution remains usable.
                sdk_agents = {}
                sdk_version = None
        manifest.sdk_version = sdk_version
        self.repository.update_run(manifest)
        context = AgentContext(
            task=task,
            profile=profile,
            blackboard=blackboard,
            repository=self.repository,
            events=self.events,
            tools=self.tools,
            run_id=run_id,
            run_dir=run_dir,
            mode=mode,
            policy_version=behavior_policy_version,
            skills=skills,
        )
        budget_limit = {"low": 6.0, "medium": 12.0, "high": 24.0}[task.budget_class.value]
        ledger = BudgetLedger(budget_limit)
        self.events.append(
            run_id,
            "run_started",
            agent=team_roles[0],
            payload={
                "task_kind": profile.task_kind.value,
                "task_bucket": profile.task_bucket,
                "team_template": team_template,
                "team_reason": team_reason,
                "mode": mode,
                "policy_version": policy_version,
                "team_policy_version": active_team_policy.state.version,
                "collaboration_strategy": collaboration_strategy,
                "collaboration_threshold": collaboration_threshold,
                "skill_versions": manifest.skill_versions,
            },
        )
        for skill in skills:
            self.events.append(
                run_id,
                "skill_loaded",
                agent="director",
                payload={
                    "skill_id": skill.skill_id,
                    "version": skill.version,
                    "scope": skill.scope,
                    "steps": skill.steps,
                },
            )
        for role in team_roles:
            self.events.append(run_id, "agent_joined", agent=role, payload={"team_template": team_template})

        async def handle(node) -> None:
            if disabled_capabilities and node.owner_capability in disabled_capabilities:
                self.events.append(
                    run_id,
                    "node_skipped",
                    agent=node.owner_capability,
                    node_id=node.node_id,
                    payload={"reason": "controlled ablation"},
                )
                return
            if node.node_id == "review" and collaboration_strategy != "static":
                decision = assess_review(
                    blackboard.snapshot(),
                    task,
                    strategy=collaboration_strategy,
                    threshold=collaboration_threshold,
                    remaining_budget=ledger.remaining,
                    reviewer_cost=node.cost_budget,
                )
                self.events.append(
                    run_id,
                    "collaboration_decision",
                    agent="director",
                    node_id=node.node_id,
                    payload=decision.model_dump(mode="json"),
                )
                snapshot = blackboard.snapshot()
                blackboard.update(
                    snapshot.version,
                    lambda state: state.notes.__setitem__(
                        "collaboration_decision", decision.model_dump(mode="json")
                    ),
                )
                if not decision.activate:
                    self.events.append(
                        run_id,
                        "node_skipped",
                        agent="reviewer",
                        node_id=node.node_id,
                        payload={"reason": decision.reason, "risk_score": decision.risk_score},
                    )
                    return
                agents.update(build_agents(["reviewer"]))
                if sdk_agents:
                    from nova.jiuwen.agent_adapter import build_domain_agent_adapter

                    sdk_agents["reviewer"] = build_domain_agent_adapter(agents["reviewer"])
                team_roles.append("reviewer")
                task.materials["selected_team_roles"] = list(team_roles)
                manifest.team_roles = list(team_roles)
                self.repository.update_run(manifest)
                self.events.append(
                    run_id,
                    "agent_joined",
                    agent="reviewer",
                    payload={"team_template": team_template, "reason": decision.reason},
                )
            acting_role = node.owner_capability
            if acting_role not in agents and "research_generalist" in agents:
                acting_role = "research_generalist"
            if acting_role not in agents and "single_agent" in agents:
                acting_role = "single_agent"
            if acting_role not in agents:
                raise RuntimeError(f"team {team_template} lacks required role {node.owner_capability}")
            ledger.charge(node.cost_budget)
            self.events.append(
                run_id,
                "node_started",
                agent=acting_role,
                node_id=node.node_id,
                payload={"title": node.title, "dependencies": node.dependencies},
            )
            try:
                if acting_role in sdk_agents:
                    from nova.jiuwen.runner_adapter import run_agent

                    result = await run_agent(
                        sdk_agents[acting_role],
                        {"context": context, "node_id": node.node_id},
                        session=f"{run_id}:{acting_role}",
                    )
                else:
                    result = await agents[acting_role].run(context, node.node_id)
            except Exception as exc:
                self.events.append(
                    run_id,
                    "node_failed",
                    agent=acting_role,
                    node_id=node.node_id,
                    payload={"error_type": type(exc).__name__, "message": str(exc)},
                )
                raise
            self.events.append(
                run_id,
                "node_completed",
                agent=acting_role,
                node_id=node.node_id,
                payload={"result_summary": {key: value for key, value in result.items() if isinstance(value, (str, int, float, bool))}},
            )

        try:
            await Scheduler().run(dag, handle)
            state = blackboard.snapshot()
            report = ResearchReport.model_validate(state.notes["report"])
            graph = build_evidence_graph(state)
            evaluation = self._evaluate(
                report,
                gold if gold is not None else task.materials.get("gold"),
                split=split,
                policy_version=policy_version,
                case_id=case_id,
                cost_units=ledger.spent + context.tool_cost_units + 0.15 * len(team_roles),
                latency_ms=(time.perf_counter() - started) * 1000,
            )
            manifest.status = "completed"
            manifest.finished_at = datetime.now(UTC)
            manifest.cost_units = ledger.spent + context.tool_cost_units + 0.15 * len(team_roles)
            manifest.latency_ms = round((time.perf_counter() - started) * 1000, 3)
            self.repository.replace_claims(run_id, report.claims)
            if evaluation:
                self.repository.add_evaluation(evaluation)
            artifact_values = {
                "manifest.json": manifest,
                "blackboard.json": state,
                "evidence_graph.json": graph,
                "report.json": report,
            }
            for name, value in artifact_values.items():
                path, digest = self.artifacts.write_json(run_id, name, value)
                self.repository.add_artifact(
                    run_id, f"{run_id}:{name.removesuffix('.json')}", name, str(path), digest
                )
            report_path, report_hash = self.artifacts.write_text(run_id, "report.md", report_to_markdown(report))
            self.repository.add_artifact(run_id, f"{run_id}:report_md", "report", str(report_path), report_hash)
            if evaluation:
                self.artifacts.write_json(run_id, "evaluation.json", evaluation)
            for role in reversed(team_roles):
                self.events.append(run_id, "agent_left", agent=role, payload={"status": "completed"})
            self.events.append(
                run_id,
                "run_completed",
                agent=team_roles[0],
                payload={
                    "primary_score": evaluation.primary_score if evaluation else None,
                    "cost_units": manifest.cost_units,
                    "latency_ms": manifest.latency_ms,
                },
            )
            self.repository.update_run(manifest)
            return {
                "manifest": manifest,
                "report": report,
                "graph": graph,
                "evaluation": evaluation,
                "events": self.repository.list_events(run_id),
            }
        except Exception:
            manifest.status = "failed"
            manifest.finished_at = datetime.now(UTC)
            manifest.cost_units = ledger.spent
            manifest.latency_ms = round((time.perf_counter() - started) * 1000, 3)
            self.repository.update_run(manifest)
            self.artifacts.write_json(run_id, "manifest.json", manifest)
            raise

    @staticmethod
    def _evaluate(
        report: ResearchReport,
        gold: dict | None,
        *,
        split: str,
        policy_version: str,
        case_id: str,
        cost_units: float,
        latency_ms: float,
    ) -> EvaluationResult | None:
        if not gold:
            return None
        kwargs = {
            "split": split,
            "policy_version": policy_version,
            "case_id": case_id,
            "cost_units": cost_units,
            "latency_ms": latency_ms,
        }
        if report.task_kind.value == "lit_audit":
            return evaluate_lit_audit(report, gold, **kwargs)
        if report.task_kind.value == "exp_doctor":
            return evaluate_exp_doctor(report, gold, **kwargs)
        return evaluate_idea_forge(report, gold, **kwargs)
