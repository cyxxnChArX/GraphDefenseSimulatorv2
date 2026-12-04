from math import hypot

from Modelos.enums.event_type import EventType
from Modelos.enums.soldier_type import SoldierType
from Modelos.enums.soldier_state import SoldierState
from Modelos.scenario.scenario import Scenario
from Modelos.units.soldier import Soldier
from Modelos.units.tower import Tower


class CombatService:
    def effective_range(self, scenario: Scenario, soldier: Soldier, tower: Tower) -> float:
        return soldier.get_base_range() * (1 + scenario.configuration.beta * tower.get_height())

    def reaches(self, scenario: Scenario, soldier: Soldier, tower: Tower,
                point: tuple[float, float]) -> bool:
        distance = hypot(point[0] - tower.position.x, point[1] - tower.position.y)
        return distance <= self.effective_range(scenario, soldier, tower)

    def active_defenders(self, scenario: Scenario):
        for tower in scenario.towers.values():
            for soldier in tower.occupants.values():
                if (soldier.position is tower.position and soldier.next_attack is not None
                        and soldier.state in (SoldierState.IN_TOWER, SoldierState.RESERVED_FLIGHT)):
                    yield tower, soldier

    def damage_rate(self, scenario: Scenario, point: tuple[float, float]) -> float:
        total = 0.0
        for tower, soldier in self.active_defenders(scenario):
            if self.reaches(scenario, soldier, tower, point):
                total += soldier.get_damage() * soldier.get_frequency()
        return total

    def activate(self, scenario: Scenario, soldier: Soldier) -> None:
        self.deactivate(scenario, soldier)
        instant = scenario.clock.current_time + soldier.get_attack_interval()
        soldier.schedule_next_attack(instant)
        scenario.event_agenda.schedule(instant, EventType.SOLDIER_ATTACK, soldier.id)

    def deactivate(self, scenario: Scenario, soldier: Soldier) -> None:
        scenario.event_agenda.cancel_by_reference(EventType.SOLDIER_ATTACK, soldier.id)
        soldier.schedule_next_attack(None)

    def attack(self, scenario: Scenario, soldier_id: str) -> None:
        soldier = scenario.get_soldier(soldier_id)
        now = scenario.clock.current_time
        if soldier is None or not soldier.is_ready_to_attack(now):
            return
        tower = scenario.get_tower(soldier.position.id)
        if tower is None or tower.occupants.get(soldier.id) is not soldier:
            self.deactivate(scenario, soldier)
            return

        point = scenario.convoy.get_position(now)
        targets = []
        if self.reaches(scenario, soldier, tower, point):
            targets = scenario.convoy.get_alive_units()
        if targets and soldier.soldier_type is not SoldierType.ARTILLERY:
            # Choose the weakest living enemy, breaking ties by identifier.
            weakest = min(targets, key=lambda unit: (unit.current_resistance, unit.id))
            targets = [weakest]

        for enemy in targets:
            eliminated = enemy.receive_damage(soldier.get_damage())
            scenario.register_message(f'{soldier.id} attacked {enemy.id}: {enemy.current_resistance} HP')
            if eliminated:
                reward = enemy.claim_reward()
                scenario.budget.credit(reward)
                scenario.register_message(f'{enemy.id} eliminated; reward {reward}')

        if not scenario.convoy.is_eliminated():
            self.activate(scenario, soldier)
        else:
            self.deactivate(scenario, soldier)
