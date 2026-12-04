from __future__ import annotations

from Modelos.graph.elevated_connection import ElevatedConnection
from Modelos.graph.elevated_position import ElevatedPosition
from Modelos.common.validation import finite_number, integer


class Bridge(ElevatedConnection):
    def __init__(
        self,
        id: str,
        vertex_a: ElevatedPosition,
        vertex_b: ElevatedPosition,
        walking_time: float | None,
        motorcycle_time: float | None,
        max_resistance: int,
        reconstruction_time: float,
        required_workers: int,
        current_resistance: int | None=None,
        enabled: bool=True,
    ):
        super().__init__(id, vertex_a, vertex_b, walking_time, motorcycle_time, enabled)
        self.max_resistance = integer(max_resistance, 'maximum resistance', 1)
        self.current_resistance = (
            self.max_resistance if current_resistance is None
            else integer(current_resistance, 'current resistance', 1)
        )
        if self.current_resistance > self.max_resistance:
            raise ValueError('Current resistance exceeds maximum resistance')
        self.reconstruction_time = finite_number(reconstruction_time, 'reconstruction time', 0, True)
        self.required_workers = integer(required_workers, 'required workers', 1)

    def wear(self) -> bool:
        if self.is_destroyed():
            return False
        self.current_resistance -= 1
        if self.current_resistance == 0:
            self.enabled = False
            return True
        return False

    def is_destroyed(self) -> bool:
        return self.current_resistance == 0

    def restore(self) -> None:
        self.current_resistance = self.max_resistance
        self.enabled = True
