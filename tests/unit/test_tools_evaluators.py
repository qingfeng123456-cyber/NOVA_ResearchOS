from __future__ import annotations

import json

import pytest

from nova.evaluation.exp_doctor_eval import evaluate_exp_doctor
from nova.evaluation.idea_forge_eval import evaluate_idea_forge
from nova.evaluation.lit_audit_eval import evaluate_lit_audit
from nova.schemas import (
    ClaimRecord,
    EvidenceSpan,
    ExperimentFinding,
    HypothesisRecord,
    PaperCard,
    ResearchReport,
)
from nova.schemas.task import TaskKind
from nova.tools.corpus_search import LocalCorpusProvider
from nova.tools.csv_stats import bootstrap_ci, group_mean_std, paired_delta
from nova.tools.experiment_reader import diagnose_bundle, read_experiment_bundle
from nova.tools.registry import ToolRegistry
from nova.tools.safe_python import run_registered


def test_tool_registry_rejects_non_whitelisted_actions():
    registry = ToolRegistry()
    registry.register("add", lambda a, b: a + b)
    assert registry.invoke("add", {"a": 2, "b": 3})["result"] == 5
    with pytest.raises(PermissionError):
        registry.invoke("shell", {"command": "whoami"})
    with pytest.raises(PermissionError):
        run_registered("eval", {"code": "1+1"})


def test_search_and_statistics_are_deterministic():
    paper = PaperCard(
        paper_id="p1",
        title="Hierarchical credit allocation",
        source="teaching fixture",
        synthetic=True,
        passages=[
            EvidenceSpan(
                evidence_id="p1:s1",
                paper_id="p1",
                passage_id="s1",
                text="Hierarchical credit improves coarse token accuracy.",
                relation="supports",
                confidence=1,
                locator="abstract:1",
                synthetic=True,
            )
        ],
    )
    hits = LocalCorpusProvider().search("hierarchical credit", [paper])
    assert hits[0].passage_id == "s1"
    assert paired_delta([0.7, 0.8], [0.8, 0.9])["mean_delta"] == pytest.approx(0.1)
    grouped = group_mean_std(
        [{"model": "A", "f1": 0.7}, {"model": "A", "f1": 0.9}], "model", "f1"
    )
    assert grouped["A"]["mean"] == pytest.approx(0.8)
    assert bootstrap_ci([0.1, 0.2, 0.3], samples=200)["mean"] == pytest.approx(0.2)


def test_experiment_bundle_is_read_and_diagnosed(tmp_path):
    bundle = tmp_path / "bundle"
    bundle.mkdir()
    (bundle / "metrics.csv").write_text(
        "model,seed,split_seed,f1\nA,1,1,0.8\nB,1,2,0.82\n", encoding="utf-8"
    )
    (bundle / "config.yaml").write_text("selection_split: test\n", encoding="utf-8")
    (bundle / "experiment_manifest.json").write_text(
        json.dumps({"run_type": "ablation"}), encoding="utf-8"
    )
    (bundle / "run.log").write_text("ablation_enabled=false", encoding="utf-8")
    loaded = read_experiment_bundle(str(bundle), str(tmp_path))
    codes = {item["code"] for item in diagnose_bundle(loaded)}
    assert {"split_inconsistency", "test_leakage", "insufficient_seeds", "ablation_no_effect"}.issubset(codes)
    with pytest.raises(PermissionError):
        read_experiment_bundle(str(bundle), str(tmp_path / "elsewhere"))


def _base_report(task_kind: TaskKind) -> ResearchReport:
    return ResearchReport(
        run_id="r1",
        task_id="t1",
        task_kind=task_kind,
        title="Fixture",
        summary="Deterministic fixture",
        team_roles=["director", "auditor", "synthesis"],
    )


def test_three_external_evaluators_score_known_fixtures():
    lit = _base_report(TaskKind.LIT_AUDIT)
    lit.claims = [
        ClaimRecord(
            claim_id="c1",
            text="Scoped claim",
            scope="fixture",
            status="qualified",
            supporting_evidence=["p1:s1"],
            contradicting_evidence=["p2:s1"],
            confidence=0.7,
            source_agent="scout",
            verified_by="auditor",
        )
    ]
    lit_result = evaluate_lit_audit(
        lit,
        {
            "claim_labels": {"c1": "qualified"},
            "valid_evidence_ids": ["p1:s1", "p2:s1"],
            "contradicting_evidence_ids": ["p2:s1"],
        },
    )
    assert lit_result.primary_score == 1

    exp = _base_report(TaskKind.EXP_DOCTOR)
    exp.experiment_findings = [
        ExperimentFinding(
            finding_id="f1",
            issue_code="test_leakage",
            severity="critical",
            description="test used for selection",
            recommendation="select on validation",
        )
    ]
    exp.required_followups = ["rerun with validation selection"]
    exp_result = evaluate_exp_doctor(
        exp, {"issue_codes": ["test_leakage"], "severe_issue_codes": ["test_leakage"]}
    )
    assert exp_result.metrics["issue_micro_f1"] == 1
    assert exp_result.primary_score == 1

    idea = _base_report(TaskKind.IDEA_FORGE)
    idea.hypotheses = [
        HypothesisRecord(
            hypothesis_id=f"h{i}",
            text="A falsifiable proposal",
            prior_work=["p1"],
            research_gap="gap",
            novelty_risk="functional equivalent may exist",
            falsification_criterion="no change",
            minimal_experiment="controlled ablation",
            expected_observation="metric increases",
            failure_condition="confidence interval includes zero",
            evidence_ids=["p1:s1"],
        )
        for i in range(3)
    ]
    idea_result = evaluate_idea_forge(idea, {"constraints": {"hypothesis_count": 3}})
    assert idea_result.primary_score == 1

