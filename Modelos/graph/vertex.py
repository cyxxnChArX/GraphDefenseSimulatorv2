from __future__ import annotations

from typing import TYPE_CHECKING

from Modelos.common.validation import finite_number, identifier

if TYPE_CHECKING:
    from Modelos.graph.edge import Edge


class Vertex:
    def __init__(self, id: str, x: float, y: float):
        self._id = identifier(id)
        self.x = finite_number(x, 'x')
        self.y = finite_number(y, 'y')
        self.adjacencies: list[Edge] = []

    @property
    def id(self) -> str:
        return self._id

    def add_adjacency(self, edge: Edge) -> None:
        if not edge.contains_vertex(self) or edge in self.adjacencies:
            raise ValueError('Invalid or duplicate adjacency')
        self.adjacencies.append(edge)

    def get_adjacencies(self) -> list[Edge]:
        return self.adjacencies.copy()

    def get_coordinates(self) -> tuple[float, float]:
        return self.x, self.y

    def degree(self) -> int:
        return len(self.adjacencies)
