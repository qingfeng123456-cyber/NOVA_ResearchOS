"""Failure-conditioned, validation-gated collaboration-policy study.

Only train/dev/validation are accessible here.  The frozen test split is reserved
for a separate final comparison after a policy has been promoted.
"""

from __future__ import annotations

import json
from pathlib import Path

from nova.evaluation.benchmark_runner import BenchmarkRunner, summarize
from nova.evolution.failure_miner import mine_failures
from nova.evolution.promotion_gate import promotion_gate
from nova.evolution.version_store import VersionStore
from nova.schemas import PolicyVersion
from nova.settings import settings


class CollaborationStudy:
    THRESHOLDS = (0.4, 0.6, 0.8)

    def __init__(
        self,
        runner: BenchmarkRunner | None = None,
        versions: VersionStore | None = None,
        output_root: Path | None = None,
    ) -> None:
        self.runner = runner or BenchmarkRunner()
        self.versions = versions or VersionStore()
        self.output_root = output_root or settings.runtime_dir / "experiments" / "collaboration_study"

    def run(self, *, parent: str = "production", epoch: int = 1) -> dict:
        if epoch < 1:
            raise ValueError("epoch must be positive")
        parent_version = self.versions.production_version() if parent == "production" else parent
        # The parent must exist. A rejected policy cannot be used as a research baseline.
        parent_record = self.versions.get(parent_version)
        if parent_record.status not in {"baseline", "promoted"}:
            raise ValueError("study parent must be baseline or promoted")
        root = self.output_root / f"epoch_{epoch}_{parent_version}"
        root.mkdir(parents=True, exist_ok=True)

        train = self.runner.run(
            "train", parent_version, task_kind="lit_audit", collaboration_strategy="never",
            output=root / "train_minimal",
        )
        failures = [
            failure for result in train
            for failure in mine_failures(result, "lit_audit_conflict")
            if failure.failure_code == "contradiction_missed"
        ]
        (root / "train_failures.json").write_text(
            json.dumps([item.model_dump(mode="json") for item in failures], ensure_ascii=False, indent=2),
            encoding="utf-8",
        )
        summary: dict = {
            "protocol": "failure-conditioned risk review; train -> dev -> independent validation",
            "mode": "fixture",
            "parent_version": parent_version,
            "epoch": epoch,
            "train_cases": len(train),
            "train_failure_count": len(failures),
            "source_failure_ids": [item.failure_id for item in failures],
            "threshold_candidates": list(self.THRESHOLDS) if failures else [],
            "status": "NO_CANDIDATE",
            "test_accessed": False,
        }
        if not failures:
            self._write(root, summary)
            return summary

        baseline_dev = self.runner.run(
            "dev", parent_version, task_kind="lit_audit", collaboration_strategy="auto",
            output=root / "dev_parent",
        )
        base_dev_summary = summarize(baseline_dev)
        options = []
        for threshold in self.THRESHOLDS:
            candidate_dev = self.runner.run(
                "dev", parent_version, task_kind="lit_audit", collaboration_strategy="risk",
                collaboration_threshold=threshold, output=root / f"dev_risk_{threshold:g}",
            )
            candidate_summary = summarize(candidate_dev)
            cost_ratio = candidate_summary["cost_units"] / max(base_dev_summary["cost_units"], 1e-9)
            # Fixed, predeclared development objective; never optimized on validation/test.
            utility = candidate_summary["primary_score"] - 0.05 * cost_ratio
            options.append((utility, threshold, candidate_dev, candidate_summary))
        _, selected_threshold, selected_dev, selected_summary = max(
            options, key=lambda item: (item[0], -item[1])
        )
        dev_gate = promotion_gate(baseline_dev, selected_dev)
        summary.update({
            "selected_threshold": selected_threshold,
            "dev_parent": base_dev_summary,
            "dev_candidate": selected_summary,
            "dev_gate": dev_gate.model_dump(mode="json"),
            "dev_options": [
                {"threshold": threshold, "utility": utility, **candidate_summary}
                for utility, threshold, _, candidate_summary in options
            ],
        })
        candidate_version = self.versions.next_version()
        candidate = PolicyVersion(
            version=candidate_version,
            parent_version=parent_version,
            status="candidate",
            change_type="collaboration",
            change_summary="Post-retrieval evidence-risk-triggered Reviewer activation",
            patch={"strategy": "risk", "threshold": selected_threshold, "scope": "lit_audit"},
            source_failure_ids=[item.failure_id for item in failures],
            dev_metrics={
                "parent_score": base_dev_summary["primary_score"],
                "candidate_score": selected_summary["primary_score"],
                "gate_passed": float(dev_gate.passed),
            },
        )
        self.versions.save(candidate)
        summary["candidate_version"] = candidate_version
        if not dev_gate.passed:
            candidate.gate = dev_gate
            self.versions.save(candidate)
            self.versions.reject(candidate_version)
            summary["status"] = "REJECT_DEV"
            self._write(root, summary)
            return summary

        baseline_validation = self.runner.run(
            "validation", parent_version, task_kind="lit_audit", collaboration_strategy="auto",
            output=root / "validation_parent",
        )
        candidate_validation = self.runner.run(
            "validation", parent_version, task_kind="lit_audit", collaboration_strategy="risk",
            collaboration_threshold=selected_threshold, output=root / "validation_candidate",
        )
        validation_gate = promotion_gate(baseline_validation, candidate_validation)
        candidate.gate = validation_gate
        candidate.validation_metrics = {
            "parent_score": summarize(baseline_validation)["primary_score"],
            "candidate_score": summarize(candidate_validation)["primary_score"],
        }
        self.versions.save(candidate)
        summary.update({
            "validation_parent": summarize(baseline_validation),
            "validation_candidate": summarize(candidate_validation),
            "validation_gate": validation_gate.model_dump(mode="json"),
        })
        if validation_gate.passed and parent_version == self.versions.production_version():
            self.versions.promote(candidate_version)
            summary["status"] = "PROMOTE"
        else:
            self.versions.reject(candidate_version)
            summary["status"] = (
                "REJECT_VALIDATION" if not validation_gate.passed else "REJECT_STALE_PARENT"
            )
        self._write(root, summary)
        return summary

    @staticmethod
    def _write(root: Path, summary: dict) -> None:
        (root / "study.json").write_text(
            json.dumps(summary, ensure_ascii=False, indent=2), encoding="utf-8"
        )
