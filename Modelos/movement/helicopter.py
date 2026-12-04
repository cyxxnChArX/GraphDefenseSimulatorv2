from __future__ import annotations

from Modelos.graph.elevated_position import ElevatedPosition
from Modelos.enums.helicopter_state import HelicopterState
from Modelos.common.validation import finite_number, identifier, integer


class Helicopter:
    CAPACITY = 4

    def __init__(self, id: str, speed: float, cost: int, max_uses: int, position: ElevatedPosition):
        self.id = identifier(id)
        self.speed = finite_number(speed, 'helicopter speed', 0, True)
        self.cost = integer(cost, 'flight cost')
        self.max_uses = integer(max_uses, 'maximum uses')
        self.uses = 0
        self.state = HelicopterState.AVAILABLE
        self.position: ElevatedPosition | None = position

    @property
    def capacity(self) -> int:
        return self.CAPACITY

    def get_remaining_uses(self) -> int:
        return self.max_uses - self.uses

    def has_remaining_uses(self) -> bool:
        return self.get_remaining_uses() > 0

    def is_available(self) -> bool:
        return self.state is HelicopterState.AVAILABLE and self.has_remaining_uses() and self.position is not None

    def can_transport(self, quantity: int) -> bool:
        return 1 <= quantity <= self.capacity

    def register_use(self) -> None:
        if not self.has_remaining_uses():
            raise ValueError('Helicopter has no remaining uses')
        self.uses += 1

    def occupy(self) -> None:
        if not self.is_available():
            raise ValueError('Helicopter is unavailable')
        self.state = HelicopterState.BUSY

    def release(self, position: ElevatedPosition) -> None:
        self.position = position
        self.state = HelicopterState.AVAILABLE
