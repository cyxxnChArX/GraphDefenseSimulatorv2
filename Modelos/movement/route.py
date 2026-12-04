from __future__ import annotations

from Modelos.graph.edge import Edge
from Modelos.graph.vertex import Vertex
from Modelos.common.validation import finite_number


class Route:
    def __init__(self, origin: Vertex, edges: list[Edge], total_cost: float):
        self.origin = origin
        self.edges = edges.copy()
        self.total_cost = finite_number(total_cost, 'route cost', 0)
        # Validate that each edge starts where the previous edge ended.
        self.get_vertices()
        if not self.edges and self.total_cost != 0:
            raise ValueError('An empty route must have zero cost')

    def get_origin(self) -> Vertex:
        return self.origin

    def get_destination(self) -> Vertex:
        return self.get_vertices()[-1]

    def get_vertices(self) -> list[Vertex]:
        vertices = [self.origin]
        for edge in self.edges:
            vertices.append(edge.get_neighbor(vertices[-1]))
        return vertices

    def get_edge(self, index: int) -> Edge:
        return self.edges[index]

    def get_segment_count(self) -> int:
        return len(self.edges)

    def is_empty(self) -> bool:
        return not self.edges
