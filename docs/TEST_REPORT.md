# Test and Execution Report

Date: 2026-09-20. Verified interpreter: project-local Python 3.11.15.

## Automated tests

Last complete run:

    .\.venv\Scripts\python.exe -m pytest -q
    40 passed, 4 third-party warnings

Coverage includes schema invariants, evidence provenance, SQLite restart
recovery, event ordering, whitelist rejection, deterministic statistics and
retrieval, experiment-file parsing, all three external evaluators, DAG cycle
rejection, optimistic blackboard conflicts, budgets, dynamic teams, all three
end-to-end task types, policy behavior changes, protected evolution targets,
promotion/rejection/rollback, six-trace Skill gating/runtime loading, learned team choice, split
isolation, real SDK signatures, actual TeamRuntime P2P, REST/OpenAPI, WebSocket
replay and custom research-brief persistence.

Warnings are in third-party packages: one Starlette anyio alias warning, two
openJiuwen Pydantic-v2 migration warnings and one DashScope Assistants
deprecation warning. No NOVA test failed.

## Executed acceptance commands

- doctor --sdk --team: PASS; openJiuwen 0.1.18 contract and Director → Scout → Auditor P2P verified.
- three fixture demos: PASS; reports, graphs, events, messages, tool calls and evaluations generated.
- benchmark builder: PASS; 45 cases with separate answer files and fixed split hashes.
- evolution: PASS; tool policy v9 promoted, Skill loaded at runtime, and no-gain team candidate v10 rejected against its immediate parent.
- S0–S4 plus ablations: PASS; refreshed under the current code.
- baseline versus production comparison: PASS; +0.1244 mean, interval [0.0578, 0.1995], 7/2/0.
- production test benchmark: PASS; 0.990 score and zero severe errors across nine cases.
- FastAPI TestClient/WebSocket contracts: PASS.
- live Uvicorn and visual browser replay: PASS.
- compileall: PASS.
- performance harness: PASS; cold 3605.365 ms, warm mean 155.024 ms, warm p95 191.184 ms, 6.451 sequential missions/s, score 0.990 and zero severe errors.
- competition export: PASS; non-overwriting source/results/probe bundle and ZIP with SHA256SUMS generated.
- Docker image build: NOT_RUN_NO_DOCKER_CLI; Docker is not installed on this host.

## Truth labels

- Deterministic fixture/benchmark results: PASS, explicitly labeled teaching-synthetic.
- openJiuwen Agent/Runner and TeamRuntime, no LLM: PASS.
- Live LLM inference: NOT_RUN_NO_CREDENTIALS.
- External Agent Studio deployment: NOT_RUN_EXTERNAL_SERVICE.

No mock or fixture output is represented as a live-model experiment.

## Mission Control layout regression (2026-09-20)

After fixing the Team Orbit and Agent Console clipping, a live browser replay
completed a LitAudit mission with the versioned frontend assets. DOM geometry
checks confirmed all eight Agent text elements remain inside the team
panel, the event stream remains inside the 390 px console panel, and the final
`run completed` row is fully visible after auto-scroll. The browser also
reported `MISSION · VERIFIED`. The complete Python suite passed again (40 tests,
4 third-party warnings), and syntax checks passed for the three edited JS
modules.

## Team Orbit event semantics (2026-09-20)

The frontend now distinguishes ready/running/challenge/completed/departed states
and renders only persisted directed `agent_message` routes; the real team
broadcast is counted without fabricating point-to-point edges. A live LitAudit
replay showed four completed Agents, three directed routes and one broadcast.
The risk-triggered v0 replay showed Reviewer joining and a challenge route to
Evidence Auditor. IdeaForge replay showed seven Agents and six directed routes
with no role/status label overlap or clipping; ExpDoctor replay showed five
Agents and four routes. In each completed replay, the Console status changed
from LIVE to COMPLETE. Three Node frontend state tests passed, together with
all 40 Python tests and JavaScript syntax checks.

## Research collaboration extension

The new tests cover post-search risk routing, Reviewer joining and tool-backed claim repair, no-risk skip, budget and gold-isolation guards, promoted-policy task scope, train/dev/validation gate promotion/rejection, and FastAPI event replay. `node --check` passed for all edited browser modules, and a live local browser run displayed `Reviewer JOIN · risk 0.85` and the qualified Claim with its contradictory passage. Actual `collaboration-study --parent production` returned `NO_CANDIDATE`; `--parent v0` returned `REJECT_DEV` on unchanged cost/latency limits. These are fixture-only observations, not public-dataset or model results.

## Evidence Galaxy semantics (2026-09-20)

The evidence graph builder now emits referenced passage nodes and structural
paper-to-passage containment edges. Every support/contradiction/insufficiency
edge starts at a real passage node and retains passage ID, exact text and
locator. Integration tests assert this for LitAudit and IdeaForge. ExpDoctor
findings without matching Claim IDs remain unlinked. Two new Node tests verify
that legacy persisted graph provenance can be expanded without inventing a
missing passage, and that modern graphs remain unchanged. Browser replays of
all three mission types passed; the LitAudit view showed 3 exact passages, one
support, one contradiction, one insufficient relation and visible synthetic
labels. Clicking the contradiction badge displayed the exact passage and
locator. The wide-screen check showed the graph and detail panel side by side
without horizontal overflow. Galaxy detail text now uses DOM text nodes rather
than `innerHTML`.
