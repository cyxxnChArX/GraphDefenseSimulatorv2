import unittest
from pathlib import Path

from Business.algorithms.depth_first_search import DepthFirstSearch
from Business.algorithms.dijkstra import Dijkstra
from Business.algorithms.prim import Prim
from Business.services.bridge_service import BridgeService
from Business.services.combat_service import CombatService
from Business.services.convoy_service import ConvoyService
from Business.services.ground_transport_service import GroundTransportService
from Business.services.scenario_service import ScenarioService
from Business.services.soldier_service import SoldierService
from Business.services.tower_planning_service import TowerPlanningService
from Business.simulation.simulation_engine import SimulationEngine
from Modelos.enums.event_type import EventType
from Modelos.enums.game_result import GameResult
from Modelos.enums.game_state import GameState
from Modelos.enums.ground_medium import GroundMedium
from Modelos.enums.soldier_state import SoldierState
from Modelos.enums.soldier_type import SoldierType
from Modelos.enums.transfer_state import TransferState
from Persistencia.json_scenario_repository import JsonScenarioRepository


class SimulationTests(unittest.TestCase):
    def setUp(self):
        dijkstra = Dijkstra()
        service = ScenarioService(JsonScenarioRepository(), dijkstra,
                                  TowerPlanningService(Prim(), DepthFirstSearch()))
        self.scenario = service.load(str(Path(__file__).resolve().parents[1] / 'scenarios' / 'training.json'))
        self.combat = CombatService()
        self.convoy = ConvoyService(dijkstra, self.combat)
        self.bridges = BridgeService()
        self.ground = GroundTransportService(dijkstra, self.combat, self.bridges)
        self.engine = SimulationEngine(SoldierService(), self.combat, self.convoy, self.ground, self.bridges)
        self.engine.start(self.scenario)

    def buy(self, kind=SoldierType.INFANTRY):
        return self.engine.buy_soldier(self.scenario, kind)

    def send(self, soldiers, origin='B', destination='P1', medium=GroundMedium.MOTORCYCLE):
        return self.engine.request_ground_transfer(self.scenario, [s.id for s in soldiers], origin, destination, medium)

    def advance(self, seconds):
        self.engine.advance(self.scenario, seconds)

    def test_buy_and_reject_insufficient_budget(self):
        self.buy(SoldierType.ARTILLERY)
        self.buy(SoldierType.ARTILLERY)
        with self.assertRaises(ValueError):
            self.buy()
        self.assertEqual(self.scenario.budget.balance, 0)
        self.assertEqual(len(self.scenario.soldiers), 2)
        self.assertTrue(all(s.position is self.scenario.base for s in self.scenario.soldiers.values()))

    def test_transfer_reservations_and_arrival(self):
        a, b, c, d = [self.buy() for _ in range(4)]
        transfer = self.send([a, b])
        self.send([c], medium=GroundMedium.WALK)
        tower = self.scenario.towers['P1']
        with self.assertRaises(ValueError):
            self.send([d])
        self.assertEqual(tower.get_available_capacity(), 0)
        self.assertEqual(d.state, SoldierState.AVAILABLE)
        self.assertIsNone(a.position)
        self.advance(4)
        self.assertEqual(transfer.state, TransferState.FINISHED)
        self.assertEqual(tower.occupant_count(), 2)
        self.assertEqual(tower.reservation_count(), 1)
        self.advance(6)
        self.assertEqual(tower.occupant_count(), 3)
        self.assertEqual(tower.reservation_count(), 0)

    def test_invalid_transfer_is_atomic(self):
        soldier = self.buy()
        with self.assertRaises(ValueError):
            self.send([soldier], destination='X')
        self.assertEqual(len(self.scenario.transfers), 0)
        self.assertEqual(soldier.state, SoldierState.AVAILABLE)
        self.assertIs(soldier.position, self.scenario.base)
        self.assertEqual(sum(t.reservation_count() for t in self.scenario.towers.values()), 0)

    def test_damage_estimate_does_not_change_hp(self):
        soldier = self.buy(SoldierType.SNIPER)
        self.send([soldier])
        self.advance(4)
        hp = self.scenario.convoy.get_total_resistance()
        edge = self.scenario.maze_graph.get_edge('C1')
        self.assertAlmostEqual(self.convoy.potential_damage(self.scenario, edge), 750)
        self.assertAlmostEqual(self.convoy.calculate_weights(self.scenario)['C1'], 180)
        self.assertEqual(self.scenario.convoy.get_total_resistance(), hp)
        self.assertEqual(edge.get_travel_time(), 30)

    def test_sniper_weakest_target_and_unique_reward(self):
        soldier = self.buy(SoldierType.SNIPER)
        self.send([soldier])
        self.advance(5)
        self.assertEqual(self.scenario.convoy.eliminated_count(), 0)
        self.advance(1)
        robots = sorted((u for u in self.scenario.convoy.units.values() if u.get_max_resistance() == 50), key=lambda u: u.id)
        self.assertFalse(robots[0].is_alive())
        self.assertTrue(robots[1].is_alive())
        self.assertEqual(self.scenario.budget.balance, 750)
        self.advance(2)
        self.assertEqual(self.scenario.budget.balance, 800)
        self.assertEqual(robots[0].claim_reward(), 0)

    def test_artillery_hits_all_live_units(self):
        self.scenario.configuration.beta = 1
        soldier = self.buy(SoldierType.ARTILLERY)
        self.send([soldier])
        self.advance(9)
        self.assertEqual(self.scenario.convoy.alive_count(), 1)
        self.assertEqual(self.scenario.convoy.get_total_resistance(), 100)
        self.assertEqual(self.scenario.budget.balance, 700)

    def test_convoy_motion_and_defeat_without_defense(self):
        self.advance(10)
        self.assertEqual(self.scenario.convoy.get_position(10), (15, 30))
        self.advance(200)
        self.assertEqual(self.scenario.result, GameResult.DEFEAT)
        self.assertEqual(self.scenario.clock.current_time, 100)
        self.assertTrue(self.scenario.event_agenda.is_empty())

    def test_reactive_route_uses_new_defenses_at_vertex(self):
        self.scenario.configuration.alpha = 4
        soldier = self.buy(SoldierType.SNIPER)
        self.send([soldier], destination='P2')
        # Prevent real attacks to isolate route selection while retaining active danger.
        self.advance(9)
        self.scenario.event_agenda.cancel_by_reference(EventType.SOLDIER_ATTACK, soldier.id)
        self.assertEqual(self.scenario.convoy.current_segment.edge.id, 'C1')
        self.advance(21)
        self.assertEqual(self.scenario.convoy.current_vertex.id, 'A')
        self.assertEqual(self.scenario.convoy.current_segment.edge.id, 'C4')
        self.assertEqual(self.scenario.convoy.current_segment.get_duration(), 30)

    def test_bridge_wear_two_passengers_only_once(self):
        a, b = self.buy(), self.buy()
        self.send([a, b], destination='P2')
        self.advance(9)
        self.assertEqual(self.scenario.elevated_graph.get_edge('B1').current_resistance, 1)

    def test_stopped_transfer_retries_after_reconstruction(self):
        graph = self.scenario.elevated_graph
        graph.get_edge('R3').enabled = False
        graph.get_edge('R4').enabled = False
        bridge = graph.get_edge('B1')
        bridge.wear()
        a, b, worker = self.buy(), self.buy(), self.buy()
        self.send([a], destination='P2')
        self.advance(1)
        # Walking soldier arrives at P1 after the motorcycle has collapsed the bridge.
        transfer = self.send([b], destination='P2', medium=GroundMedium.WALK)
        self.advance(10)
        self.assertTrue(bridge.is_destroyed())
        self.assertEqual(transfer.state, TransferState.STOPPED)
        self.assertEqual(worker.state, SoldierState.REBUILDING)
        self.assertEqual(self.scenario.towers['P2'].reservation_count(), 1)
        self.advance(10)
        self.assertTrue(bridge.enabled)
        self.assertEqual(worker.state, SoldierState.AVAILABLE)
        self.assertEqual(transfer.state, TransferState.IN_PROGRESS)
        self.advance(16)
        self.assertEqual(transfer.state, TransferState.FINISHED)
        self.assertEqual(self.scenario.towers['P2'].occupant_count(), 2)

    def test_attack_wins_at_same_time_as_exit(self):
        self.scenario.configuration.alpha = 0
        self.scenario.configuration.beta = 10
        units = self.scenario.convoy.get_alive_units()
        for unit in units[1:]:
            unit.receive_damage(unit.current_resistance)
        units[0].current_resistance = 10
        soldier = self.buy(SoldierType.SNIPER)
        self.send([soldier])
        self.advance(4)
        self.combat.deactivate(self.scenario, soldier)
        soldier.schedule_next_attack(100)
        self.scenario.event_agenda.schedule(100, EventType.SOLDIER_ATTACK, soldier.id)
        self.advance(100)
        self.assertEqual(self.scenario.result, GameResult.VICTORY_ELIMINATION)
        self.assertEqual(self.scenario.clock.current_time, 100)

    def test_survival_at_time_limit(self):
        # Make the already scheduled initial segment end beyond the deadline.
        scenario = self.scenario
        scenario.event_agenda.clear()
        scenario.convoy.current_segment.end_time = 400
        scenario.event_agenda.schedule(400, EventType.CONVOY_SEGMENT_END)
        scenario.event_agenda.schedule(300, EventType.TIME_LIMIT)
        self.advance(500)
        self.assertEqual(scenario.result, GameResult.VICTORY_SURVIVAL)
        self.assertEqual(scenario.clock.current_time, 300)

    def test_no_updates_after_finish(self):
        self.advance(200)
        self.advance(100)
        self.assertEqual(self.scenario.clock.current_time, 100)
        with self.assertRaises(ValueError):
            self.buy()
        self.assertEqual(self.scenario.state, GameState.FINISHED)


if __name__ == '__main__':
    unittest.main()
