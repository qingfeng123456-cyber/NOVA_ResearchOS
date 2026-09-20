"""HTTP workflow independent of unstable JiuwenSwarm binding APIs."""

from __future__ import annotations

import json
from urllib.request import Request, urlopen


def call_json(url: str, payload: dict | None = None) -> dict:
    body = json.dumps(payload).encode("utf-8") if payload is not None else None
    request = Request(url, data=body, headers={"Content-Type": "application/json"})
    with urlopen(request, timeout=30) as response:  # noqa: S310 - caller supplies trusted NOVA URL
        return json.loads(response.read().decode("utf-8"))


def submit(nova_base_url: str, request: dict) -> dict:
    return call_json(f"{nova_base_url.rstrip('/')}/api/studio/research-task", request)

