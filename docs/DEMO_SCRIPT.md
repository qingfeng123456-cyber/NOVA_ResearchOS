# Competition Demo Script (7 minutes)

## Before presenting

```powershell
python main.py doctor
python -m pytest -q
python main.py perf --repeat 3
python main.py serve
```

Open `http://127.0.0.1:8000`, verify the production badge and keep `runtime/experiments/final_compare/report.md` available.

## 0:00-0:40 - Product statement

“NOVA is not a fixed research-answer pipeline. It is an evidence-constrained AI research team that changes its workflow and team selection only when independent validation says the change is safe.”

## 0:40-2:10 - LitAudit

Choose LitAudit and Production, launch the built-in reproducible mission. Point out that Agent nodes come from `agent_joined` events. Click the red challenge and the support/contradict edges in Evidence Galaxy. Show exact synthetic passage, locator, creator and verifier.

Switch to Baseline v0 and rerun. The baseline omits the contradiction, the Auditor qualifies the claim, and contradiction recall falls. Do not describe the synthetic card as a real paper.

## 2:10-3:20 - ExpDoctor

Launch ExpDoctor. Explain five detected issues: test-set selection, mismatched split seeds, one reported seed, metric mismatch and an ablation flag disabled by the log. The system proposes reruns; it does not claim to have trained a model.

## 3:20-4:20 - IdeaForge

Launch IdeaForge. The seven-role team adds Hypothesis, Architect and Reviewer. Open a hypothesis and read Prior Work -> Gap -> Novelty Risk -> Falsification -> Minimal Experiment. Candidates are recommendations, not validated discoveries.

## 4:20-5:30 - Evolution tree

Click the rejected prompt-only candidate: no score gain, so it cannot publish. Click promoted tool policy v9: show delta, severe errors, cost/latency ratios and gate. Six training successes produced a runtime-loadable Skill. Then click team candidate v10: it was rejected because it added no score over its immediate parent—NOVA does not publish redundant topology just to claim evolution.

## 5:30-6:30 - Frozen comparison

Click Baseline vs Evolved. Current synthetic test result: +0.1244 mean delta, bootstrap 95% CI [0.0578, 0.1995], 7/2/0 wins/ties/losses. Mention that the no-Auditor ablation ties on this deterministic set; NOVA preserves that negative result. The performance report separates 3.605 s cold SDK import from 155 ms warm missions.

## 6:30-7:00 - openJiuwen truth statement

Show `doctor --sdk --team`. Explain that openJiuwen 0.1.18 signatures, BaseAgent/Runner execution and the Director → Scout → Auditor TeamRuntime P2P probe pass. The research benchmark remains a teaching-synthetic fixture, and model inference is honestly `NOT_RUN_NO_CREDENTIALS`. Studio invokes the same NOVA HTTP contract instead of duplicating research logic.
