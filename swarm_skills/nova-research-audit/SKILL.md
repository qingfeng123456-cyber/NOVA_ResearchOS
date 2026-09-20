# NOVA Research Audit Swarm Skill

Use this Skill when a JiuwenSwarm team must submit or inspect a NOVA LitAudit, ExpDoctor or IdeaForge mission.

## Contract

1. POST the structured request to `/api/studio/research-task`.
2. Preserve the returned `run_id`; do not recreate NOVA's internal Agent workflow.
3. Poll `/api/studio/runs/{run_id}` until `completed` or `failed`.
4. Read `/api/studio/runs/{run_id}/report` only after completion.
5. Treat all citations, experiment claims and evolution claims as valid only when returned by NOVA.
6. Never send benchmark answers, API keys or raw shell commands.

The current openJiuwen/JiuwenSwarm binding file is intentionally `NOT_RUN_NO_SDK`; adapt `workflow.py` only after probing the installed release.

