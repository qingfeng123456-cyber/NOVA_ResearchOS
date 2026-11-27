# Project Demonstration Script (7 minutes)

Weijun Xia is the primary contributor to NOVA ResearchOS and led its design, core implementation, and evaluation. It was originally prepared with a competition in mind, but was not entered; this is a local project demonstration, not a record of competition participation or an award.

## Before presenting

```powershell
python main.py doctor
python -m pytest -q
python main.py perf --repeat 3
python main.py serve
```

Open `http://127.0.0.1:8000`, verify the production badge and keep `runtime/experiments/final_compare/report.md` available.

## 0:00-0:40 - Product statement

“NOVA is a prototype for auditable research workflows, with passage-level evidence, execution replay, and validation-gated policy updates. Its present evaluation uses deterministic teaching-synthetic fixtures; live-model and public-corpus performance has not been established.”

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

Click Baseline vs Evolved. Recorded synthetic test result: mean score 0.8656 to 0.9900 on nine frozen cases, with 7/2/0 wins/ties/losses. These small templated fixtures do not establish statistical generalization. Mention that several ablations, including no-Auditor and no-dynamic-team, tie on this deterministic set; the observed gain primarily concerns prompt/tool behavior. The performance report separates 3.605 s cold SDK import from 155 ms warm fixture missions, with no live-model request.

## 6:30-7:00 - openJiuwen truth statement

Show `doctor --sdk --team`. Explain that the recorded local verification passed openJiuwen 0.1.18 signatures, BaseAgent/Runner execution and the Director → Scout → Auditor TeamRuntime P2P probe. The research benchmark remains a teaching-synthetic fixture; the domain-agent reasoning path does not yet invoke the live-model adapter. Studio-compatible endpoints expose the same NOVA HTTP contract; deployment in an external Studio instance remains untested.
