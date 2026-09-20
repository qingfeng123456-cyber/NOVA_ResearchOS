from __future__ import annotations

from collections.abc import Callable
from threading import RLock

from nova.schemas import ResearchBlackboard


class VersionConflict(RuntimeError):
    pass


class Blackboard:
    def __init__(self, state: ResearchBlackboard) -> None:
        self._state = state
        self._lock = RLock()

    def snapshot(self) -> ResearchBlackboard:
        with self._lock:
            return self._state.model_copy(deep=True)

    def update(self, expected_version: int, mutator: Callable[[ResearchBlackboard], None]) -> ResearchBlackboard:
        with self._lock:
            if expected_version != self._state.version:
                raise VersionConflict(
                    f"blackboard version changed: expected {expected_version}, actual {self._state.version}"
                )
            candidate = self._state.model_copy(deep=True)
            mutator(candidate)
            candidate.version += 1
            self._state = ResearchBlackboard.model_validate(candidate.model_dump())
            return self.snapshot()

