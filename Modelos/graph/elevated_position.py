from __future__ import annotations

from Modelos.enums.elevated_position_type import ElevatedPositionType
from Modelos.graph.vertex import Vertex
from Modelos.common.validation import finite_number


class ElevatedPosition(Vertex):
    def __init__(
        self,
        id: str,
        x: float,
        y: float,
        position_type: ElevatedPositionType,
        surveillance_radius: float | None=None,
        height: float | None=None,
    ):
        super().__init__(id, x, y)
        if self.x <= 0 or self.y <= 0:
            raise ValueError('Elevated coordinates must be positive')
        self.position_type = ElevatedPositionType(position_type)
        if self.position_type is ElevatedPositionType.CANDIDATE:
            self.surveillance_radius = finite_number(surveillance_radius, 'surveillance radius', 0)
            self.height = finite_number(height, 'height', 0)
        else:
            if surveillance_radius is not None or height is not None:
                raise ValueError('Only candidates have surveillance radius and height')
            self.surveillance_radius = None
            self.height = None

    def is_base(self) -> bool:
        return self.position_type is ElevatedPositionType.BASE

    def is_candidate(self) -> bool:
        return self.position_type is ElevatedPositionType.CANDIDATE

    def is_heliport(self) -> bool:
        return self.position_type is ElevatedPositionType.HELIPORT
