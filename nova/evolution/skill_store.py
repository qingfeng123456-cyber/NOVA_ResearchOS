from __future__ import annotations

from pathlib import Path

from nova.schemas import SkillVersion
from nova.settings import settings


class SkillStore:
    """Read-only runtime view of independently promoted experience objects."""

    def __init__(self, root: Path | None = None) -> None:
        self.root = root or settings.runtime_dir / "policies" / "skills"

    def promoted_for(self, task_bucket: str) -> tuple[SkillVersion, ...]:
        if not self.root.exists():
            return ()
        latest: dict[str, SkillVersion] = {}
        for path in sorted(self.root.glob("*.json")):
            skill = SkillVersion.model_validate_json(path.read_text(encoding="utf-8"))
            if skill.status != "promoted" or skill.scope != task_bucket:
                continue
            previous = latest.get(skill.skill_id)
            if previous is None or skill.version > previous.version:
                latest[skill.skill_id] = skill
        return tuple(latest[key] for key in sorted(latest))
