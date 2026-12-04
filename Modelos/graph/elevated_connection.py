from __future__ import annotations

from Modelos.graph.edge import Edge
from Modelos.graph.elevated_position import ElevatedPosition
from Modelos.enums.ground_medium import GroundMedium
from Modelos.common.validation import finite_number


class ElevatedConnection(Edge):
    def __init__(
        self,
        id: str,
        vertex_a: ElevatedPosition,
        vertex_b: ElevatedPosition,
        walking_time: float | None,
        motorcycle_time: float | None,
        enabled: bool=True,
    ):
        if (
            not isinstance(vertex_a, ElevatedPosition)
            or not isinstance(vertex_b, ElevatedPosition)
        ):
            raise ValueError('Elevated connections require elevated positions')
        super().__init__(id, vertex_a, vertex_b, enabled)
        self.walking_time = (
            None if walking_time is None
            else finite_number(walking_time, 'walking time', 0, True)
        )
        self.motorcycle_time = (
            None if motorcycle_time is None
            else finite_number(motorcycle_time, 'motorcycle time', 0, True)
        )
        if self.walking_time is None and self.motorcycle_time is None:
            raise ValueError('At least one ground medium must be supported')

    def get_time(self, medium: GroundMedium) -> float | None:
        return self.walking_time if GroundMedium(medium) is GroundMedium.WALK else self.motorcycle_time

    def allows_medium(self, medium: GroundMedium) -> bool:
        return self.get_time(medium) is not None

    def can_traverse(self, medium: GroundMedium) -> bool:
        return self.enabled and self.allows_medium(medium)
