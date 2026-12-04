from __future__ import annotations

from Modelos.enums.maze_position_type import MazePositionType
from Modelos.graph.vertex import Vertex


class MazePosition(Vertex):
    def __init__(self, id: str, x: float, y: float, position_type: MazePositionType):
        super().__init__(id, x, y)
        self.position_type = MazePositionType(position_type)

    def is_entry(self) -> bool:
        return self.position_type is MazePositionType.ENTRY

    def is_exit(self) -> bool:
        return self.position_type is MazePositionType.EXIT
