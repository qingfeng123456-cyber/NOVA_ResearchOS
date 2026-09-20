from __future__ import annotations

from pathlib import Path, PurePosixPath


PROTECTED_PREFIXES = (
    "nova/evaluation",
    "data/benchmark/test",
    "data/benchmark/_answers",
    "config/evolution.yaml",
)
ALLOWED_PREFIXES = ("prompts/", "runtime/policies/")


def validate_patch_target(target: str) -> PurePosixPath:
    normalized = PurePosixPath(target.replace("\\", "/"))
    rendered = normalized.as_posix()
    if normalized.is_absolute() or ".." in normalized.parts:
        raise PermissionError("patch target escapes project policy boundary")
    if any(rendered == prefix or rendered.startswith(prefix + "/") for prefix in PROTECTED_PREFIXES):
        raise PermissionError(f"protected evolution target: {rendered}")
    if not any(rendered.startswith(prefix) for prefix in ALLOWED_PREFIXES):
        raise PermissionError(f"evolution target is not allowlisted: {rendered}")
    return normalized


def resolve_patch_target(project_root: Path, target: str) -> Path:
    relative = validate_patch_target(target)
    resolved_root = project_root.resolve()
    resolved = (resolved_root / Path(*relative.parts)).resolve()
    if resolved_root not in resolved.parents:
        raise PermissionError("patch target escapes project root")
    return resolved

