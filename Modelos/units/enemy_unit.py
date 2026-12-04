from __future__ import annotations

from Modelos.enums.enemy_type import EnemyType
from Modelos.common.validation import identifier, integer


# Maximum resistance and reward.
ENEMY_STATS = {EnemyType.TANK: (200, 150), EnemyType.TRUCK: (100, 100), EnemyType.ROBOT: (50, 50)}


class EnemyUnit:
    def __init__(self, id: str, enemy_type: EnemyType):
        self.id = identifier(id)
        self.enemy_type = EnemyType(enemy_type)
        self.current_resistance = self.get_max_resistance()
        self.reward_claimed = False

    def get_max_resistance(self) -> int:
        return ENEMY_STATS[self.enemy_type][0]

    def get_reward(self) -> int:
        return ENEMY_STATS[self.enemy_type][1]

    def is_alive(self) -> bool:
        return self.current_resistance > 0

    def receive_damage(self, amount: int) -> bool:
        integer(amount, 'damage')
        if not self.is_alive():
            return False
        self.current_resistance = max(0, self.current_resistance - amount)
        return not self.is_alive()

    def claim_reward(self) -> int:
        if self.is_alive() or self.reward_claimed:
            return 0
        self.reward_claimed = True
        return self.get_reward()
