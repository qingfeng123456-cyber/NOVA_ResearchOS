# NOVA S0–S4 and Ablation Report

Split: `test` · hash: `6e6632f52786a25129ca21eee3ed579947cb8b22a077327d285671397e9e5455` · seed: `20260913`.

All values below were generated from raw fixture-mode run records. They are not live-model results.

| Group | Primary score | Severe errors | Cost units | Description |
|---|---:|---:|---:|---|
| S0_single_agent | 0.8656 | 7 | 43.65 | One Agent identity; no independent critic and no evolution. |
| S1_fixed_four | 0.8656 | 7 | 47.70 | Fixed four-Agent team; no evolution. |
| S2_dynamic_no_evolution | 0.8656 | 7 | 49.50 | Rule-selected dynamic team; baseline workflow. |
| S3_dynamic_policy_evolution | 0.9900 | 0 | 50.90 | Prompt/tool behavior enabled; team and Skill memory disabled. |
| S4_full_nova | 0.9900 | 0 | 50.90 | Validated production stack; promoted Skill loaded and rejected team candidates excluded. |
| without_evidence_auditor | 0.9900 | 0 | 41.90 | Independent audit DAG node skipped; deterministic specialists remain. |
| without_contradiction_search | 0.8656 | 7 | 49.50 | Contradiction-first tool ordering removed. |
| without_dynamic_team | 0.9900 | 0 | 49.10 | One fixed four-role topology for all task kinds. |
| without_prompt_tool_evolution | 0.8656 | 7 | 49.50 | Frozen baseline prompts and tool order. |
| without_skill_team_memory | 0.9900 | 0 | 50.90 | Evolved workflow retained; learned team/skill loading disabled. |

Interpretation must remain scoped to the teaching-synthetic benchmark. Equal ablation scores are retained rather than cosmetically altered.
