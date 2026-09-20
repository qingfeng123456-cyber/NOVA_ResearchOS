from __future__ import annotations

from fastapi.testclient import TestClient

from nova.api.app import app
from nova.api.service import service


def test_static_app_demo_api_and_websocket_replay_are_connected():
    with TestClient(app) as client:
        page = client.get("/")
        assert page.status_code == 200
        assert "NOVA ResearchOS" in page.text

        started = client.post("/api/tasks/demo/lit?policy=v0")
        assert started.status_code == 200
        run_id = started.json()["run_id"]
        run = client.get(f"/api/runs/{run_id}")
        assert run.status_code == 200
        assert run.json()["status"] == "completed"
        assert len(run.json()["team_roles"]) == 4

        events = client.get(f"/api/runs/{run_id}/events").json()
        assert {item["event_type"] for item in events}.issuperset(
            {"run_started", "agent_joined", "agent_message", "audit_challenge", "run_completed"}
        )
        graph = client.get(f"/api/runs/{run_id}/graph").json()
        assert graph["nodes"] and graph["edges"]
        assert client.get(f"/api/runs/{run_id}/report").status_code == 200
        assert client.get(f"/api/runs/{run_id}/evaluation").json()["primary_score"] == 0.7

        streamed = []
        with client.websocket_connect(f"/ws/runs/{run_id}") as websocket:
            for _ in range(100):
                event = websocket.receive_json()
                streamed.append(event["event_type"])
                if event["event_type"] == "stream_closed":
                    break
        assert "agent_joined" in streamed
        assert streamed[-1] == "stream_closed"


def test_evolution_and_studio_read_contracts():
    with TestClient(app) as client:
        versions = client.get("/api/evolution/versions")
        assert versions.status_code == 200
        assert versions.json()["production"].startswith("v")
        studio = client.get("/api/studio/evolution/summary")
        assert studio.status_code == 200
        operation_ids = {value.get("operationId") for value in client.get("/openapi.json").json()["paths"].values() for value in value.values() if isinstance(value, dict)}
        assert {
            "nova_submit_research_task",
            "nova_get_run_status",
            "nova_get_research_report",
            "nova_get_evolution_summary",
        }.issubset(operation_ids)


def test_demo_research_brief_is_persisted_and_used():
    objective = "核验用户在科研简报中输入的自定义目标是否进入真实任务记录。"
    with TestClient(app) as client:
        started = client.post(
            "/api/tasks/demo/lit?policy=production",
            json={"query": objective},
        )
        assert started.status_code == 200
        task = service.repository.get_task(started.json()["task_id"])
        assert task is not None
        assert task.objective == objective


def test_web_demo_can_replay_risk_triggered_team_change():
    with TestClient(app) as client:
        started = client.post(
            "/api/tasks/demo/lit?policy=v0",
            json={"collaboration": "risk"},
        )
        assert started.status_code == 200
        run_id = started.json()["run_id"]
        run = client.get(f"/api/runs/{run_id}").json()
        events = client.get(f"/api/runs/{run_id}/events").json()
        assert run["collaboration_strategy"] == "risk"
        assert "reviewer" in run["team_roles"]
        assert any(event["event_type"] == "collaboration_decision" for event in events)
        assert any(
            event["event_type"] == "agent_joined" and event["agent"] == "reviewer"
            for event in events
        )
