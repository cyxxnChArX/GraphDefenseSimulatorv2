from __future__ import annotations

from Modelos.graph.vertex import Vertex
from Modelos.common.validation import identifier


class Edge:
    def __init__(self, id: str, vertex_a: Vertex, vertex_b: Vertex, enabled: bool = True):
        if vertex_a is vertex_b or vertex_a.id == vertex_b.id:
            raise ValueError('Self-loops are not supported')
        if not isinstance(enabled, bool):
            raise ValueError('Enabled must be a boolean')
        self._id = identifier(id)
        self.vertex_a = vertex_a
        self.vertex_b = vertex_b
        self.enabled = enabled

    @property
    def id(self) -> str:
        return self._id

    def get_neighbor(self, vertex: Vertex) -> Vertex:
        if vertex is self.vertex_a:
            return self.vertex_b
        if vertex is self.vertex_b:
            return self.vertex_a
        raise ValueError('Vertex is not an endpoint of this edge')

    def contains_vertex(self, vertex: Vertex) -> bool:
        return vertex is self.vertex_a or vertex is self.vertex_b

    def get_endpoints(self) -> tuple[Vertex, Vertex]:
        return self.vertex_a, self.vertex_b

    def get_midpoint(self) -> tuple[float, float]:
        return (self.vertex_a.x / 2 + self.vertex_b.x / 2,
                self.vertex_a.y / 2 + self.vertex_b.y / 2)

    def is_enabled(self) -> bool:
        return self.enabled
