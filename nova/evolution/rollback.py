from nova.evolution.version_store import VersionStore


def rollback(version: str | None = None) -> str:
    return VersionStore().rollback(version)

