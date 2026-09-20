from __future__ import annotations

import asyncio

from fastapi import APIRouter, WebSocket, WebSocketDisconnect

from nova.api.service import service


router = APIRouter()


@router.websocket("/ws/runs/{run_id}")
async def run_events(websocket: WebSocket, run_id: str):
    await websocket.accept()
    after = -1
    try:
        while True:
            events = service.repository.list_events(run_id, after)
            for event in events:
                await websocket.send_json(event)
                after = event["sequence"]
            run = service.repository.get_run(run_id)
            if run and run.status in {"completed", "failed"}:
                await websocket.send_json({"event_type": "stream_closed", "run_id": run_id})
                await websocket.close()
                return
            await asyncio.sleep(0.10)
    except WebSocketDisconnect:
        return
