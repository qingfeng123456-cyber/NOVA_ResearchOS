from __future__ import annotations

from dataclasses import dataclass


@dataclass(slots=True)
class BudgetLedger:
    limit: float
    spent: float = 0

    def charge(self, units: float) -> None:
        if units < 0:
            raise ValueError("cost cannot be negative")
        if self.spent + units > self.limit:
            raise RuntimeError("run budget exceeded")
        self.spent += units

    @property
    def remaining(self) -> float:
        return self.limit - self.spent

