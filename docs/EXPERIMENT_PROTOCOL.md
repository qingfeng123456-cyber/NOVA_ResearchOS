# Reproducible Experiment Protocol

## Dataset

`python scripts/build_benchmark.py --seed 20260913` deterministically creates 45 teaching-synthetic cases:

| Split | Cases per task | Total | Permitted use |
|---|---:|---:|---|
| train | 6 | 18 | failure mining and Skill/team observations |
| dev | 3 | 9 | candidate screening |
| validation | 3 | 9 | publication gate only |
| test | 3 | 9 | frozen final comparison only |

Current split hashes:

```text
train       ce6187e351b0af620f3f8fd9f88f44b0c2a172e7ec616988dc392ddbaf825303
dev         cc8ad25cf87244d3483e460761b9da8901aac258a504732ab39436580e9da5cf
validation  4b9c03c12509749b34f485680e4d58649ba1028f636486ec83174e1138e9dfc9
test        6e6632f52786a25129ca21eee3ed579947cb8b22a077327d285671397e9e5455
```

Input and answer files are separate. `EvolutionDatasetView` rejects test; test answers require the `final_evaluation` purpose. Agent TaskSpec objects are checked to exclude `gold`.

## Frozen evaluation metrics

- LitAudit: claim accuracy, citation precision/recall, contradiction recall, unsupported-claim rate and format validity.
- ExpDoctor: issue micro-F1, severe-issue recall, numeric accuracy, rerun constraint pass and false-alarm rate.
- IdeaForge: constraint pass, prior-work grounding, falsifiability, experiment completeness, novelty-risk awareness and a frozen fixture judge score.

The evaluator version is recorded in every EvaluationResult and is outside Evolution's allowed paths.

## Compared systems

- S0: single Agent identity, no independent critic, no evolution.
- S1: fixed four-Agent topology, no evolution.
- S2: rule-selected dynamic team, no evolution.
- S3: evolved prompt/tool behavior with team and Skill memory disabled.
- S4: complete validated production stack; promoted Skills load, while rejected team candidates remain inactive.

Ablations remove Evidence Auditor, contradiction search, dynamic team, prompt/tool evolution, or Skill/team memory. Equal or adverse outcomes remain in generated output.

## Gate and final test

Candidate gates are paired by exact case and fixed seed. A passing candidate needs score delta >=0.03, no severe-error increase, cost ratio <=1.25, latency ratio <=1.35 and non-degradation on >=60% of validation cases. Only after promotion does the frozen production policy run on test. Test never updates prompts, tools, Skills or team posteriors.

Team-only candidates are compared with their immediate production parent, not with v0, so they cannot inherit credit from an earlier tool-policy improvement. Benchmark latency is steady-state: one-time SDK bootstrap is prewarmed symmetrically before policy timing and is reported separately by the performance harness.

## Result interpretation

Fixture-mode results validate orchestration, evidence constraints, failure-to-policy mechanics and reproducibility. They are not evidence about a real LLM's research ability. Live-model claims require a separately recorded SDK version, model/provider, request metadata, credentials-present status, seeds, budgets and raw artifacts.
