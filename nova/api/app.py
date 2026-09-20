from __future__ import annotations

import asyncio
import os
from contextlib import asynccontextmanager

from fastapi import FastAPI
from fastapi.responses import FileResponse
from fastapi.staticfiles import StaticFiles

from nova import __version__
from nova.api import benchmarks, evolution, runs, studio_tools, tasks, websocket
from nova.settings import PROJECT_ROOT


@asynccontextmanager
async def lifespan(application: FastAPI):
    application.state.sdk_warmup = "OFFLINE"
    if os.getenv("NOVA_USE_JIUWEN_SDK", "auto").lower() != "off":
        try:
            from nova.jiuwen.compatibility import capabilities

            sdk = await asyncio.to_thread(capabilities)
            application.state.sdk_warmup = "PASS" if sdk["sdk_contract_ok"] else "FALLBACK"
        except Exception:
            application.state.sdk_warmup = "FALLBACK"
    yield


app = FastAPI(
    title="NOVA ResearchOS API",
    version=__version__,
    description="Evidence-constrained dynamic research teams with independently gated evolution.",
    lifespan=lifespan,
)


@app.get("/", include_in_schema=False)
async def index():
    return FileResponse(PROJECT_ROOT / "web" / "index.html")


for router in (
    tasks.router,
    runs.router,
    evolution.router,
    benchmarks.router,
    studio_tools.router,
    websocket.router,
):
    app.include_router(router)


@app.get("/api/health")
async def health():
    return {
        "status": "ok",
        "version": __version__,
        "sdk_warmup": getattr(app.state, "sdk_warmup", "PENDING"),
    }


app.mount("/assets", StaticFiles(directory=PROJECT_ROOT / "web"), name="assets")
