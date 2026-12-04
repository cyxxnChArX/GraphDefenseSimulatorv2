from typing import Callable

from Modelos.graph.edge import Edge
from Modelos.graph.graph import Graph
from Modelos.graph.vertex import Vertex


class DepthFirstSearch:
    def execute(
        self, graph: Graph, origin: Vertex,
        weight: Callable[[Edge], float | None] | None = None,
    ) -> list[Vertex]:
        if graph.get_vertex(origin.id) is not origin:
            raise ValueError('Origin must belong to the graph')

        visited = set()
        stack = [origin]
        result = []

        while stack:
            current = stack.pop()
            if current.id in visited:
                continue

            visited.add(current.id)
            result.append(current)
            candidates = []

            for edge in current.adjacencies:
                if not edge.enabled:
                    continue
                cost = weight(edge) if weight is not None else 1.0
                if cost is None:
                    continue
                neighbor = edge.get_neighbor(current)
                if neighbor.id not in visited:
                    candidates.append((cost, neighbor.id, edge.id, neighbor))

            # Push in reverse order so the smallest candidate is visited first.
            for _, _, _, neighbor in sorted(candidates, reverse=True):
                stack.append(neighbor)

        return result

    def tree_distances(
        self, origin: Vertex, edges: list[Edge],
        weight: Callable[[Edge], float],
    ) -> dict[str, float]:
        # Local adjacency lists preserve the original graph.
        adjacency = {origin.id: []}
        for edge in edges:
            a, b = edge.get_endpoints()
            adjacency.setdefault(a.id, []).append((b, edge))
            adjacency.setdefault(b.id, []).append((a, edge))

        distances = {origin.id: 0.0}
        stack = [origin]
        while stack:
            current = stack.pop()
            for neighbor, edge in adjacency[current.id]:
                if neighbor.id not in distances:
                    distances[neighbor.id] = distances[current.id] + weight(edge)
                    stack.append(neighbor)

        return distances
