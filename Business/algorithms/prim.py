from math import isfinite
from typing import Callable

from Modelos.graph.edge import Edge
from Modelos.graph.graph import Graph
from Modelos.graph.vertex import Vertex


class Prim:
    def execute(
        self, graph: Graph, origin: Vertex,
        weight: Callable[[Edge], float | None],
    ) -> list[Edge]:
        if graph.get_vertex(origin.id) is not origin:
            raise ValueError('Origin must belong to the graph')

        visited = {origin.id}
        tree = []

        while True:
            best_key = None
            best_edge = None
            best_neighbor = None

            # Search every edge leaving the current tree.
            for current in graph.vertices.values():
                if current.id not in visited:
                    continue
                for edge in current.adjacencies:
                    if not edge.enabled:
                        continue
                    neighbor = edge.get_neighbor(current)
                    if neighbor.id in visited:
                        continue
                    cost = weight(edge)
                    if cost is None:
                        continue
                    if not isfinite(cost):
                        raise ValueError('Edge cost must be finite')

                    a, b = sorted((current.id, neighbor.id))
                    key = (cost, a, b, edge.id)
                    if best_key is None or key < best_key:
                        best_key = key
                        best_edge = edge
                        best_neighbor = neighbor

            if best_edge is None:
                break

            tree.append(best_edge)
            visited.add(best_neighbor.id)

        return tree
