# NOVA ResearchOS: project overview and evidence guide

NOVA ResearchOS is an independent personal project by **Weijun Xia**, its sole human developer. He is responsible for the architecture, backend, frontend, evaluation pipeline, and accompanying manuscript draft. The public source is available at [qingfeng123456-cyber/NOVA_ResearchOS](https://github.com/qingfeng123456-cyber/NOVA_ResearchOS).

The project was originally prepared with a competition in mind but was **not entered**. No competition participation or award is claimed. The manuscript is publicly archived as a **Zenodo preprint**:

> Xia, Weijun. *NOVA ResearchOS: Evidence-Risk-Gated Collaboration and Validation-Gated Self-Evolution for Auditable Research Agents*. Version `v0.1-draft`, Zenodo, 21 September 2026. [DOI: 10.5281/zenodo.22875314](https://doi.org/10.5281/zenodo.22875314).

The [official DataCite record](https://api.datacite.org/dois/10.5281/zenodo.22875314) confirms its title, creator, issue date, version, and Preprint resource type. This version-specific identifier belongs to the manuscript, not to a software release. Public archiving does not establish peer review or journal acceptance; no arXiv posting, journal submission, or acceptance is claimed here. [CITATION.cff](../CITATION.cff) separately describes the software.

## Problem and scope

Research assistance involves more than generating an answer: a reader needs to locate the exact evidence, see contradictions and qualifications, inspect how the workflow ran, and understand why a proposed change was accepted or rejected. NOVA implements these requirements as a reproducible software prototype across three task families:

- **LitAudit:** map claims to supporting, contradicting, or insufficient passage evidence and qualify conclusions.
- **ExpDoctor:** inspect experiment files for split leakage, metric mismatch, seed weakness, and ineffective ablations, then propose reruns.
- **IdeaForge:** assemble prior work, gaps, falsifiable hypotheses, novelty risks, and minimal experiment plans; generated hypotheses are recommendations rather than verified discoveries.

The current domain-Agent reasoning is deterministic and fixture-based. The project does not establish autonomous scientific discovery or real-model performance.

## Individual implementation contributions

| Area | Implemented behavior | Source to inspect |
| --- | --- | --- |
| Task orchestration | Task profiling, role selection, dependency-aware DAG execution, budget accounting, and structured outputs | [RunEngine](../nova/orchestration/run_engine.py), [team policy](../nova/orchestration/team_policy.py), [scheduler](../nova/orchestration/scheduler.py) |
| Evidence and shared state | Version-checked Blackboard, explicit paper → passage → claim provenance, and role-based review/audit | [Blackboard](../nova/orchestration/blackboard.py), [evidence graph](../nova/research/evidence_graph.py), [Evidence Auditor](../nova/agents/evidence_auditor.py) |
| Backend and persistence | FastAPI endpoints, WebSocket events, SQLite indexes, and readable JSON/JSONL artifacts for replay | [API](../nova/api/), [storage](../nova/storage/) |
| Frontend | Mission Control views driven by actual stored Agent events, DAG states, evidence relations, and policy decisions | [Web implementation](../web/), [architecture and UI truth model](ARCHITECTURE.md) |
| Evaluation and policy lifecycle | Split-specific loaders, frozen evaluators, paired comparisons, component ablations, restricted candidates, validation gates, rejection, and rollback | [evaluation](../nova/evaluation/), [evolution](../nova/evolution/), [dataset isolation](../nova/datasets/split.py) |
| Experimental collaboration | Post-search risk assessment can admit a Reviewer during LitAudit, subject to budget; decisions and role joins are persisted | [risk policy](../nova/orchestration/adaptive_collaboration.py), [collaboration study](../nova/evolution/collaboration_study.py) |

These are contributions to the NOVA implementation. openJiuwen provides the external Agent/Runner and TeamRuntime foundation; NOVA does not claim to have invented multi-agent systems, evidence graphs, workflow search, or learning from feedback. See [third-party attribution](ATTRIBUTION.md) and [package notices](../THIRD_PARTY_NOTICES.md).

## Recorded results and what they establish

The following results are preserved experiment records, not a new live-model evaluation. The benchmark contains **45 teaching-synthetic cases**: 18 train, 9 dev, 9 validation, and 9 test, across the three task families. The small set uses repeated template variations; its inputs include evidence relation annotations and evidence identifiers. It is intended to exercise the implementation and evaluation pipeline.

| Record | Observed outcome | Interpretation and source |
| --- | --- | --- |
| Frozen baseline versus production | Nine fixture test cases; mean primary score **0.8656 → 0.9900**, severe-error count **7 → 0**; paired delta **+0.1244**, bootstrap 95% interval **[0.0578, 0.1995]**, win/tie/loss **7/2/0** | A fixture result, not a real-LLM accuracy or scientific-validity claim. [Comparison report](../runtime/experiments/final_compare/report.md), [summary](../runtime/experiments/final_compare/summary.json) |
| Component ablations | S0/S1/S2 tie; S3/S4 tie. Removing contradiction-first prompt/tool behavior returns to the lower score; removing the Auditor ties the full system on this set | The records do not establish independent gains from dynamic teams, the Auditor, or every component. Negative results are retained. [Ablation report](../runtime/experiments/s0_s4/report.md) |
| Risk-triggered Reviewer candidate | On three historical-v0 fixture dev cases, score **0.70 → 1.00**, unresolved severe issues **3 → 0**. Cost ratio **1.3205 > 1.25** and recorded latency ratio above **1.35** caused **`REJECT_DEV`** | Quality improvement alone did not justify promotion. Validation/test were not accessed for this rejected candidate. [Raw study](../runtime/experiments/collaboration_study/epoch_1_v0/study.json), [mechanism and limitations](RESEARCH_INNOVATION.md) |
| Production-parent study | No matching contradiction failure on six LitAudit training cases; **`NO_CANDIDATE`** for v9 | The experimental Reviewer strategy is implemented but has not replaced the recorded production policy. [Research report](RESEARCH_INNOVATION.md) |

The publication gate requires paired score improvement of at least 0.03, no increase in severe errors, cost ratio at most 1.25, latency ratio at most 1.35, and no degradation on at least 60% of cases. Here “publication” means changing the software's production-policy pointer, not publishing a paper. The implementation preserves rejected versions and supports rollback. See the [gate](../nova/evolution/promotion_gate.py), [version store](../nova/evolution/version_store.py), and [experiment protocol](EXPERIMENT_PROTOCOL.md).

## Important technical boundaries

- The official openJiuwen 0.1.18 SDK contracts, BaseAgent/Runner integration, and a model-free TeamRuntime P2P chain were verified in the recorded development environment. This does not imply live LLM evaluation.
- The domain-Agent reasoning path does **not** yet invoke [the model adapter](../nova/jiuwen/model_adapter.py). Public-corpus and live-model scientific evaluations have not been run.
- The [passage verifier](../nova/tools/passage_verifier.py) returns frozen relation annotations in fixture mode; its unannotated fallback is a conservative lexical heuristic, not a validated semantic entailment model.
- Costs are abstract system budget units, not measured API charges. Recorded warm-path timings are local fixture measurements, not LLM generation latency or production load-test results.
- Split restrictions and test-frozen updates are implemented as software interfaces and protocol rules. They should not be described as an operating-system security boundary or a guarantee of generalization.

See [implementation status](IMPLEMENTATION_STATUS.md) for the full verified/not-run distinctions. A meaningful next evaluation would require connecting actual model inference, withholding gold evidence labels from Agent inputs, using public corpora and matched-budget baselines, and reporting real inference cost and failure modes.

## Reproducing and reviewing the implementation

Follow the [README quick start](../README.md#quick-start) to install dependencies and run the three fixture missions. Inspect the [architecture](ARCHITECTURE.md), [experiment protocol](EXPERIMENT_PROTOCOL.md), and compact raw records alongside the implementation. Run the Python and frontend checks documented in the README on the environment used for review; historical verification records are not a substitute for a fresh run.

The manuscript is a publicly archived systems-and-methods preprint, version `v0.1-draft`; no journal acceptance is claimed. AI assistance contributed to drafting, editing, and diagram layout; the named human author is responsible for checking claims and any eventual disclosure. The preprint's DataCite metadata lists CC-BY-4.0 for the manuscript; this does not replace the software's [Apache-2.0 license](../LICENSE) or third-party attribution.
