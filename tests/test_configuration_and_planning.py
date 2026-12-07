import json
import tempfile
import unittest
from pathlib import Path

from Business.algorithms.depth_first_search import DepthFirstSearch
from Business.algorithms.dijkstra import Dijkstra
from Business.algorithms.prim import Prim
from Business.services.bridge_service import BridgeService
from Business.services.combat_service import CombatService
from Business.services.convoy_service import ConvoyService
from Business.services.ground_transport_service import GroundTransportService
from Business.services.scenario_configuration_service import ScenarioConfigurationService
from Business.services.scenario_service import ScenarioService
from Business.services.soldier_service import SoldierService
from Business.services.tower_planning_service import TowerPlanningService
from Business.simulation.simulation_engine import SimulationEngine
from Modelos.enums.game_state import GameState
from Modelos.enums.ground_medium import GroundMedium
from Modelos.enums.soldier_type import SoldierType
from Persistencia.json_scenario_repository import JsonScenarioRepository


class Phase45Tests(unittest.TestCase):
    def setUp(self):
        self.path = Path(__file__).resolve().parents[1] / 'scenarios' / 'training.json'
        dijkstra = Dijkstra()
        self.service = ScenarioService(JsonScenarioRepository(), dijkstra,
                                       TowerPlanningService(Prim(), DepthFirstSearch()))
        self.config = ScenarioConfigurationService()
        self.raw = self.service.load_unplanned(str(self.path))
        self.values = {field[0]: str(field[2]) for field in self.config.fields(self.raw)}
        self.combat = CombatService()
        self.convoy = ConvoyService(dijkstra, self.combat)
        bridges = BridgeService()
        self.engine = SimulationEngine(SoldierService(), self.combat, self.convoy,
                                       GroundTransportService(dijkstra, self.combat, bridges), bridges)

    def prepare(self):
        self.config.apply(self.raw, self.values)
        self.service.prepare(self.raw)
        return self.raw

    def test_unplanned_state_and_validated_route(self):
        self.assertIs(self.raw.state, GameState.LOADED)
        self.assertFalse(self.raw.towers)
        self.assertIsNone(self.raw.defense_plan)
        self.assertEqual(self.raw.clock.current_time, 0)

    def test_override_k_and_d0_changes_plan_without_editing_json(self):
        original = self.path.read_bytes()
        self.values['config', '', 'max_towers'] = '1'
        self.values['config', '', 'reference_time'] = '1'
        scenario = self.prepare()
        self.assertEqual(len(scenario.towers), 1)
        self.assertEqual(list(scenario.towers), ['P1'])
        self.assertEqual(self.path.read_bytes(), original)
        self.assertEqual(scenario.defense_plan.stop_reason, 'Maximum tower count reached')

    def test_config_overrides_all_resources(self):
        overrides = {
            ('config', '', 'alpha'): '0.7', ('config', '', 'beta'): '0.4',
            ('budget', '', 'balance'): '1500', ('bridge', 'B1', 'required_workers'): '2',
            ('bridge', 'B1', 'reconstruction_time'): '8', ('helicopter', 'H1', 'max_uses'): '5',
            ('helicopter', 'H1', 'speed'): '15', ('helicopter', 'H1', 'cost'): '70',
        }
        self.values.update(overrides)
        scenario = self.prepare()
        self.assertEqual(scenario.configuration.alpha, .7)
        self.assertEqual(scenario.configuration.beta, .4)
        self.assertEqual(scenario.budget.balance, 1500)
        bridge = scenario.elevated_graph.get_edge('B1')
        self.assertEqual((bridge.required_workers, bridge.reconstruction_time), (2, 8))
        heli = scenario.get_helicopter('H1')
        self.assertEqual((heli.max_uses, heli.speed, heli.cost), (5, 15, 70))
        self.engine.start(scenario)
        soldier = self.engine.buy_soldier(scenario, SoldierType.SNIPER)
        flight = self.engine.request_air_transfer(scenario, 'H1', [soldier.id], 'B', 'P1')
        self.assertEqual(heli.get_remaining_uses(), 4)
        self.assertAlmostEqual(flight.current_segment.get_duration(), (25**2 + 5**2)**.5 / 15)
        self.assertEqual(scenario.budget.balance, 1130)
        self.engine.advance(scenario, 2)
        self.assertEqual(self.combat.effective_range(scenario, soldier, scenario.get_tower('P1')), 60)

    def test_invalid_values_are_atomic(self):
        old = self.raw.configuration
        budget = self.raw.budget
        self.values['budget', '', 'balance'] = '2000'
        for key, invalid in [(('config', '', 'max_towers'), '0'), (('config', '', 'reference_time'), '0'),
                             (('config', '', 'alpha'), '-1'), (('config', '', 'beta'), 'nan'),
                             (('bridge', 'B1', 'required_workers'), '1.5'),
                             (('helicopter', 'H1', 'speed'), '0'), (('helicopter', 'H1', 'cost'), '-3')]:
            with self.subTest(key=key):
                previous = self.values[key]
                self.values[key] = invalid
                with self.assertRaises(ValueError):
                    self.config.apply(self.raw, self.values)
                self.assertIs(self.raw.configuration, old)
                self.assertIs(self.raw.budget, budget)
                self.values[key] = previous

    def test_missing_and_unknown_field_rejected(self):
        self.values['unknown', '', 'x'] = '1'
        with self.assertRaises(ValueError):
            self.config.apply(self.raw, self.values)

    def test_configuration_locked_after_plan_and_start(self):
        scenario = self.prepare()
        with self.assertRaises(ValueError):
            self.config.apply(scenario, self.values)
        self.engine.start(scenario)
        with self.assertRaises(ValueError):
            self.config.apply(scenario, self.values)

    def test_round_scores_and_no_duplicate_coverage(self):
        self.values['config', '', 'max_towers'] = '5'
        scenario = self.prepare()
        plan = scenario.defense_plan
        self.assertEqual(list(scenario.towers), ['P2', 'P1'])
        self.assertEqual([r['selected'] for r in plan.selection_rounds], ['P2', 'P1', None])
        first = {r['id']: r for r in plan.selection_rounds[0]['evaluations']}
        self.assertAlmostEqual(first['P2']['score'], 70 / 2.3)
        self.assertNotIn('X', first)
        last = plan.selection_rounds[-1]['evaluations']
        self.assertEqual(last[0]['new_length'], 0)
        self.assertEqual(plan.get_total_coverage(scenario.maze_graph), 100)
        self.assertEqual(plan.stop_reason, 'No candidate adds new coverage')

    def test_disconnected_json_rejected_before_configuration(self):
        data = json.loads(self.path.read_text())
        data['maze_graph']['edges'] = []
        with tempfile.TemporaryDirectory() as directory:
            path = Path(directory) / 'invalid.json'
            path.write_text(json.dumps(data))
            with self.assertRaises(ValueError):
                self.service.load_unplanned(str(path))

    def test_last_decision_uses_snapshot_and_no_extra_damage(self):
        scenario = self.prepare()
        self.engine.start(scenario)
        original = self.convoy.last_decision
        self.assertEqual(original['weights']['C1'], (30, 0, 30))
        soldier = self.engine.buy_soldier(scenario, SoldierType.SNIPER)
        self.engine.request_ground_transfer(scenario, [soldier.id], 'B', 'P1', GroundMedium.MOTORCYCLE)
        self.engine.advance(scenario, 4)
        self.assertIs(self.convoy.last_decision, original)
        self.assertEqual(original['weights']['C1'], (30, 0, 30))
        hp = scenario.convoy.get_total_resistance()
        details = self.convoy.calculate_weight_details(scenario)
        self.assertEqual(details['C1'], (30, 750, 180))
        self.assertEqual(scenario.convoy.get_total_resistance(), hp)

    def test_dijkstra_decision_matches_selected_route_cost(self):
        scenario = self.prepare()
        self.engine.start(scenario)
        self.engine.advance(scenario, 30)
        decision = self.convoy.last_decision
        self.assertEqual(decision['origin'], 'A')
        self.assertEqual(decision['previous'], 'E')
        route = decision['selected']
        self.assertAlmostEqual(route.total_cost, sum(decision['weights'][e.id][2] for e in route.edges))
        self.assertIs(self.convoy.last_scenario, scenario)

    def test_bridge_config_used_by_reconstruction(self):
        self.values['bridge', 'B1', 'required_workers'] = '2'
        self.values['bridge', 'B1', 'reconstruction_time'] = '8'
        scenario = self.prepare()
        self.engine.start(scenario)
        bridge = scenario.elevated_graph.get_edge('B1')
        self.engine.bridges.complete_crossing(scenario, bridge)
        self.engine.bridges.complete_crossing(scenario, bridge)
        repair = next(iter(scenario.reconstructions.values()))
        self.engine.buy_soldier(scenario, SoldierType.INFANTRY)
        self.assertEqual(repair.state.value, 'pending')
        self.engine.buy_soldier(scenario, SoldierType.INFANTRY)
        self.assertEqual(repair.worker_count(), 2)
        self.engine.advance(scenario, 8)
        self.assertTrue(bridge.enabled)
        self.assertEqual(len(scenario.get_available_soldiers()), 2)
