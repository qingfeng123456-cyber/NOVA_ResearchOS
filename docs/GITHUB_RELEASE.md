# GitHub release preparation

## Current public status (updated 2026-11-27)

This is an independent personal project designed and implemented by **Weijun Xia**, including architecture, backend, frontend, evaluation, and manuscript preparation. It was originally prepared with a competition in mind but was not entered. No competition participation or award is claimed.

- Public source: [NOVA ResearchOS on GitHub](https://github.com/qingfeng123456-cyber/NOVA_ResearchOS), Apache-2.0.
- Public manuscript: [Zenodo preprint, v0.1-draft](https://doi.org/10.5281/zenodo.22875314), issued 2026-09-21, CC BY 4.0. The [DataCite registration](https://api.datacite.org/dois/10.5281/zenodo.22875314) confirms the title, author, date, and preprint type. This is not a journal acceptance or a software DOI.
- No GitHub release was listed at the time of this update. The repository and the preprint are separate public artifacts.

The preparation and verification notes below describe the historical source-copy process and the checks recorded on 2026-09-20. They do not mean the public repository or manuscript is still unpublished.

This repository is the small, source-first publishing copy of NOVA ResearchOS. The original local working directory remains untouched for demonstrations and historic replay. The release includes the runnable Python/HTML/CSS/JS implementation, tests, configurations, demo and synthetic benchmark data, compact policy/evolution/experiment records, and documentation. It excludes machine-specific or regenerable state.

## What is deliberately excluded

| Local material | Why excluded | How to restore on a clone |
| --- | --- | --- |
| `.venv/` | Machine-specific installed dependencies, about 695 MB | Create a new virtual environment and install `requirements.lock`. |
| `runtime/db/` | Local SQLite state, including user tasks | The app creates a new DB on first run. |
| `runtime/runs/` | Many historical per-run traces and replay artifacts | `python main.py demo --task lit --mode fixture` creates fresh event/graph/report records. |
| `runtime/cache/`, `runtime/artifacts/`, `logs/` | Derived downloads, visual QA files, and logs | Rebuilt as needed. |
| `runtime/exports/` | Regenerable local project snapshots and ZIPs | `python main.py export` regenerates a current bundle. |
| `.env`, `runtime/sdk_probe.json` | Local credentials and host-specific SDK paths | Copy `.env.example` locally and run `doctor --sdk`. Never commit actual keys. |

None of those source-directory files was deleted for this release. The copy operation did not modify the local `.venv`, database, runs, demo data, or visualization code.

## Retained and verified

- `nova/`, `main.py`, `config/`, `prompts/`, `scripts/`, `swarm_skills/`: implementation and entry points.
- `web/`: Mission Control UI, Agent Team, Evidence Galaxy, Research DAG, evolution views, and styling.
- `data/demo/` and `data/benchmark/`: teaching-synthetic fixtures and manifests, including their explicit synthetic labels.
- `runtime/policies/`, `runtime/evolution/`, `runtime/experiments/`: compact policy history and recorded benchmark outcomes. They are not live-LLM or public-corpus results.
- `tests/` and `docs/`: test suite, architecture, SDK notes, and demonstration instructions.

## Verification of this publishing copy (2026-09-20)

- SDK and TeamRuntime doctor: passed with Python 3.11.15 and openJiuwen 0.1.18; live model call was not run because no credentials were configured.
- Python tests: 40 passed. Frontend tests: 6 passed.
- LitAudit fixture demo: completed successfully with the dynamic `lite_lit` team and a generated report. Its temporary run records were removed from this publishing copy after verification; the original working directory was not altered.
- Staged Git contents: 387 files, approximately 0.86 MiB of source, documentation, synthetic data, and compact experiment records. No virtual environment, local DB, run cache, or secrets were staged.

## Before pushing to GitHub

1. Confirm the root `LICENSE` (Apache-2.0), `LICENSES.md`, and `THIRD_PARTY_NOTICES.md` match intended ownership and future dependency additions.
2. Scan all newly added files for credentials, private data, large binary models, and local absolute paths.
3. In a fresh environment, install `requirements.lock`, run `python main.py doctor --sdk --team`, `python -m pytest -q`, and the three fixture demos.
4. Keep the synthetic fixture limitation prominent; do not describe these records as live model or public-data gains.
5. Verify the public repository and manuscript links listed above before citing them. The Zenodo DOI identifies the preprint, not a GitHub release or a software archive.
