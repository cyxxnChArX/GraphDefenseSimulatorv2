import unittest
from math import hypot
from pathlib import Path

from Business.algorithms.depth_first_search import DepthFirstSearch
from Business.algorithms.dijkstra import Dijkstra
from Business.algorithms.prim import Prim
from Business.services.air_transport_service import AirTransportService
from Business.services.bridge_service import BridgeService
from Business.services.combat_service import CombatService
from Business.services.convoy_service import ConvoyService
from Business.services.ground_transport_service import GroundTransportService
from Business.services.scenario_service import ScenarioService
from Business.services.soldier_service import SoldierService
from Business.services.tower_planning_service import TowerPlanningService
from Business.simulation.simulation_engine import SimulationEngine
from Modelos.enums.flight_state import FlightState
from Modelos.enums.game_state import GameState
from Modelos.enums.game_result import GameResult
from Modelos.enums.reconstruction_state import ReconstructionState
from Modelos.enums.ground_medium import GroundMedium
from Modelos.enums.soldier_state import SoldierState
from Modelos.enums.soldier_type import SoldierType
from Modelos.movement.helicopter import Helicopter
from Modelos.units.tower import Tower
from Persistencia.json_scenario_repository import JsonScenarioRepository


class AirTransportTests(unittest.TestCase):
    def setUp(self):
        dijkstra = Dijkstra()
        loader = ScenarioService(JsonScenarioRepository(), dijkstra,
                                 TowerPlanningService(Prim(), DepthFirstSearch()))
        path = Path(__file__).resolve().parents[1] / 'scenarios' / 'training.json'
        self.scenario = loader.load(str(path))
        self.combat = CombatService()
        self.bridges = BridgeService()
        self.air = AirTransportService(self.combat)
        self.engine = SimulationEngine(
            SoldierService(), self.combat, ConvoyService(dijkstra, self.combat),
            GroundTransportService(dijkstra, self.combat, self.bridges),
            self.bridges, self.air,
        )
        self.helicopter = self.scenario.get_helicopter('H1')
        self.p1 = self.scenario.get_tower('P1')
        self.p2 = self.scenario.get_tower('P2')
        self.engine.start(self.scenario)

    def buy(self, count, kind=SoldierType.INFANTRY):
        return [self.engine.buy_soldier(self.scenario, kind) for _ in range(count)]

    def fly(self, soldiers, origin='B', destination='P1', helicopter='H1'):
        return self.engine.request_air_transfer(
            self.scenario, helicopter, [soldier.id for soldier in soldiers], origin, destination
        )

    def ground(self, soldiers, origin='B', destination='P1'):
        return self.engine.request_ground_transfer(
            self.scenario, [soldier.id for soldier in soldiers], origin, destination,
            GroundMedium.MOTORCYCLE,
        )

    def advance(self, seconds):
        self.engine.advance(self.scenario, seconds)

    def arrive(self, flight):
        self.advance(flight.current_segment.end_time - self.scenario.clock.current_time)

    def add_helicopter(self, id='H2', position=None):
        if position is None:
            position = self.scenario.base
        helicopter = Helicopter(id, 10, 120, 3, position)
        self.scenario.register_helicopter(helicopter)
        return helicopter

    def test_flight_duration_cost_and_positions(self):
        soldiers = self.buy(1)
        flight = self.fly(soldiers)
        duration = hypot(25, 5) / self.helicopter.speed
        self.assertAlmostEqual(flight.current_segment.get_duration(), duration)
        self.assertEqual(self.scenario.budget.balance, 780)
        self.assertEqual(self.helicopter.uses, 1)
        self.assertFalse(self.helicopter.is_available())
        self.assertIsNone(soldiers[0].position)
        self.assertEqual(soldiers[0].state, SoldierState.IN_TRANSIT)
        self.assertIsNone(soldiers[0].next_attack)
        self.assertEqual(self.p1.reservation_count(), 1)
        self.advance(duration / 2)
        self.assertEqual(flight.get_position(self.scenario.clock.current_time), (17.5, 12.5))
        self.arrive(flight)
        self.assertEqual(flight.state, FlightState.FINISHED)
        self.assertIs(soldiers[0].position, self.p1.position)
        self.assertEqual(soldiers[0].state, SoldierState.IN_TOWER)
        self.assertAlmostEqual(soldiers[0].next_attack, duration + 1)
        self.assertEqual(self.p1.reservation_count(), 0)
        self.assertTrue(self.helicopter.is_available())
        self.assertIs(self.helicopter.position, self.p1.position)

    def test_four_passengers_distribute_to_next_tower(self):
        soldiers = self.buy(4)
        flight = self.fly(soldiers)
        self.assertEqual(self.p1.reservation_count(), 3)
        self.arrive(flight)
        self.assertEqual(self.p1.occupant_count(), 3)
        self.assertEqual(flight.state, FlightState.DISTRIBUTING)
        self.assertEqual(flight.get_passengers(), soldiers[3:])
        self.assertEqual(self.p2.reservation_count(), 1)
        self.assertIs(flight.current_segment.destination, self.p2.position)
        self.arrive(flight)
        self.assertEqual(flight.state, FlightState.FINISHED)
        self.assertEqual(self.p2.occupant_count(), 1)
        self.assertEqual(self.helicopter.uses, 1)
        self.assertEqual(self.scenario.budget.balance, 480)
        self.assertEqual(self.p2.reservation_count(), 0)

    def test_surplus_returns_to_base_when_towers_full(self):
        soldiers = self.buy(8)
        self.scenario.budget.credit(300)
        self.ground(soldiers[:2])
        self.ground(soldiers[2:3])
        self.ground(soldiers[3:5], destination='P2')
        self.ground(soldiers[5:6], destination='P2')
        flight = self.fly(soldiers[6:])
        self.assertEqual(self.p1.reservation_count(), 3)
        self.arrive(flight)
        self.assertEqual(flight.state, FlightState.RETURNING)
        self.assertIs(flight.current_segment.destination, self.scenario.base)
        self.arrive(flight)
        self.assertEqual(flight.state, FlightState.FINISHED)
        for soldier in soldiers[6:]:
            self.assertIs(soldier.position, self.scenario.base)
            self.assertEqual(soldier.state, SoldierState.AVAILABLE)
        self.assertEqual(self.helicopter.uses, 1)
        self.assertEqual(self.scenario.budget.balance, 380)

    def test_concurrent_flights_and_ground_share_capacity(self):
        soldiers = self.buy(5)
        second = self.add_helicopter()
        self.ground(soldiers[:1])
        first_flight = self.fly(soldiers[1:3])
        second_flight = self.fly(soldiers[3:], helicopter=second.id)
        self.assertEqual(self.p1.reservation_count(), 3)
        self.arrive(first_flight)
        self.assertEqual(self.p1.occupant_count(), 2)
        self.assertEqual(self.p1.reservation_count(), 1)
        self.assertEqual(second_flight.state, FlightState.DISTRIBUTING)
        self.assertEqual(self.p2.reservation_count(), 2)
        self.arrive(second_flight)
        self.assertEqual(self.p1.occupant_count(), 3)
        self.assertEqual(self.p2.occupant_count(), 2)
        self.assertEqual(self.p1.reservation_count() + self.p2.reservation_count(), 0)

    def test_distant_pickup_reserves_soldier_until_boarding(self):
        self.helicopter.position = self.p2.position
        soldier = self.buy(1)[0]
        flight = self.fly([soldier])
        self.assertEqual(flight.state, FlightState.PICKUP)
        self.assertIs(soldier.position, self.scenario.base)
        self.assertEqual(soldier.state, SoldierState.RESERVED_FLIGHT)
        with self.assertRaises(ValueError):
            self.ground([soldier])
        self.arrive(flight)
        self.assertEqual(flight.state, FlightState.TO_DESTINATION)
        self.assertIsNone(soldier.position)
        self.arrive(flight)
        self.assertIs(soldier.position, self.p1.position)

    def test_pickup_from_tower_stops_attack_only_when_boarded(self):
        soldier = self.buy(1, SoldierType.SNIPER)[0]
        self.ground([soldier])
        self.advance(4)
        flight = self.fly([soldier], origin='P1', destination='B')
        self.assertEqual(soldier.state, SoldierState.RESERVED_FLIGHT)
        self.assertIn(soldier.id, self.p1.occupants)
        self.assertIsNotNone(soldier.next_attack)
        self.arrive(flight)
        self.assertIsNone(soldier.next_attack)
        self.assertNotIn(soldier.id, self.p1.occupants)
        self.assertIsNone(soldier.position)
        self.arrive(flight)
        self.assertIs(soldier.position, self.scenario.base)
        self.assertEqual(soldier.state, SoldierState.AVAILABLE)

    def test_invalid_requests_leave_state_unchanged(self):
        soldiers = self.buy(5)
        balance = self.scenario.budget.balance
        events = self.scenario.event_agenda.event_count()
        cases = [
            ('H1', [], 'B', 'P1'),
            ('H1', [s.id for s in soldiers], 'B', 'P1'),
            ('H1', [soldiers[0].id] * 2, 'B', 'P1'),
            ('H1', ['unknown'], 'B', 'P1'),
            ('H1', [soldiers[0].id], 'P2', 'P1'),
            ('H1', [soldiers[0].id], 'B', 'B'),
            ('H1', [soldiers[0].id], 'B', 'unknown'),
            ('unknown', [soldiers[0].id], 'B', 'P1'),
        ]
        for helicopter, ids, origin, destination in cases:
            with self.subTest(ids=ids, origin=origin, destination=destination):
                with self.assertRaises(ValueError):
                    self.engine.request_air_transfer(self.scenario, helicopter, ids, origin, destination)
        self.assertEqual(self.scenario.budget.balance, balance)
        self.assertEqual(self.helicopter.uses, 0)
        self.assertEqual(len(self.scenario.flights), 0)
        self.assertEqual(self.p1.reservation_count(), 0)
        self.assertEqual(self.scenario.event_agenda.event_count(), events)
        for soldier in soldiers:
            self.assertEqual(soldier.state, SoldierState.AVAILABLE)

    def test_insufficient_budget_and_busy_helicopter(self):
        soldiers = self.buy(2)
        self.scenario.budget.debit(800)
        with self.assertRaises(ValueError):
            self.fly(soldiers[:1])
        self.assertEqual(self.scenario.budget.balance, 0)
        self.assertEqual(self.helicopter.uses, 0)
        self.scenario.budget.credit(300)
        self.fly(soldiers[:1])
        with self.assertRaises(ValueError):
            self.fly(soldiers[1:])
        self.assertEqual(self.scenario.budget.balance, 180)
        self.assertEqual(self.helicopter.uses, 1)

    def test_last_use_finishes_all_legs(self):
        self.helicopter.max_uses = 1
        soldiers = self.buy(4)
        flight = self.fly(soldiers)
        self.arrive(flight)
        self.arrive(flight)
        self.assertEqual(flight.state, FlightState.FINISHED)
        self.assertEqual(self.helicopter.get_remaining_uses(), 0)
        self.assertFalse(self.helicopter.is_available())
        with self.assertRaises(ValueError):
            self.fly([soldiers[-1]], origin='P2', destination='B')

    def test_air_travel_ignores_destroyed_ground_connections(self):
        for edge in self.scenario.elevated_graph.edges.values():
            edge.enabled = False
        soldier = self.buy(1)[0]
        with self.assertRaises(ValueError):
            self.ground([soldier], destination='P2')
        flight = self.fly([soldier], destination='P2')
        self.arrive(flight)
        self.assertIs(soldier.position, self.p2.position)

    def test_new_capacity_at_arrival_is_used(self):
        soldiers = self.buy(4)
        self.ground(soldiers[:2])
        self.advance(4)
        flight = self.fly(soldiers[2:])
        self.assertEqual(self.p1.reservation_count(), 1)
        self.ground(soldiers[:1], origin='P1', destination='B')
        self.arrive(flight)
        self.assertEqual(flight.state, FlightState.FINISHED)
        self.assertEqual(self.p1.occupant_count(), 3)
        self.assertEqual(self.p1.reservation_count(), 0)

    def test_nearest_tower_tie_by_identifier(self):
        # Use a third tower only in this isolated test of the selection rule.
        p3 = Tower(self.scenario.elevated_graph.get_vertex('P3'))
        p3.position.x = 30
        p3.position.y = 55
        self.scenario.towers[p3.id] = p3
        self.assertEqual(self.air.distance(self.p1.position, self.p2.position), 40)
        self.assertEqual(self.air.distance(self.p1.position, p3.position), 40)
        self.assertIs(self.air.find_nearest_tower(self.scenario, self.p1.position), self.p2)

    def test_return_to_base_can_start_pending_bridge_reconstruction(self):
        soldiers = self.buy(2)
        bridge = self.scenario.elevated_graph.get_edge('B1')
        bridge.current_resistance = 1
        self.ground(soldiers, destination='P2')
        self.advance(9)
        self.assertTrue(bridge.is_destroyed())
        repair = next(iter(self.scenario.reconstructions.values()))
        self.assertEqual(repair.state, ReconstructionState.PENDING)
        flight = self.fly(soldiers[:1], origin='P2', destination='B')
        self.arrive(flight)
        self.arrive(flight)
        self.assertEqual(repair.state, ReconstructionState.IN_PROGRESS)
        self.assertEqual(soldiers[0].state, SoldierState.REBUILDING)
        self.advance(bridge.reconstruction_time)
        self.assertTrue(bridge.enabled)
        self.assertEqual(soldiers[0].state, SoldierState.AVAILABLE)

    def test_complete_game_with_air_and_ground_transport(self):
        soldiers = self.buy(2, SoldierType.SNIPER)
        flight = self.fly(soldiers[:1])
        transfer = self.ground(soldiers[1:], destination='P2')
        self.advance(300)
        self.assertEqual(flight.state, FlightState.FINISHED)
        self.assertTrue(transfer.is_at_destination())
        self.assertEqual(self.scenario.result, GameResult.VICTORY_ELIMINATION)
        self.assertEqual(self.scenario.convoy.alive_count(), 0)
        self.assertEqual(self.scenario.budget.balance, 630)
        self.assertAlmostEqual(self.scenario.clock.current_time, hypot(25, 5) / 10 + 16)

    def test_flight_stops_when_game_finishes(self):
        self.helicopter.speed = 0.01
        flight = self.fly(self.buy(1))
        self.advance(200)
        self.assertEqual(self.scenario.state, GameState.FINISHED)
        self.assertEqual(self.scenario.clock.current_time, 100)
        position = flight.get_position(self.scenario.clock.current_time)
        self.advance(1000)
        self.assertEqual(flight.get_position(self.scenario.clock.current_time), position)
        self.assertEqual(flight.state, FlightState.TO_DESTINATION)
        self.assertTrue(self.scenario.event_agenda.is_empty())


if __name__ == '__main__':
    unittest.main()
