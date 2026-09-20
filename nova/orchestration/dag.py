from __future__ import annotations

from collections import defaultdict, deque

from nova.schemas import PlanNode


class ResearchDAG:
    def __init__(self, nodes: list[PlanNode]) -> None:
        self.nodes = {node.node_id: node for node in nodes}
        if len(self.nodes) != len(nodes):
            raise ValueError("duplicate plan node id")
        self._validate_dependencies()
        self.topological_order()

    def _validate_dependencies(self) -> None:
        for node in self.nodes.values():
            missing = set(node.dependencies) - set(self.nodes)
            if missing:
                raise ValueError(f"node {node.node_id} has missing dependencies: {sorted(missing)}")

    def topological_order(self) -> list[str]:
        indegree = {node_id: len(node.dependencies) for node_id, node in self.nodes.items()}
        dependents: dict[str, list[str]] = defaultdict(list)
        for node in self.nodes.values():
            for dependency in node.dependencies:
                dependents[dependency].append(node.node_id)
        ready = deque(sorted(node_id for node_id, degree in indegree.items() if degree == 0))
        order: list[str] = []
        while ready:
            current = ready.popleft()
            order.append(current)
            for dependent in sorted(dependents[current]):
                indegree[dependent] -= 1
                if indegree[dependent] == 0:
                    ready.append(dependent)
        if len(order) != len(self.nodes):
            raise ValueError("research DAG contains a cycle")
        return order

    def layers(self) -> list[list[PlanNode]]:
        remaining = set(self.nodes)
        completed: set[str] = set()
        layers: list[list[PlanNode]] = []
        while remaining:
            ready = sorted(
                node_id
                for node_id in remaining
                if set(self.nodes[node_id].dependencies).issubset(completed)
            )
            if not ready:
                raise ValueError("research DAG contains a cycle")
            layers.append([self.nodes[node_id] for node_id in ready])
            completed.update(ready)
            remaining.difference_update(ready)
        return layers

