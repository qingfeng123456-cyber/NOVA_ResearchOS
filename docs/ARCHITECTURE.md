# NOVA ResearchOS Architecture

## System boundary

```text
Browser / openJiuwen Studio
          | HTTP + WebSocket
          v
FastAPI --> RunEngine --> TaskProfiler --> TeamPolicy
                       |                    |
                       v                    v
                  Research DAG --> selected role Agents
                                         |
                      +------------------+------------------+
                      v                                     v
              whitelisted tools                    versioned blackboard
                      |                                     |
                      +----------> Auditor --> Synthesis ---+
                                              |
                       SQLite/EventStore <-----+-----> Evidence Graph/report
                                              v
                                    external frozen evaluators
                                              |
               training only                  v
           Failure Miner -> Attribution -> restricted candidates
                                    |
                       dev -> validation gate -> VersionStore
                                    |
                             production / rollback
```

## Trust zones

| Zone | May read | May write | May not do |
|---|---|---|---|
| Research Agent | Task materials, allowed corpus, blackboard slice | Structured role result/message | Read hidden answers, edit evaluator, execute shell |
| Evidence Auditor | Agent outputs and original passages/files | Audit findings, qualification/veto | Invent evidence or publish policy |
| External Evaluator | Prediction plus private answer for its split | EvaluationResult | Participate in Agent generation |
| Evolution | Train failures; dev/validation scores | Candidate policy/Skill/team posterior | Read test, edit gate/evaluator, self-promote |
| VersionStore | Candidate and GateDecision | Version record, production pointer | Promote without a passing gate |

## Dynamic task graphs

- LitAudit: Director -> Literature Scout -> optional Reviewer for a selected deep team -> Evidence Auditor -> Synthesis.
- ExpDoctor: Director -> Data Analyst -> Experiment Architect -> Evidence Auditor -> Synthesis.
- IdeaForge: Director -> Literature Scout -> Hypothesis -> Experiment Architect -> Reviewer -> Evidence Auditor -> Synthesis.

The selector uses task kind, evidence-conflict risk, material count and budget. Its learned policy maintains Beta success/failure counts, mean score, cost and latency for each `(task_bucket, template)` and applies cost-sensitive Thompson sampling. Test execution freezes learning.

Promoted Skills are retrieved by exact task bucket, recorded in the RunManifest and emitted as `skill_loaded` events before execution. Team policies carry compatible production-policy versions; rejected or stale team candidates cannot affect a run.

### Experimental task-internal collaboration policy

For LitAudit, `--collaboration risk` changes the topology *after* Literature Scout, based on a Blackboard evidence-risk snapshot. The initial team is `lite_lit`; a provisional `review` DAG node either admits a Reviewer or is skipped. Admission updates the real agent registry, openJiuwen adapter, RunManifest/team list, report and persisted event stream. `always` and `never` provide controlled counterfactual arms. The collaboration policy is a **candidate**, not current production. `CollaborationStudy` mines train failures, screens a fixed threshold family on dev, and only checks validation after a dev pass; test is excluded. Promoted collaboration versions preserve their parent's underlying tool policy and apply only to the declared task kind. Full methodological limits and observed rejection are in `docs/RESEARCH_INNOVATION.md`.

## Performance path

The ASGI lifespan prewarms the validated SDK once. Research missions run in FastAPI's worker pool so filesystem/SQLite work cannot stall health checks or the WebSocket consumer. SDK capability inspection is cached per process, event sequence allocation is O(1) after recovery, SQLite uses WAL, and each benchmark reuses one engine and one event loop. Cold-start and warm metrics are reported separately by `python main.py perf`.

## State and recovery

The `ResearchBlackboard` uses optimistic versions. Every accepted mutation increments the version; stale updates fail. SQLite stores searchable metadata while complete JSON/JSONL artifacts are mirrored under each run directory. A restart can recover manifests and ordered events without replaying model calls.

Three memory namespaces are deliberately separate:

- Task Memory: one run's plan, messages, tools and evidence.
- Research Memory: source cards, verified claims and findings by project namespace.
- Evolution Memory: reusable failures, fixes, policy/Skill versions and team statistics.

Benchmark answers never enter Task or Research Memory.

## openJiuwen boundary

Business code calls stable contracts in `nova/jiuwen/`. The validated 0.1.18 adapter wraps domain roles as real BaseAgent instances, executes them through Runner, and uses TeamRuntime P2P for the model-free communication probe. `sdk_probe.py` imports the actual public submodules and records signatures. A different SDK version fails closed; only this directory should need compatibility changes. Model inference is separately gated on credentials.

## UI truth model

The browser never fabricates progress. Team Orbit consumes `agent_joined`, `node_started`, `audit_challenge`, `agent_left` and `agent_message`. It preserves a completed Agent as completed after its normal departure, draws directional edges only for persisted messages with distinct Agent senders/recipients, and counts team broadcasts separately rather than inventing point-to-point edges. Edge tooltips expose the real sender, recipient, type and latest summary. The DAG consumes node dependencies/status; Evidence Galaxy consumes `evidence_graph.json`; the evolution tree consumes version records and GateDecision; metrics consume RunManifest/EvaluationResult.

Evidence Galaxy uses explicit `paper → passage` containment and `passage → claim` evidence relations. The containment link does not assert support. The relation edge keeps the exact passage, locator, evidence ID, creator and verifier; the passage node is shared if multiple claims cite it. A legacy graph with only `paper → claim` edges is expanded in the browser only when the edge already records both a passage ID and its exact text. An unlocated legacy evidence edge is omitted from the view and counted in a visible warning, not drawn as verified support. Experiment findings are linked to claims only when `affected_claims` names an existing graph Claim ID; otherwise they are shown as unlinked, severity-labelled findings. The detail panel renders untrusted labels/passages via `textContent`, never HTML interpolation.
