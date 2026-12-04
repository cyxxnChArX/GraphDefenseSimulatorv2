from Modelos.enums.game_state import GameState
from Modelos.enums.soldier_type import SoldierType
from Modelos.scenario.scenario import Scenario
from Modelos.units.soldier import Soldier, SOLDIER_STATS


class SoldierService:
    def buy(self, scenario: Scenario, soldier_type: SoldierType) -> Soldier:
        if scenario.state is not GameState.RUNNING:
            raise ValueError('The game is not running')

        soldier_type = SoldierType(soldier_type)
        cost = SOLDIER_STATS[soldier_type][0]
        if not scenario.budget.can_pay(cost):
            raise ValueError('Insufficient budget')

        soldier = Soldier(scenario.new_id('S'), soldier_type, scenario.base)
        scenario.register_soldier(soldier)
        scenario.budget.debit(cost)
        scenario.register_message(f'Purchased {soldier.id}: {soldier_type.value}')
        return soldier
