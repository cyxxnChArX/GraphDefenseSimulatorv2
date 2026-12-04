from __future__ import annotations

from Modelos.graph.edge import Edge
from Modelos.graph.maze_position import MazePosition
from Modelos.common.validation import finite_number


class Corridor(Edge):
    def __init__(
        self,
        id: str,
        vertex_a: MazePosition,
        vertex_b: MazePosition,
        length: float,
        speed: float,
    ):
        if not isinstance(vertex_a, MazePosition) or not isinstance(vertex_b, MazePosition):
            raise ValueError('Corridors require maze positions')
        super().__init__(id, vertex_a, vertex_b)
        self.length = finite_number(length, 'length', 0, True)
        self.speed = finite_number(speed, 'speed', 0, True)
        finite_number(self.length / self.speed, 'travel time', 0, True)

    def get_travel_time(self) -> float:
        return self.length / self.speed
