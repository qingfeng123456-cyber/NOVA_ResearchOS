# NOVA ResearchOS Implementation Status

Last updated: 2026-09-20

Public-status note (2026-11-27): this is an [open-source project with Weijun Xia as its primary contributor](PROJECT_OVERVIEW.md), with a [Zenodo manuscript preprint](https://doi.org/10.5281/zenodo.22875314). It was not entered in a competition. The dated environment and verification checklist below describes the original development environment; `NOT_RUN_NO_REPOSITORY` and specification-preservation notes are historical, not the current public repository's Git status. New publication-preparation checks are recorded separately in [TEST_REPORT.md](TEST_REPORT.md).

PASS means the code exists, runs, is tested, and is connected to its upstream
and downstream components. NOT_RUN and BLOCKED always include a reason.

## Environment baseline

- Project root: this directory; all three original specification files are preserved.
- Git: NOT_RUN_NO_REPOSITORY. No .git directory existed, so no user code was overwritten.
- Runtime: project-local Python 3.11.15 virtual environment created from E:\miniconda\envs\MEDICAL.
- openJiuwen: PASS, official openjiuwen 0.1.18 installed in the project-local environment.
- SDK contract: PASS. BaseAgent, AgentCard, BaseTeam, TeamRuntime, Runner, Model and their actual signatures are recorded in runtime/sdk_probe.json.
- SDK team transport: PASS. Director → Literature Scout → Evidence Auditor completed through openJiuwen TeamRuntime P2P without a model call.
- Model inference: NOT_RUN_NO_CREDENTIALS. No supported API key is configured; no fixture score is presented as a live-model score.
- FastAPI/Uvicorn: PASS. Server, REST, WebSocket replay and browser UI were exercised.

## P0 → P10 checklist

- [x] P0 Environment and SDK doctor — PASS. Machine-readable Python, dependency, credential, module-path and signature report.
- [x] P1 Schemas, SQLite and event store — PASS. Strict Pydantic contracts, twelve tables, JSONL artifacts and restart recovery tests.
- [x] P2 Tools and external evaluators — PASS. Whitelisted corpus, passage, experiment-file and statistics tools; three frozen evaluators are separate from Agents.
- [x] P3 Vertical research loop — PASS. Input → profile → plan → team → Agent/tool → audit → report → trace → replay is complete.
- [x] P4 openJiuwen path — PASS for SDK Agent/Runner and TeamRuntime transport. Live model invocation is separately NOT_RUN_NO_CREDENTIALS.
- [x] P5 Dynamic LitAudit, ExpDoctor and IdeaForge — PASS. Teams contain 4, 5 and 7 roles in the verified demonstrations.
- [x] P6 Restricted evolution lifecycle — PASS. Failure attribution, candidate generation, dev testing, independent validation, gate, promote, reject and rollback are executable.
- [x] P7 Skill and team evolution — PASS. A Skill requires six independent successful traces and is loaded into matching future runs; cost-sensitive Thompson candidates learn controlled team arms, are independently gated against their immediate parent and freeze on test.
- [x] P8 Research Mission Control — PASS. REST/WebSocket contract tests plus visual browser verification of dynamic team/DAG/events/evidence/report.
- [x] P9 S0–S4 and ablations — PASS. Frozen synthetic test experiments, paired bootstrap comparison, CSV/SVG/Markdown reports and run manifests were regenerated.
- [x] P10 Packaging and Studio contracts — PASS for Docker, export bundle, Skill source and stable OpenAPI operation IDs. Deployment into an external Agent Studio instance is NOT_RUN_EXTERNAL_SERVICE.

## Verified scientific results

The following are teaching-synthetic fixture results, not real-model results:

- Production test benchmark: 9 cases, primary score 0.990, severe errors 0.
- Baseline versus production: mean paired delta +0.1244; bootstrap 95% interval [0.0578, 0.1995]; win/tie/loss 7/2/0.
- S0/S1/S2: score 0.8656 with 7 severe errors.
- S3/S4: score 0.9900 with 0 severe errors.
- Removing contradiction-first prompt/tool behavior returns to 0.8656 and 7 severe errors.
- The no-Auditor deterministic ablation tied S4 on score; this negative ablation result is retained rather than hidden.
- Performance: cold first mission 3605.365 ms including SDK import; warm mean 155.024 ms, warm p95 191.184 ms and 6.451 sequential missions/s over eight warm end-to-end samples.
- Team candidate v10 was rejected because its score delta against parent v9 was 0.0000; no rejected team policy is loaded into production.

## 2026-09-20 research innovation extension

- PASS: post-search evidence-risk review escalation executes a real Reviewer only when triggered, checks budget, repairs a claim through the whitelisted passage verifier, persists decision and role-join events, updates team/report, and replays in the web UI.
- PASS: collaboration-study mines train failures, selects threshold candidates on dev, applies the unchanged gate, uses validation only if dev passes, and cannot read test. Unit tests exercise both promotion and rejection paths with controlled evaluation records.
- OBSERVED_NEGATIVE_RESULT: production parent v9 had 0 relevant failures on 6 teaching-synthetic training cases and generated no candidate. The historical v0 candidate improved synthetic dev score 0.70→1.00 but failed cost and latency gates, so it was rejected at dev. Production remains v9.
- NOT_RUN_PUBLIC_DATA: no SciFact/SciFact-Open/Evidence Inference experiment has been imported or evaluated.
- NOT_RUN_LIVE_MODEL: the domain-Agent reasoning path still does not invoke `model_adapter.invoke_model`; no live-model performance claim is supported. See `docs/RESEARCH_INNOVATION.md`.

## 2026-09-20 Mission Control UI repair

- PASS: Team Orbit panel and orbit geometry adjusted; a live replay verified every Agent label stays inside its panel.
- PASS: Agent Console now sizes its event stream within the panel and scrolls the final event fully into view.
- PASS: versioned CSS/JS URLs prevent stale browser assets from preserving the old clipped layout; live browser showed the corrected sizes and `MISSION · VERIFIED`.
- PASS: all 40 Python tests and edited JavaScript syntax checks after the repair.
- PASS: Team Orbit now retains a visible completed state after normal `agent_left`, shows real directed `agent_message` paths, counts broadcasts separately, and marks Reviewer challenges. Console status switches to COMPLETE instead of remaining LIVE. Live LitAudit, risk-triggered Reviewer, IdeaForge and ExpDoctor replays verified the mappings; 3 Node state tests pass.
- PASS: Evidence Galaxy now uses a truthful paper → exact passage → Claim chain, explicit relation and source-status legend, visible claim qualification and teaching-synthetic labels, interactive provenance details, safe text rendering, and a responsive claim-centred layout. Old persisted graphs are expanded only from recorded passage provenance. Findings without actual Claim IDs remain unlinked. All three mission replays, 40 Python tests and 5 Node frontend tests pass.

## Remaining external checks

- NOT_RUN_NO_CREDENTIALS: live LLM calls and live-model benchmark.
- NOT_RUN_EXTERNAL_SERVICE: import/deploy inside a separately installed openJiuwen Agent Studio or JiuwenSwarm service.
- NOT_RUN_NO_DOCKER_CLI: the Dockerfile/Compose configuration exists, but this host has no Docker executable for an image build.
- NOT_RUN_NO_REPOSITORY: commit/tag/clean-worktree checks.

## Implemented architecture

CLI/Web/Studio API → RunEngine → TaskProfiler → TeamPolicy → Research DAG →
openJiuwen BaseAgent/Runner adapters → whitelisted Tools → versioned Blackboard
and EventStore → Auditor → structured Synthesis → frozen Evaluator → Failure
Attribution → restricted Candidate → dev/validation Gate → Version/Skill/Team
policy store.
