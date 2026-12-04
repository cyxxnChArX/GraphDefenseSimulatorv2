from __future__ import annotations

from Modelos.graph.elevated_position import ElevatedPosition
from Modelos.units.soldier import Soldier
from Modelos.common.validation import identifier


class Tower:
    CAPACITY = 3

    def __init__(self, position: ElevatedPosition):
        if not position.is_candidate():
            raise ValueError('A tower must be installed at a candidate position')
        self.position = position
        self.occupants: dict[str, Soldier] = {}
        self.reservations: dict[str, str] = {}

    @property
    def id(self) -> str:
        return self.position.id

    @property
    def capacity(self) -> int:
        return self.CAPACITY

    def get_id(self) -> str:
        return self.id

    def get_available_capacity(self) -> int:
        return self.capacity - len(self.occupants) - len(self.reservations)

    def occupant_count(self) -> int:
        return len(self.occupants)

    def reservation_count(self) -> int:
        return len(self.reservations)

    def has_space(self, quantity: int) -> bool:
        return 0 <= quantity <= self.get_available_capacity()

    def reserve_spaces(self, soldiers: list[Soldier], operation_id: str) -> bool:
        ids = [soldier.id for soldier in soldiers]
        if not ids or len(set(ids)) != len(ids) or not self.has_space(len(ids)):
            return False
        if any(id in self.occupants or id in self.reservations for id in ids):
            return False
        identifier(operation_id)
        self.reservations.update({id: operation_id for id in ids})
        return True

    def cancel_reservation(self, soldier_id: str, operation_id: str) -> bool:
        if self.reservations.get(soldier_id) != operation_id:
            return False
        del self.reservations[soldier_id]
        return True

    def enter_soldier(self, soldier: Soldier, operation_id: str | None = None) -> bool:
        if soldier.id in self.occupants:
            return False
        if operation_id is None:
            if soldier.id in self.reservations or not self.has_space(1):
                return False
        elif self.reservations.get(soldier.id) != operation_id:
            return False
        else:
            del self.reservations[soldier.id]
        self.occupants[soldier.id] = soldier
        return True

    def remove_soldier(self, soldier_id: str) -> Soldier | None:
        return self.occupants.pop(soldier_id, None)

    def get_height(self) -> float:
        return self.position.height
