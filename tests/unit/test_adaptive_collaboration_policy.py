from nova.cli.run import load_demo_task
from nova.orchestration.adaptive_collaboration import assess_review
from nova.schemas import ClaimRecord, PaperCard, ResearchBlackboard


def test_risk_decision_ignores_gold_and_obeys_budget():
    task, _ = load_demo_task("lit")
    state = ResearchBlackboard(
        task_id=task.task_id,
        run_id="risk_test",
        objective=task.objective,
        papers={paper["paper_id"]: PaperCard.model_validate(paper) for paper in task.materials["papers"]},
        claims={
            "c01": ClaimRecord(
                claim_id="c01",
                text=task.materials["target_claims"][0]["text"],
                scope="test",
                status="verified",
                supporting_evidence=["p01:s1"],
                confidence=0.72,
                source_agent="literature_scout",
            )
        },
    )
    original = assess_review(state, task, strategy="risk", threshold=0.6, remaining_budget=5, reviewer_cost=1)
    task.materials["gold"] = {"claim_labels": {"c01": "rejected"}, "secret": "poison"}
    poisoned = assess_review(state, task, strategy="risk", threshold=0.6, remaining_budget=5, reviewer_cost=1)
    assert original == poisoned
    assert original.activate is True
    constrained = assess_review(state, task, strategy="risk", threshold=0.6, remaining_budget=0, reviewer_cost=1)
    assert constrained.activate is False
    assert constrained.budget_sufficient is False
