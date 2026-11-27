# Attribution and Design Provenance

NOVA ResearchOS is an independent personal project by **Weijun Xia**, its sole human developer. He is responsible for the system architecture, backend, frontend, evaluation pipeline, and accompanying manuscript draft. Software Agent “teams” describe the implementation's roles, not a team of human contributors.

The project was initially prepared with a competition in mind but was not entered. It carries no claim of competition participation, ranking, or award. The accompanying manuscript is publicly archived as a [Zenodo preprint, DOI 10.5281/zenodo.22875314](https://doi.org/10.5281/zenodo.22875314), version `v0.1-draft`, issued 21 September 2026. The [official DataCite metadata](https://api.datacite.org/dois/10.5281/zenodo.22875314) identifies Weijun Xia as its creator and the resource type as Preprint. This identifier belongs to the manuscript, not to a software release. No arXiv posting, journal submission, or journal acceptance is claimed.

AI assistance contributed to the manuscript's drafting, editing, and diagram layout. This assistance is distinct from human authorship and does not validate scientific claims; the named human author is responsible for reviewing the content and following any eventual venue's disclosure requirements.

NOVA is an independent implementation based on the project's engineering specifications. No Auto Paper HTML/CSS/JS or unlicensed third-party implementation was copied.

Design ideas acknowledged:

- openJiuwen Core 0.1.18: Agent/Runner and TeamRuntime foundation, used through NOVA's isolated compatibility layer; Apache-2.0 project. No upstream source is vendored or modified.
- JiuwenSwarm: inspiration for Swarm Skill, Skill experience and self-evolution. NOVA adds a separate benchmark, failure attribution and validation/promotion gate.
- openJiuwen DeepSearch: optional future search provider; not included or called by the current offline benchmark.
- STORM/Co-STORM: multi-perspective research and structured knowledge organization concepts.
- Agent Laboratory: staged literature/experiment/report collaboration and human feedback concepts.
- The AI Scientist: idea-to-experiment-to-review process inspiration only; no source code incorporated.
- SciAgents: graph-oriented scientific reasoning inspiration; NOVA implements its own light Claim-Evidence Graph.
- Auto Paper public descriptions: product-flow inspiration only; no source or copy used due absent verified reuse permission.

See `THIRD_PARTY_NOTICES.md` for package licenses. Framework or research-project ideas are not presented as NOVA's original invention.
