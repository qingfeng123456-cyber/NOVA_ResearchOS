from __future__ import annotations

import asyncio
import json
from pathlib import Path
from uuid import uuid4

from nova.orchestration.run_engine import RunEngine
from nova.evolution.version_store import VersionStore
from nova.schemas import TaskSpec
from nova.settings import PROJECT_ROOT


DEMO_FILES = {
    "lit": PROJECT_ROOT / "data" / "demo" / "lit_case.json",
    "experiment": PROJECT_ROOT / "data" / "demo" / "exp_case.json",
    "idea": PROJECT_ROOT / "data" / "demo" / "idea_case.json",
}


def load_demo_task(kind: str, case_id: str | None = None) -> tuple[TaskSpec, str]:
    source = json.loads(DEMO_FILES[kind].read_text(encoding="utf-8"))
    selected_case = case_id or source["case_id"]
    material_refs: list[str] = []
    constraints = source.get("constraints", {})
    if kind == "experiment":
        bundle = (PROJECT_ROOT / "data" / "demo" / "experiment").resolve()
        material_refs = [str(bundle)]
        constraints = {**constraints, "allowed_root": str(bundle)}
    task = TaskSpec(
        task_id=f"task_{uuid4().hex[:16]}",
        objective=source["objective"],
        task_kind=source["task_kind"],
        material_refs=material_refs,
        materials=source["materials"],
        constraints=constraints,
        namespace="demo",
    )
    return task, selected_case


def demo(
    task_kind: str,
    case_id: str | None,
    mode: str,
    policy: str,
    collaboration_strategy: str = "auto",
    collaboration_threshold: float = 0.6,
) -> int:
    task, selected_case = load_demo_task(task_kind, case_id)
    resolved_policy = VersionStore().production_version() if policy == "production" else policy
    result = asyncio.run(
        RunEngine().run(
            task,
            mode=mode,
            policy_version=resolved_policy,
            split="demo",
            case_id=selected_case,
            collaboration_strategy=collaboration_strategy,
            collaboration_threshold=collaboration_threshold,
        )
    )
    output = {
        "run_id": result["manifest"].run_id,
        "status": result["manifest"].status,
        "task_kind": result["manifest"].task_kind,
        "mode": result["manifest"].mode,
        "team_template": result["manifest"].team_template,
        "team_roles": result["manifest"].team_roles,
        "collaboration_strategy": result["manifest"].collaboration_strategy,
        "primary_score": result["evaluation"].primary_score if result["evaluation"] else None,
        "report_path": str(PROJECT_ROOT / "runtime" / "runs" / result["manifest"].run_id / "report.md"),
    }
    print(json.dumps(output, ensure_ascii=False, indent=2, default=str))
    return 0


def serve(host: str, port: int) -> int:
    try:
        import uvicorn
    except ImportError:
        print(json.dumps({"status": "BLOCKED_DEPENDENCY_NOT_INSTALLED", "missing": ["fastapi", "uvicorn"]}))
        return 2
    uvicorn.run("nova.api.app:app", host=host, port=port, reload=False)
    return 0
