from nova.evolution.skill_store import SkillStore
from nova.schemas import SkillVersion


def _write(root, name: str, version: int, status: str, scope: str = "lit_audit_conflict"):
    skill = SkillVersion(
        skill_id=name,
        version=version,
        scope=scope,
        triggers=["conflict"],
        steps=["verify"],
        anti_patterns=["guess"],
        source_run_ids=[f"r{index}" for index in range(6)],
        status=status,
    )
    (root / f"{name}_v{version}.json").write_text(skill.model_dump_json(), encoding="utf-8")


def test_skill_store_loads_only_latest_promoted_matching_scope(tmp_path):
    _write(tmp_path, "audit", 1, "promoted")
    _write(tmp_path, "audit", 2, "promoted")
    _write(tmp_path, "rejected", 1, "rejected")
    _write(tmp_path, "other", 1, "promoted", "idea_forge_grounded")
    loaded = SkillStore(tmp_path).promoted_for("lit_audit_conflict")
    assert [(item.skill_id, item.version) for item in loaded] == [("audit", 2)]
