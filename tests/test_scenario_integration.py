import unittest
from pathlib import Path
from math import hypot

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
from Modelos.enums.enemy_type import EnemyType
from Modelos.enums.game_result import GameResult
from Modelos.enums.game_state import GameState
from Modelos.enums.ground_medium import GroundMedium
from Modelos.enums.soldier_type import SoldierType
from Persistencia.json_scenario_repository import JsonScenarioRepository
from Vista.map_geometry import MapGeometry


class Phase6Tests(unittest.TestCase):
    def setUp(self):
        self.root = Path(__file__).resolve().parents[1] / 'scenarios'
        dijkstra = Dijkstra()
        self.service = ScenarioService(JsonScenarioRepository(), dijkstra,
                                       TowerPlanningService(Prim(), DepthFirstSearch()))
        self.config = ScenarioConfigurationService()
        self.combat = CombatService()
        self.convoy = ConvoyService(dijkstra, self.combat)
        bridges = BridgeService()
        self.engine = SimulationEngine(SoldierService(), self.combat, self.convoy,
                                       GroundTransportService(dijkstra, self.combat, bridges), bridges)

    def load(self, name):
        return self.service.load(str(self.root / (name + '.json')))

    def send(self, scenario, soldier, destination, medium=GroundMedium.MOTORCYCLE):
        return self.engine.request_ground_transfer(scenario, [soldier.id], 'B', destination, medium)

    def test_edit_convoy_counts_and_preserve_json(self):
        path = self.root / 'training.json'
        before = path.read_bytes()
        scenario = self.service.load_unplanned(str(path))
        values = {field[0]: str(field[2]) for field in self.config.fields(scenario)}
        values.update({('convoy', '', 'tank'): '4', ('convoy', '', 'truck'): '5', ('convoy', '', 'robot'): '8'})
        self.config.apply(scenario, values)
        self.service.prepare(scenario)
        self.assertEqual(len(scenario.convoy.units), 17)
        self.assertEqual(scenario.convoy.get_total_resistance(), 1700)
        self.assertEqual(sum(unit.get_reward() for unit in scenario.convoy.units.values()), 1500)
        self.assertEqual(path.read_bytes(), before)
        self.engine.start(scenario)
        with self.assertRaises(ValueError):
            self.config.apply(scenario, values)

    def test_invalid_convoy_configuration_is_atomic(self):
        scenario = self.service.load_unplanned(str(self.root / 'training.json'))
        values = {field[0]: str(field[2]) for field in self.config.fields(scenario)}
        previous = scenario.convoy
        for enemy_type in EnemyType:
            values['convoy', '', enemy_type.value] = '0'
        values['budget', '', 'balance'] = '5000'
        with self.assertRaises(ValueError):
            self.config.apply(scenario, values)
        self.assertIs(scenario.convoy, previous)
        self.assertEqual(scenario.budget.balance, 1000)
        for invalid in ('-1', '2.5', 'nan'):
            values['convoy', '', 'tank'] = invalid
            with self.assertRaises(ValueError):
                self.config.apply(scenario, values)
            self.assertIs(scenario.convoy, previous)

    def test_all_scenarios_load_and_lose_without_defense(self):
        for path in sorted(self.root.glob('*.json')):
            with self.subTest(path=path.name):
                scenario = self.service.load(str(path))
                self.assertGreater(len(scenario.towers), 0)
                self.assertLess(scenario.initial_convoy_route.total_cost, 300)
                self.engine.start(scenario)
                self.engine.advance(scenario, 300)
                self.assertIs(scenario.result, GameResult.DEFEAT)
                self.assertAlmostEqual(scenario.clock.current_time, scenario.initial_convoy_route.total_cost)

    def test_new_maps_have_consistent_corridor_lengths(self):
        for name in ('endurance', 'backtrack', 'strategic', 'bridge_test'):
            scenario = self.load(name)
            for edge in scenario.maze_graph.get_edges():
                self.assertAlmostEqual(edge.length, hypot(edge.vertex_a.x-edge.vertex_b.x, edge.vertex_a.y-edge.vertex_b.y))

    def test_endurance_with_real_defender(self):
        scenario = self.load('endurance')
        self.engine.start(scenario)
        soldier = self.engine.buy_soldier(scenario, SoldierType.INFANTRY)
        self.send(scenario, soldier, 'P1')
        self.engine.advance(scenario, 40)
        self.assertEqual([v.id for v in self.convoy.last_decision['selected'].get_vertices()], ['A', 'D', 'F', 'S'])
        self.engine.advance(scenario, 260)
        self.assertIs(scenario.result, GameResult.VICTORY_SURVIVAL)
        self.assertEqual(scenario.clock.current_time, 300)
        self.assertEqual(scenario.convoy.alive_count(), 15)

    def test_backtrack_avoided_with_real_defender(self):
        scenario = self.load('backtrack')
        self.engine.start(scenario)
        self.engine.advance(scenario, 31)
        soldier = self.engine.buy_soldier(scenario, SoldierType.INFANTRY)
        self.send(scenario, soldier, 'P1')
        self.engine.advance(scenario, 19)
        decision = self.convoy.last_decision
        self.assertEqual(decision['origin'], 'B2')
        self.assertEqual(decision['previous'], 'A')
        self.assertEqual([v.id for v in decision['original'].get_vertices()], ['B2', 'A', 'D', 'S'])
        self.assertEqual([v.id for v in decision['selected'].get_vertices()], ['B2', 'F', 'S'])
        self.assertIn('backtrack avoided', decision['reason'])
        self.assertGreater(decision['selected'].total_cost, decision['original'].total_cost)

    def test_bridge_crossing_wait_and_resume_real_transfers(self):
        scenario = self.load('bridge_test')
        self.engine.start(scenario)
        soldiers = [self.engine.buy_soldier(scenario, SoldierType.INFANTRY) for _ in range(6)]
        first = self.send(scenario, soldiers[0], 'P2')
        second = self.send(scenario, soldiers[1], 'P2')
        walker = self.send(scenario, soldiers[2], 'P2', GroundMedium.WALK)
        bridge = scenario.elevated_graph.get_edge('B1')
        self.engine.advance(scenario, 9)
        self.assertFalse(bridge.enabled)
        self.assertEqual(first.state.value, 'finished')
        self.assertEqual(second.state.value, 'finished')
        self.assertEqual(bridge.current_resistance, 0)
        self.engine.advance(scenario, 1)
        self.assertTrue(walker.is_stopped())
        self.assertEqual(walker.current_vertex.id, 'P1')
        self.assertEqual(scenario.get_tower('P2').reservation_count(), 1)
        with self.assertRaisesRegex(ValueError, 'No valid ground route'):
            self.send(scenario, soldiers[5], 'P3')
        self.assertTrue(soldiers[5].is_available())
        self.engine.advance(scenario, 29)
        self.assertTrue(bridge.enabled)
        self.assertIs(walker.current_segment.edge, bridge)
        self.engine.advance(scenario, 16)
        self.assertEqual(walker.state.value, 'finished')
        self.assertEqual([e.id for e in walker.completed_edges], ['R1', 'B1'])
        self.assertEqual(bridge.current_resistance, 2)
        self.assertEqual(scenario.get_tower('P2').occupant_count(), 3)

    def test_existing_crossing_can_finish_after_collapse(self):
        scenario = self.load('bridge_test')
        bridge = scenario.elevated_graph.get_edge('B1')
        bridge.current_resistance = 1
        self.engine.start(scenario)
        first = self.engine.buy_soldier(scenario, SoldierType.INFANTRY)
        second = self.engine.buy_soldier(scenario, SoldierType.INFANTRY)
        self.send(scenario, first, 'P2')
        self.engine.advance(scenario, 1)
        transfer = self.send(scenario, second, 'P2')
        self.engine.advance(scenario, 8)
        self.assertFalse(bridge.enabled)
        self.assertIs(transfer.current_segment.edge, bridge)
        self.engine.advance(scenario, 1)
        self.assertEqual(transfer.state.value, 'finished')
        self.assertEqual(bridge.current_resistance, 0)

    def test_training_detour_uses_distinct_edges(self):
        scenario = self.load('training')
        self.engine.start(scenario)
        bridge = scenario.elevated_graph.get_edge('B1')
        self.engine.bridges.complete_crossing(scenario, bridge)
        self.engine.bridges.complete_crossing(scenario, bridge)
        soldier = self.engine.buy_soldier(scenario, SoldierType.INFANTRY)
        # This first purchase becomes the repair worker; recruit another.
        soldier = self.engine.buy_soldier(scenario, SoldierType.INFANTRY)
        transfer = self.send(scenario, soldier, 'P2')
        self.assertEqual([e.id for e in transfer.route.edges], ['R1', 'R4', 'R2'])
        self.engine.advance(scenario, 19)
        messages = [m for _, m in scenario.history if m.startswith('Transfer ' + transfer.id)]
        self.assertTrue(any('entered R4' in message for message in messages))
        self.assertFalse(any('entered B1' in message for message in messages))
        self.assertEqual(transfer.state.value, 'finished')
        self.assertEqual([e.id for e in transfer.completed_edges], ['R1', 'R4', 'R2'])

    def test_strategic_map_supports_infantry_and_other_specialties(self):
        scenario = self.load('strategic')
        self.assertEqual(len(scenario.towers), 6)
        self.assertEqual(len(scenario.convoy.units), 38)
        self.engine.start(scenario)
        soldier = self.engine.buy_soldier(scenario, SoldierType.INFANTRY)
        self.send(scenario, soldier, 'P1')
        self.engine.advance(scenario, 30)
        self.assertLess(scenario.convoy.get_total_resistance(), 12*200 + 10*100 + 16*50)

    def test_overlapping_road_offsets_preserve_coordinates(self):
        scenario = self.load('training')
        geometry = MapGeometry()
        offsets = geometry.offsets(scenario.elevated_graph.get_edges(), lambda v: (v.x*5,v.y*5))
        bridge = scenario.elevated_graph.get_edge('B1')
        road = scenario.elevated_graph.get_edge('R4')
        self.assertNotIn(bridge, offsets)
        self.assertIn(road, offsets)
        a, b = (150,75),(500,75)
        self.assertEqual(geometry.point(a,b,0,offsets[road]), a)
        self.assertEqual(geometry.point(a,b,1,offsets[road]), b)
        self.assertNotEqual(geometry.point(a,b,.5,offsets[road])[1], 75)
        self.assertEqual(road.get_midpoint(), (65,15))

    def test_overlaps_require_shared_length_not_only_endpoint(self):
        self.assertFalse(MapGeometry.overlaps((0,0),(10,0),(10,0),(20,0)))
        self.assertFalse(MapGeometry.overlaps((0,0),(10,0),(5,-5),(5,5)))
        self.assertTrue(MapGeometry.overlaps((0,0),(10,0),(8,0),(3,0)))
