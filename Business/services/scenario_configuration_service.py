from Modelos.common.validation import finite_number, integer
from Modelos.enums.game_state import GameState
from Modelos.enums.enemy_type import EnemyType
from Modelos.movement.convoy import Convoy
from Modelos.units.enemy_unit import EnemyUnit
from Modelos.graph.bridge import Bridge
from Modelos.resources.budget import Budget
from Modelos.scenario.configuration import Configuration


class ScenarioConfigurationService:
    def fields(self, scenario):
        # Keys include the entity ID so each bridge and helicopter is independent.
        config = scenario.configuration
        fields = [
            (('config', '', 'max_towers'), 'K - maximum towers', config.max_towers, 'int', 1),
            (('config', '', 'reference_time'), 'D0 - reference time (s)', config.reference_time, 'positive', 0),
            (('config', '', 'alpha'), 'Alpha - danger penalty', config.alpha, 'float', 0),
            (('config', '', 'beta'), 'Beta - height range factor', config.beta, 'float', 0),
            (('budget', '', 'balance'), 'Initial budget', scenario.budget.balance, 'int', 0),
        ]
        for enemy_type in EnemyType:
            count = sum(unit.enemy_type is enemy_type for unit in scenario.convoy.units.values())
            fields.append((("convoy", "", enemy_type.value), f"Number of {enemy_type.value}s", count, "int", 0))
        for edge in scenario.elevated_graph.get_edges():
            if isinstance(edge, Bridge):
                fields.extend([
                    (('bridge', edge.id, 'required_workers'), f'{edge.id} - repair workers', edge.required_workers, 'int', 1),
                    (('bridge', edge.id, 'reconstruction_time'), f'{edge.id} - repair time (s)', edge.reconstruction_time, 'positive', 0),
                ])
        for helicopter in scenario.helicopters.values():
            fields.extend([
                (('helicopter', helicopter.id, 'max_uses'), f'{helicopter.id} - maximum uses', helicopter.max_uses, 'int', 0),
                (('helicopter', helicopter.id, 'speed'), f'{helicopter.id} - speed (m/s)', helicopter.speed, 'positive', 0),
                (('helicopter', helicopter.id, 'cost'), f'{helicopter.id} - flight cost', helicopter.cost, 'int', 0),
            ])
        return fields

    def apply(self, scenario, values):
        if scenario.state is not GameState.LOADED or scenario.towers:
            raise ValueError('Configuration is locked after planning')
        fields = self.fields(scenario)
        if set(values) != {field[0] for field in fields}:
            raise ValueError('Configuration fields do not match the scenario')
        validated = {}
        # Validate every input before changing any object.
        for key, label, default, kind, minimum in fields:
            try:
                if kind == 'int':
                    value = integer(int(str(values[key])), label, minimum)
                else:
                    value = finite_number(float(values[key]), label, minimum, kind == 'positive')
            except (ValueError, TypeError, OverflowError) as error:
                raise ValueError(f'Invalid value for {label}') from error
            validated[key] = value
        config = Configuration(
            validated['config', '', 'max_towers'],
            validated['config', '', 'reference_time'],
            validated['config', '', 'alpha'],
            validated['config', '', 'beta'],
        )
        budget = Budget(validated['budget', '', 'balance'])
        units = []
        for enemy_type in EnemyType:
            count = validated["convoy", "", enemy_type.value]
            for index in range(1, count + 1):
                units.append(EnemyUnit(f"{enemy_type.value}-{index:03d}", enemy_type))
        if not units:
            raise ValueError("The convoy must contain at least one enemy")
        convoy = Convoy(scenario.entry, units)
        scenario.convoy = convoy
        scenario.configuration = config
        scenario.budget = budget
        for bridge in scenario.elevated_graph.get_edges():
            if isinstance(bridge, Bridge):
                bridge.required_workers = validated['bridge', bridge.id, 'required_workers']
                bridge.reconstruction_time = validated['bridge', bridge.id, 'reconstruction_time']
        for helicopter in scenario.helicopters.values():
            helicopter.max_uses = validated['helicopter', helicopter.id, 'max_uses']
            helicopter.speed = validated['helicopter', helicopter.id, 'speed']
            helicopter.cost = validated['helicopter', helicopter.id, 'cost']
