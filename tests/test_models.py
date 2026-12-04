import unittest
from Modelos import (
    Bridge,
    Configuration,
    Convoy,
    Corridor,
    DefensePlan,
    ElevatedConnection,
    ElevatedPosition,
    ElevatedPositionType,
    EnemyType,
    EnemyUnit,
    EventType,
    Flight,
    FlightState,
    GameResult,
    GameState,
    Graph,
    GraphType,
    GroundMedium,
    GroundTransfer,
    Helicopter,
    MazePosition,
    MazePositionType,
    MovementSegment,
    Reconstruction,
    Route,
    Scenario,
    Soldier,
    SoldierType,
    Tower,
    TransferState,
)


class ModelTests(unittest.TestCase):
    def setUp(self):
        self.ge = Graph(GraphType.ELEVATED)
        self.base = ElevatedPosition('B', 1, 1, ElevatedPositionType.BASE)
        self.p = ElevatedPosition('P', 5, 1, ElevatedPositionType.CANDIDATE, 10, 3)
        self.q = ElevatedPosition('Q', 9, 1, ElevatedPositionType.CANDIDATE, 10, 0)
        for vertex in (self.base, self.p, self.q):
            self.ge.add_vertex(vertex)
        self.bridge = Bridge('P1', self.base, self.p, 4, 2, 2, 5, 1)
        self.road = ElevatedConnection('R1', self.p, self.q, 4, 2)
        self.ge.add_edge(self.bridge)
        self.ge.add_edge(self.road)
        self.gm = Graph(GraphType.MAZE)
        self.entry = MazePosition('E', 1, 2, MazePositionType.ENTRY)
        self.exit = MazePosition('X', 9, 2, MazePositionType.EXIT)
        self.gm.add_vertex(self.entry)
        self.gm.add_vertex(self.exit)
        self.corridor = Corridor('C1', self.entry, self.exit, 8, 2)
        self.gm.add_edge(self.corridor)
        self.enemy = EnemyUnit('E1', EnemyType.TANK)
        self.convoy = Convoy(self.entry, [self.enemy])
        self.scenario = Scenario('Test', self.ge, self.gm, Configuration(2, 10, 0.5, 0.1), self.convoy, 1000)
        self.soldiers = [Soldier(f'S{i}', SoldierType.INFANTRY, self.base) for i in range(4)]
        for soldier in self.soldiers:
            self.scenario.register_soldier(soldier)

    def test_shared_edge_and_bridge(self):
        self.assertIs(self.base.adjacencies[0], self.p.adjacencies[0])
        self.assertIs(self.ge.get_edge('P1'), self.bridge)
        self.assertIs(self.bridge.get_neighbor(self.p), self.base)
        self.assertEqual(self.bridge.get_midpoint(), (3, 1))
        self.assertFalse(self.bridge.wear())
        self.assertTrue(self.bridge.wear())
        self.assertFalse(self.p.adjacencies[0].can_traverse(GroundMedium.WALK))
        self.assertFalse(self.bridge.wear())
        self.assertEqual(self.bridge.current_resistance, 0)
        self.bridge.restore()
        self.assertTrue(self.bridge.can_traverse(GroundMedium.MOTORCYCLE))
        self.assertEqual(self.ge.edge_count(), 2)

    def test_invalid_graph_and_duplicate_edges(self):
        with self.assertRaises(ValueError):
            self.ge.add_edge(ElevatedConnection('R2', self.p, self.base, 2, 1))
        with self.assertRaises(ValueError):
            self.ge.add_vertex(self.entry)
        with self.assertRaises(ValueError):
            self.ge.add_edge(ElevatedConnection('R2', self.base, ElevatedPosition('U', 2, 2, 'transit'), 1, 1))
        self.assertEqual(self.ge.edge_count(), 2)

    def test_tower_reservations(self):
        tower = Tower(self.p)
        self.scenario.register_tower(tower)
        self.assertTrue(tower.reserve_spaces(self.soldiers[:2], 'T1'))
        self.assertFalse(tower.reserve_spaces(self.soldiers[2:], 'T2'))
        self.assertFalse(tower.enter_soldier(self.soldiers[0], 'wrong'))
        self.assertTrue(tower.enter_soldier(self.soldiers[0], 'T1'))
        self.assertEqual(tower.get_available_capacity(), 1)
        self.assertTrue(tower.cancel_reservation('S1', 'T1'))
        self.assertEqual(tower.get_available_capacity(), 2)

    def test_budget(self):
        budget = self.scenario.budget
        self.assertTrue(budget.reserve('F1', 300))
        self.assertFalse(budget.debit(800))
        self.assertEqual(budget.get_available_balance(), 700)
        self.assertTrue(budget.confirm_reservation('F1'))
        self.assertEqual(budget.balance, 700)
        self.assertFalse(budget.confirm_reservation('F1'))
        budget.credit(100)
        self.assertEqual(budget.balance, 800)

    def test_enemy_reward(self):
        self.assertEqual(self.enemy.claim_reward(), 0)
        self.assertFalse(self.enemy.receive_damage(50))
        self.assertTrue(self.enemy.receive_damage(200))
        self.assertFalse(self.enemy.receive_damage(1))
        self.assertEqual(self.enemy.claim_reward(), 150)
        self.assertEqual(self.enemy.claim_reward(), 0)
        self.assertTrue(self.convoy.is_eliminated())

    def test_route_and_convoy(self):
        route = Route(self.entry, [self.corridor], 4)
        self.convoy.assign_route(route)
        self.convoy.start_segment(MovementSegment(self.entry, self.exit, self.corridor, 0, 4))
        self.assertEqual(self.convoy.get_position(2), (5, 2))
        self.convoy.finish_segment()
        self.assertIs(self.convoy.previous_vertex, self.entry)
        self.assertIs(self.convoy.current_vertex, self.exit)
        self.assertIsNone(self.convoy.route)

    def test_ground_transfer_replanning(self):
        route = Route(self.base, [self.bridge, self.road], 4)
        transfer = GroundTransfer('T1', GroundMedium.MOTORCYCLE, self.soldiers[:2], self.base, self.q, route)
        transfer.start_segment(MovementSegment(self.base, self.p, self.bridge, 0, 2))
        self.bridge.wear()
        self.bridge.wear()
        transfer.finish_segment()  # An existing crossing may finish.
        self.road.enabled = False
        transfer.mark_stopped()
        self.assertTrue(transfer.is_stopped())
        self.road.enabled = True
        transfer.assign_route(Route(self.p, [self.road], 2))
        transfer.start_segment(MovementSegment(self.p, self.q, self.road, 5, 7))
        transfer.finish_segment()
        transfer.mark_finished()
        self.assertEqual(transfer.state, TransferState.FINISHED)

    def test_flight(self):
        helicopter = Helicopter('H1', 2, 100, 2, self.base)
        flight = Flight('F1', helicopter, self.soldiers, self.base, self.p)
        helicopter.occupy()
        helicopter.register_use()
        flight.board(self.soldiers)
        flight.start_segment(MovementSegment(self.base, self.p, None, 0, 2))
        self.assertEqual(flight.get_position(1), (3, 1))
        flight.finish_segment()
        self.assertEqual(len(flight.disembark(3)), 3)
        flight.state = FlightState.DISTRIBUTING
        flight.start_segment(MovementSegment(self.p, self.q, None, 2, 4))
        flight.finish_segment()
        self.assertEqual(len(flight.disembark(1)), 1)
        flight.mark_finished()
        helicopter.release(self.q)
        self.assertEqual(helicopter.get_remaining_uses(), 1)
        self.assertTrue(helicopter.is_available())

    def test_reconstruction(self):
        self.bridge.wear()
        self.bridge.wear()
        repair = Reconstruction('R1', self.bridge)
        repair.assign_workers(self.soldiers[:1])
        repair.start(5)
        self.assertEqual(repair.get_remaining_time(8), 2)
        self.assertFalse(repair.is_finished(9))
        repair.mark_finished(10)
        self.bridge.restore()
        self.assertEqual(repair.release_workers(), self.soldiers[:1])
        self.assertTrue(self.bridge.enabled)

    def test_event_order_and_cancel(self):
        agenda = self.scenario.event_agenda
        agenda.schedule(10, EventType.TIME_LIMIT)
        agenda.schedule(10, EventType.CONVOY_SEGMENT_END)
        agenda.schedule(10, EventType.SOLDIER_ATTACK, 'S0')
        cancelled = agenda.schedule(2, EventType.SOLDIER_ATTACK, 'S1')
        self.assertTrue(agenda.cancel_event(cancelled.id))
        self.assertEqual(agenda.pop_next().event_type, EventType.SOLDIER_ATTACK)
        self.assertEqual(agenda.pop_next().event_type, EventType.CONVOY_SEGMENT_END)
        self.assertEqual(agenda.pop_next().event_type, EventType.TIME_LIMIT)
        self.assertTrue(agenda.is_empty())

    def test_plan_coverage_without_duplicates(self):
        plan = DefensePlan([self.bridge, self.road], {'B': 0, 'P': 4, 'Q': 8}, [self.p, self.q],
                           {'P': {'C1'}, 'Q': {'C1'}}, {'P': 5, 'Q': 1})
        self.assertEqual(plan.get_total_coverage(self.gm), 8)
        self.assertEqual(plan.get_mst_total_weight(), 8)
        self.assertEqual(self.ge.edge_count(), 2)

    def test_clock_and_game_finish(self):
        self.scenario.clock.advance_to(300)
        self.assertTrue(self.scenario.clock.reached_limit())
        with self.assertRaises(ValueError):
            self.scenario.clock.advance(1)
        self.scenario.state = GameState.RUNNING
        self.scenario.finish(GameResult.VICTORY_SURVIVAL)
        self.assertEqual(self.scenario.state, GameState.FINISHED)


if __name__ == '__main__':
    unittest.main()
