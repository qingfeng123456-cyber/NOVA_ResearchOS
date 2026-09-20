from __future__ import annotations

import asyncio
from collections.abc import Awaitable, Callable

from nova.orchestration.dag import ResearchDAG
from nova.schemas import PlanNode


class Scheduler:
    def __init__(self, concurrency: int = 4) -> None:
        self.semaphore = asyncio.Semaphore(concurrency)

    async def run(
        self, dag: ResearchDAG, handler: Callable[[PlanNode], Awaitable[None]]
    ) -> None:
        async def bounded(node: PlanNode) -> None:
            async with self.semaphore:
                await handler(node)

        for layer in dag.layers():
            await asyncio.gather(*(bounded(node) for node in layer))

