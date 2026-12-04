import json
import tempfile
import unittest
from pathlib import Path

from Business.algorithms.breadth_first_search import BreadthFirstSearch
from Business.algorithms.depth_first_search import DepthFirstSearch
from Business.algorithms.dijkstra import Dijkstra
from Business.algorithms.prim import Prim
from Business.services.scenario_service import ScenarioService
from Business.services.tower_planning_service import TowerPlanningService
from Modelos.enums.game_state import GameState
from Modelos.enums.ground_medium import GroundMedium
from Persistencia.json_scenario_repository import JsonScenarioRepository


class InitializationTests(unittest.TestCase):
    def setUp(self):
        self.path = Path(__file__).resolve().parents[1] / 'scenarios' / 'training.json'
        self.repository = JsonScenarioRepository()
        self.planner = TowerPlanningService(Prim(), DepthFirstSearch())
        self.service = ScenarioService(self.repository, Dijkstra(), self.planner)
        self.scenario = self.repository.load(str(self.path))

    def test_complete_initialization(self):
        scenario = self.service.load(str(self.path))
        self.assertEqual(scenario.state, GameState.PLANNED)
        self.assertEqual(list(scenario.towers), ['P2', 'P1'])
        self.assertEqual(scenario.defense_plan.get_mst_total_weight(), 38)
        self.assertEqual(scenario.defense_plan.get_total_coverage(scenario.maze_graph), 100)
        self.assertEqual(scenario.initial_convoy_route.total_cost, 100)
        self.assertEqual(scenario.clock.current_time, 0)
        self.assertEqual(len(scenario.soldiers), 0)
        self.assertNotIn('X', scenario.defense_plan.distances_from_base)

    def test_extended_scenario(self):
        scenario = self.service.load(str(self.path.with_name('extended.json')))
        self.assertEqual(len(scenario.towers), 4)
        self.assertEqual(scenario.defense_plan.get_mst_total_weight(), 85)
        self.assertEqual(scenario.defense_plan.get_total_coverage(scenario.maze_graph), 260)

    def test_plan_does_not_modify_graph(self):
        graph = self.scenario.elevated_graph
        before = {v.id: list(v.adjacencies) for v in graph.vertices.values()}
        self.planner.create_plan(self.scenario)
        self.assertEqual(graph.edge_count(), 5)
        self.assertEqual(before, {v.id: v.adjacencies for v in graph.vertices.values()})

    def test_traversals(self):
        graph = self.scenario.elevated_graph
        cost = self.planner.walking_cost
        bfs = BreadthFirstSearch().execute(graph, self.scenario.base, cost)
        dfs = DepthFirstSearch().execute(graph, self.scenario.base, cost)
        self.assertEqual([v.id for v in bfs], ['B', 'P1', 'P3', 'P2'])
        self.assertEqual([v.id for v in dfs], ['B', 'P1', 'P2', 'P3'])

    def test_different_medium_and_blocked_bridge(self):
        graph = self.scenario.elevated_graph
        a, b = graph.get_vertex('B'), graph.get_vertex('P2')
        walk = self.planner.walking_cost
        moto = lambda e: e.get_time(GroundMedium.MOTORCYCLE)
        self.assertEqual(Dijkstra().execute(graph, a, b, walk).total_cost, 26)
        self.assertEqual(Dijkstra().execute(graph, a, b, moto).total_cost, 9)
        bridge = graph.get_edge('B1')
        bridge.wear()
        bridge.wear()
        self.assertEqual(Dijkstra().execute(graph, a, b, walk).total_cost, 57)
        self.assertEqual(Dijkstra().execute(graph, a, b, moto).total_cost, 19)

    def test_no_route_and_empty_route(self):
        graph = self.scenario.elevated_graph
        dijkstra = Dijkstra()
        self.assertIsNone(dijkstra.execute(graph, self.scenario.base,
                                          graph.get_vertex('X'), self.planner.walking_cost))
        self.assertTrue(dijkstra.execute(graph, self.scenario.base,
                                        self.scenario.base, self.planner.walking_cost).is_empty())

    def test_restricted_first_move(self):
        graph = self.scenario.maze_graph
        a, c = graph.get_vertex('A'), graph.get_vertex('C')
        route = Dijkstra().execute(graph, a, self.scenario.exit,
                                   self.service.corridor_cost, c)
        self.assertEqual([v.id for v in route.get_vertices()], ['A', 'D', 'F', 'C', 'S'])

    def test_lexicographic_tie(self):
        graph = self.scenario.maze_graph
        a, c = graph.get_vertex('A'), graph.get_vertex('C')
        cost = lambda e: 3 if e.id == 'C2' else 1
        route = Dijkstra().execute(graph, a, c, cost)
        self.assertEqual([v.id for v in route.get_vertices()], ['A', 'C'])

    def test_prim_lexicographic_tie(self):
        graph = self.scenario.elevated_graph
        tree = Prim().execute(graph, self.scenario.base, lambda e: 1)
        self.assertEqual([e.id for e in tree], ['R1', 'R3', 'B1'])

    def test_reject_disconnected_maze_before_commit(self):
        scenario = self.scenario
        scenario.maze_graph.get_edge('C3').enabled = False
        with self.assertRaises(ValueError):
            self.service.prepare(scenario)
        self.assertEqual(scenario.state, GameState.LOADED)
        self.assertFalse(scenario.towers)

    def test_reject_invalid_json_graph(self):
        data = json.loads(self.path.read_text())
        data['elevated_graph']['edges'][0]['vertex_b'] = 'unknown'
        with tempfile.TemporaryDirectory() as directory:
            path = Path(directory) / 'invalid.json'
            path.write_text(json.dumps(data))
            with self.assertRaises(ValueError):
                self.service.load(str(path))

    def test_no_duplicate_coverage(self):
        scenario = self.scenario
        scenario.configuration.max_towers = 10
        for position in scenario.elevated_graph.vertices.values():
            if position.is_candidate():
                position.surveillance_radius = 500
        plan = self.planner.create_plan(scenario)
        self.assertEqual(plan.get_tower_count(), 1)
        self.assertEqual(plan.get_total_coverage(scenario.maze_graph), 195)


if __name__ == '__main__':
    unittest.main()
