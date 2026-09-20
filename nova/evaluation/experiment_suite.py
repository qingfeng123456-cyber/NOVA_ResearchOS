from __future__ import annotations

import csv
import json
from pathlib import Path

from nova.evaluation.benchmark_runner import BenchmarkRunner, summarize
from nova.evolution.version_store import VersionStore
from nova.orchestration.team_policy import TeamPolicy
from nova.schemas import EvaluationResult
from nova.settings import settings


class ExperimentSuite:
    def __init__(self) -> None:
        self.runner = BenchmarkRunner()
        self.production = VersionStore().production_version()

    def run(self, split: str = "test", output: Path | None = None) -> dict:
        destination = output or settings.runtime_dir / "experiments" / "s0_s4"
        configurations = {
            "S0_single_agent": {
                "policy_version": "v0",
                "team_template_override": "single_agent",
                "description": "One Agent identity; no independent critic and no evolution.",
            },
            "S1_fixed_four": {
                "policy_version": "v0",
                "team_template_override": "fixed_four",
                "description": "Fixed four-Agent team; no evolution.",
            },
            "S2_dynamic_no_evolution": {
                "policy_version": "v0",
                "description": "Rule-selected dynamic team; baseline workflow.",
            },
            "S3_dynamic_policy_evolution": {
                "policy_version": self.production,
                "team_policy": TeamPolicy(),
                "load_experience": False,
                "description": "Prompt/tool behavior enabled; team and Skill memory disabled.",
            },
            "S4_full_nova": {
                "policy_version": self.production,
                "description": "Validated production stack; promoted Skill loaded and rejected team candidates excluded.",
            },
        }
        ablations = {
            "without_evidence_auditor": {
                "policy_version": self.production,
                "disabled_capabilities": {"evidence_auditor"},
                "description": "Independent audit DAG node skipped; deterministic specialists remain.",
            },
            "without_contradiction_search": {
                "policy_version": "v0",
                "team_policy": TeamPolicy(),
                "description": "Contradiction-first tool ordering removed.",
            },
            "without_dynamic_team": {
                "policy_version": self.production,
                "team_template_override": "fixed_four",
                "description": "One fixed four-role topology for all task kinds.",
            },
            "without_prompt_tool_evolution": {
                "policy_version": "v0",
                "description": "Frozen baseline prompts and tool order.",
            },
            "without_skill_team_memory": {
                "policy_version": self.production,
                "team_policy": TeamPolicy(),
                "load_experience": False,
                "description": "Evolved workflow retained; learned team/skill loading disabled.",
            },
        }
        all_results: dict[str, list[EvaluationResult]] = {}
        descriptions: dict[str, str] = {}
        for name, config in {**configurations, **ablations}.items():
            descriptions[name] = config.pop("description")
            all_results[name] = self.runner.run(split, output=destination / name, **config)
        payload = {
            "experiment_protocol": "S0-S4 plus controlled ablations",
            "split": split,
            "split_hash": self.runner.store.manifest.split_hashes[split],
            "benchmark_seed": self.runner.store.manifest.seed,
            "mode": "fixture",
            "model": "fixture-v1",
            "production_policy": self.production,
            "groups": {
                name: {"description": descriptions[name], **summarize(results)}
                for name, results in all_results.items()
            },
        }
        destination.mkdir(parents=True, exist_ok=True)
        (destination / "summary.json").write_text(json.dumps(payload, ensure_ascii=False, indent=2), encoding="utf-8")
        self._write_cases(destination / "paired_cases.csv", all_results)
        self._write_svg(destination / "score_by_configuration.svg", payload)
        self._write_report(destination / "report.md", payload)
        return payload

    @staticmethod
    def _write_cases(path: Path, groups: dict[str, list[EvaluationResult]]) -> None:
        names = list(groups)
        by_group = {name: {item.case_id: item for item in results} for name, results in groups.items()}
        case_ids = sorted(set.intersection(*(set(items) for items in by_group.values())))
        with path.open("w", encoding="utf-8-sig", newline="") as stream:
            writer = csv.writer(stream)
            writer.writerow(["case_id", *names])
            for case_id in case_ids:
                writer.writerow([case_id, *(by_group[name][case_id].primary_score for name in names)])

    @staticmethod
    def _write_svg(path: Path, payload: dict) -> None:
        groups = payload["groups"]
        width, height = 1100, 90 + 58 * len(groups)
        rows = []
        for index, (name, values) in enumerate(groups.items()):
            y = 62 + index * 58
            bar = values["primary_score"] * 720
            color = "#55e6ae" if name.startswith("S4") else "#55d8ff" if name.startswith("S") else "#a879ff"
            rows.append(
                f'<text x="24" y="{y + 16}" fill="#cbd6ea" font-size="13">{name}</text>'
                f'<rect x="300" y="{y}" width="{bar:.2f}" height="24" rx="6" fill="{color}" opacity=".82"/>'
                f'<text x="{310 + bar:.2f}" y="{y + 17}" fill="#eaf1ff" font-size="12">{values["primary_score"]:.3f}</text>'
            )
        svg = (
            f'<svg xmlns="http://www.w3.org/2000/svg" width="{width}" height="{height}" viewBox="0 0 {width} {height}">'
            '<rect width="100%" height="100%" fill="#070a12"/>'
            '<text x="24" y="30" fill="#55d8ff" font-size="17">NOVA · Frozen test primary score</text>'
            + "".join(rows)
            + "</svg>"
        )
        path.write_text(svg, encoding="utf-8")

    @staticmethod
    def _write_report(path: Path, payload: dict) -> None:
        lines = [
            "# NOVA S0–S4 and Ablation Report",
            "",
            f"Split: `{payload['split']}` · hash: `{payload['split_hash']}` · seed: `{payload['benchmark_seed']}`.",
            "",
            "All values below were generated from raw fixture-mode run records. They are not live-model results.",
            "",
            "| Group | Primary score | Severe errors | Cost units | Description |",
            "|---|---:|---:|---:|---|",
        ]
        for name, values in payload["groups"].items():
            lines.append(
                f"| {name} | {values['primary_score']:.4f} | {values['severe_errors']} | {values['cost_units']:.2f} | {values['description']} |"
            )
        lines.extend(
            [
                "",
                "Interpretation must remain scoped to the teaching-synthetic benchmark. Equal ablation scores are retained rather than cosmetically altered.",
                "",
            ]
        )
        path.write_text("\n".join(lines), encoding="utf-8")
