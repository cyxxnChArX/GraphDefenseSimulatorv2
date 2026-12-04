from collections import deque
from typing import Callable

from Modelos.graph.edge import Edge
from Modelos.graph.graph import Graph
from Modelos.graph.vertex import Vertex


class BreadthFirstSearch:
    def execute(
        self, graph: Graph, origin: Vertex,
        weight: Callable[[Edge], float | None] | None = None,
    ) -> list[Vertex]:
        if graph.get_vertex(origin.id) is not origin:
            raise ValueError('Origin must belong to the graph')

        visited = {origin.id}
        queue = deque([origin])
        result = []

        while queue:
            current = queue.popleft()
            result.append(current)
            candidates = []

            for edge in current.adjacencies:
                if not edge.enabled:
                    continue
                cost = weight(edge) if weight is not None else 1.0
                if cost is None:
                    continue
                neighbor = edge.get_neighbor(current)
                candidates.append((cost, neighbor.id, edge.id, neighbor))

            for _, _, _, neighbor in sorted(candidates):
                if neighbor.id not in visited:
                    visited.add(neighbor.id)
                    queue.append(neighbor)

        return result
