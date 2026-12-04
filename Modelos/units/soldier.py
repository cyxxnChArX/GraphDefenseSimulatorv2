from __future__ import annotations

from Modelos.graph.elevated_position import ElevatedPosition
from Modelos.enums.soldier_state import SoldierState
from Modelos.enums.soldier_type import SoldierType
from Modelos.common.validation import finite_number, identifier


# Cost, damage, base range and attacks per second.
SOLDIER_STATS = {
    SoldierType.INFANTRY: (100, 10, 5.0, 1.0),
    SoldierType.SNIPER: (300, 50, 20.0, 0.5),
    SoldierType.ARTILLERY: (500, 100, 15.0, 0.2),
}


class Soldier:
    def __init__(self, id: str, soldier_type: SoldierType, position: ElevatedPosition):
        self.id = identifier(id)
        self.soldier_type = SoldierType(soldier_type)
        self.state = SoldierState.AVAILABLE
        self.position: ElevatedPosition | None = position
        self.next_attack: float | None = None

    def get_cost(self) -> int:
        return SOLDIER_STATS[self.soldier_type][0]

    def get_damage(self) -> int:
        return SOLDIER_STATS[self.soldier_type][1]

    def get_base_range(self) -> float:
        return SOLDIER_STATS[self.soldier_type][2]

    def get_frequency(self) -> float:
        return SOLDIER_STATS[self.soldier_type][3]

    def get_attack_interval(self) -> float:
        return 1 / self.get_frequency()

    def is_available(self) -> bool:
        return self.position is not None and self.state in (SoldierState.AVAILABLE, SoldierState.IN_TOWER)

    def is_ready_to_attack(self, current_time: float) -> bool:
        # The combat service must also verify physical tower occupancy.
        return (self.position is not None and self.state in (SoldierState.IN_TOWER, SoldierState.RESERVED_FLIGHT)
                and self.next_attack is not None and current_time >= self.next_attack)

    def change_state(self, state: SoldierState) -> None:
        self.state = SoldierState(state)

    def change_position(self, position: ElevatedPosition | None) -> None:
        self.position = position

    def schedule_next_attack(self, instant: float | None) -> None:
        self.next_attack = None if instant is None else finite_number(instant, 'attack time', 0)
