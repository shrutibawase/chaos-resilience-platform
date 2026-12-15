"""
Microservice Dependency Graph & Cascading Blast-Radius Analyzer
Models hard/soft upstream dependencies to detect Single Points of Failure (SPOFs)
and compute transitive cascading impact when a node experiences fault injection.
Author: Shruti Bawase
"""

from collections import deque
from typing import Dict, Any, List, Set, Tuple


class ServiceTopologyAnalyzer:
    """Evaluates dependency DAGs for cascading fault propagation and SPOF bottlenecks."""

    def __init__(self, edges: List[Tuple[str, str, bool]] = None):
        """
        edges: list of (consumer_service, dependency_service, is_hard_dependency)
        """
        self._dependents_map: Dict[str, List[Tuple[str, bool]]] = {}
        self._services: Set[str] = set()
        for consumer, dep, is_hard in edges or []:
            self.add_dependency(consumer, dep, is_hard)

    def add_dependency(self, consumer: str, dependency: str, is_hard: bool = True) -> None:
        self._services.add(consumer)
        self._services.add(dependency)
        self._dependents_map.setdefault(dependency, []).append((consumer, is_hard))

    def compute_cascading_impact(self, target_service: str) -> Dict[str, Any]:
        """
        BFS across hard downstream dependents to compute total transitive blast radius.
        Soft dependencies (fallback/circuit-broken) stop propagation.
        """
        impacted_hard: Set[str] = set()
        buffered_soft: Set[str] = set()
        queue = deque([target_service])
        visited = {target_service}

        while queue:
            cur = queue.popleft()
            for consumer, is_hard in self._dependents_map.get(cur, []):
                if is_hard:
                    impacted_hard.add(consumer)
                    if consumer not in visited:
                        visited.add(consumer)
                        queue.append(consumer)
                else:
                    buffered_soft.add(consumer)

        total_nodes = max(1, len(self._services))
        # Impact includes target itself + all hard transitive consumers
        total_affected = len(impacted_hard) + (1 if target_service in self._services else 0)
        blast_pct = round((total_affected / total_nodes) * 100.0, 2)

        return {
            "target_service": target_service,
            "hard_impacted_consumers": sorted(impacted_hard),
            "gracefully_degraded_consumers": sorted(buffered_soft - impacted_hard),
            "total_graph_services": len(self._services),
            "cascading_blast_pct": blast_pct,
            "is_spof": len(impacted_hard) >= 2,
        }
