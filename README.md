# NOVA ResearchOS · NOVA 科研智舱

NOVA ResearchOS is an evidence-constrained, dynamically assembled, self-evolving multi-agent research system designed around openJiuwen. It supports three reproducible missions:

- **LitAudit** — claim extraction, direct/contradictory passage evidence, citation-scope audit and Claim–Evidence Graph.
- **IdeaForge** — prior work, research gap, three falsifiable hypotheses, novelty risk, minimal experiments and independent Reviewer/Auditor challenges.
- **ExpDoctor** — reads and hashes `metrics.csv`, YAML/JSON config, `run.log` and manifest; detects leakage, split mismatch, metric mismatch, seed weakness and ineffective ablation.

The project is not a generic chat UI. Team activity, messages, tool actions and audit challenges come from persisted backend events; Evidence Galaxy is rendered from the persisted evidence-graph artifact. For older artifacts that stored a passage only inside a paper-to-claim edge, the UI expands that recorded provenance into a visible passage card without inventing evidence.

## Verified environment status

Run:

```powershell
python main.py doctor --sdk
```

On the development computer, verification used a project-local Python 3.11.15 environment created from an E-drive Conda installation. That environment is **not** part of the GitHub release; a fresh clone installs dependencies from `requirements.lock`. Official `openjiuwen==0.1.18`, FastAPI and Uvicorn were installed in the verified local environment. SDK signatures and a real model-free TeamRuntime P2P chain passed; live model inference remains `NOT_RUN_NO_CREDENTIALS`. See `docs/IMPLEMENTATION_STATUS.md`.

## Quick start

Python requirement: `>=3.11,<3.14` (3.11 recommended for deployment).

```powershell
python -m venv .venv
.\.venv\Scripts\Activate.ps1
python -m pip install -r requirements.lock
python main.py doctor
python scripts/build_benchmark.py --seed 20260913
python main.py demo --task lit --mode fixture
python main.py serve
```

Open `http://127.0.0.1:8000` after the server starts.

The Team Orbit arrows represent persisted directed Agent messages, not a
decorative communication ring. Team broadcasts are counted separately, and
normally departed Agents remain visibly marked as completed.

Evidence Galaxy reads left to right as **paper → exact passage → claim**. A
neutral link means only that the paper contains the passage; green, red and
dotted gray arrows from a passage mean support, contradiction and insufficient
evidence respectively. Claim status and teaching-synthetic source labels are
visible on cards. Click a card or relation badge for exact text, locator and
provenance. Experiment findings without a recorded Claim ID stay unlinked;
the UI never guesses a relationship.

Regression checks:

```powershell
python -m pytest -q
node --test tests/frontend/team_state.test.mjs tests/frontend/evidence_galaxy.test.mjs
```

The integration boundary is validated against `openjiuwen==0.1.18`. Run `python main.py doctor --sdk --team` after installation or upgrades; a different SDK version fails closed until only `nova/jiuwen/` is reviewed and updated.

## One-command workflows

```powershell
# Environment, SDK signatures and real no-model team transport
python main.py doctor --sdk --team

# Three task demos
python main.py demo --task lit --mode fixture
python main.py demo --task experiment --mode fixture
python main.py demo --task idea --mode fixture

# All three benchmark families under one policy
python main.py benchmark --split test --policy baseline

# Baseline only
python scripts/run_baseline.py

# Candidate generation, dev selection, validation gate, Skill/team learning
python main.py evolve --epochs 1

# Experimental within-mission Reviewer escalation (LitAudit only)
python main.py demo --task lit --policy v0 --collaboration risk
python main.py collaboration-study --parent production --epoch 1
# Historical v0 ablation; rejection is expected if the cost/latency gate fails
python main.py collaboration-study --parent v0 --epoch 1

# Frozen paired final comparison and automatic report
python main.py compare --baseline v0 --candidate production --split test

# S0–S4 plus ablations and generated CSV/SVG/Markdown
python scripts/run_ab_test.py --split test

# Cold-start and warm end-to-end performance report
python main.py perf --repeat 3

# Competition bundle; never includes .env, cache or credentials
python main.py export
```

## What “evolution” means here

NOVA stores training failures, attributes them to prompt/tool/team causes and creates restricted candidates. A candidate cannot become production until paired development and independent validation meet the frozen gate:

```text
score delta ≥ +0.03
severe errors do not increase
cost ratio ≤ 1.25
latency ratio ≤ 1.35
at least 60% of cases do not regress
```

Evolution cannot edit `nova/evaluation/`, `config/evolution.yaml`, test inputs or benchmark answers. Test cases cannot update the team posterior. Rejected and rolled-back versions remain visible.

The latest verified epoch promoted tool policy `v9`, distilled and runtime-loaded a Skill from six independent successes, and rejected team candidate `v10` because it did not improve its immediate parent. The current generated test comparison is **+0.1244 mean paired score, bootstrap 95% CI [0.0578, 0.1995], 7/2/0 win/tie/loss**. These are teaching-synthetic fixture results, not live LLM results.

A new research candidate, **evidence-risk-triggered within-mission Reviewer activation**, is implemented and replayable in the web console. It is **not promoted**: the v0 development ablation improved synthetic quality but exceeded the frozen cost gate, while production v9 produced no matching training failure. See [the research innovation and literature review](docs/RESEARCH_INNOVATION.md) for the exact mechanism, original-paper comparisons, negative result and public-data protocol.

The local performance harness reports a 3.605 s cold first mission (including the real SDK import path), then 155.024 ms warm mean / 191.184 ms warm p95 across eight end-to-end samples, with score 0.990 and zero severe errors. The service prewarms the SDK and moves missions off the Web event loop, so the competition UI uses the warm path while retaining responsive WebSocket updates.

## Runtime artifacts

Each run writes:

```text
runtime/runs/<run_id>/
├─ manifest.json
├─ events.jsonl
├─ messages.jsonl
├─ tool_calls.jsonl
├─ blackboard.json
├─ evidence_graph.json
├─ report.json
├─ report.md
└─ evaluation.json
```

SQLite indexes tasks, runs, events, messages, tool calls, claims, artifacts, evaluations, failures, policy/skill versions and team-policy statistics. The JSON artifacts remain human-inspectable.

## API surface

Core FastAPI routes:

```text
POST /api/tasks
POST /api/tasks/{id}/run
GET  /api/runs/{id}
GET  /api/runs/{id}/events
GET  /api/runs/{id}/graph
GET  /api/runs/{id}/report
POST /api/evolution/train
GET  /api/evolution/versions
POST /api/evolution/{version}/promote
POST /api/benchmark/run
GET  /api/benchmark/compare/latest
WS   /ws/runs/{id}
```

Studio-compatible operations are under `/api/studio/` and have stable OpenAPI `operation_id` values.

## Project layout

```text
config/         frozen app, team, tool, benchmark and gate configuration
prompts/        versionable role prompts
nova/agents/    eight research roles plus explicit experimental generalists
nova/jiuwen/    the only SDK-version compatibility boundary
nova/tools/     deterministic, whitelisted research tools
nova/orchestration/ profiler, DAG, scheduler, blackboard, budget and RunEngine
nova/research/  claim, hypothesis, graph and report transformations
nova/evaluation/ external task evaluators, paired comparison, S0–S4 and performance suite
nova/evolution/ failure attribution, restricted patches, gates, versions and rollback
nova/datasets/  deterministic generator and split-isolated loader
nova/storage/   SQLite, event and artifact stores
nova/api/       FastAPI, WebSocket and Studio endpoints
web/            dependency-light Mission Control UI driven by real API data
data/           teaching-synthetic demo and generated benchmark
runtime/        runs, policies, experiments and exports (never source of ground truth)
tests/          unit, integration, regression and contract tests
docs/           architecture, protocol, compatibility, demo and verification status
```

## Scientific-integrity boundaries

- Synthetic cards are labeled `synthetic=true`; no DOI or real-paper result is fabricated.
- Agents cannot run arbitrary shell, `eval`, `exec` or subprocess commands.
- Formal statistics come from registered Python functions.
- A claim edge carries paper, passage, locator, creator and verifier provenance.
- Synthesis uses only `verified` or `qualified` claims.
- Hypotheses are recommendations, not verified scientific conclusions.
- API-key names may be reported by the doctor; values are never logged.

## Documentation

- `docs/ARCHITECTURE.md`
- `docs/EXPERIMENT_PROTOCOL.md`
- `docs/SDK_COMPATIBILITY.md`
- `docs/IMPLEMENTATION_STATUS.md`
- `docs/TEST_REPORT.md`
- `docs/DEMO_SCRIPT.md`
- `docs/ATTRIBUTION.md`
- `docs/GITHUB_RELEASE.md`

## GitHub release and license

The clean publishing copy omits the developer's `.venv`, SQLite database, per-run traces, caches, logs, and old competition export bundles. It keeps source, tests, configuration, front-end visuals, teaching-synthetic demo/benchmark data, policy history, and compact experimental records. Running a demo locally creates fresh run artifacts; no published result depends on copying the developer's private runtime directory.

Original project materials in this repository are licensed under [Apache-2.0](LICENSE). Installed dependencies keep their own licenses; see `THIRD_PARTY_NOTICES.md`. The local fixture results are **not** public-data or live-model validation. Please read `docs/GITHUB_RELEASE.md` before publishing or adding external datasets.

NOVA's contribution is the implemented combination of evidence-level research audit, dynamic teams, restricted versioned evolution, independent gates and reproducible evaluation. It does not claim to have invented multi-agent systems, research Agents, knowledge graphs or prompt optimization.
