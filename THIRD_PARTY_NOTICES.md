# Third-Party Notices

NOVA source in this repository was implemented independently. Runtime declarations reference:

| Component | Intended/observed version | License | Use |
|---|---|---|---|
| Pydantic | 2.13.4 observed | MIT | Validated schemas |
| PyYAML | 6.0.3 observed | MIT | Safe configuration parsing |
| FastAPI | 0.141.1 verified | MIT | HTTP/WebSocket API |
| Uvicorn | 0.52.4 verified | BSD-3-Clause | ASGI server |
| pytest | 9.1.1 observed, development only | MIT | Automated tests |
| openJiuwen | 0.1.18 verified | Apache-2.0 | Agent/Runner, TeamRuntime and model adapter |

No source code from openJiuwen, JiuwenSwarm, DeepSearch, Auto Paper, The AI Scientist, STORM, Agent Laboratory or SciAgents is vendored here. If a future change copies or modifies third-party code, record the exact upstream URL, commit, source file, license and modifications before distribution.

Exact installed versions are pinned in requirements.lock. Package license
metadata should still be regenerated from the deployment artifact before public
redistribution, because transitive dependency notices may change by platform.
