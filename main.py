import argparse

from Business.algorithms.depth_first_search import DepthFirstSearch
from Business.algorithms.dijkstra import Dijkstra
from Business.algorithms.prim import Prim
from Business.services.scenario_service import ScenarioService
from Business.services.tower_planning_service import TowerPlanningService
from Persistencia.json_scenario_repository import JsonScenarioRepository


def main():
    parser = argparse.ArgumentParser(description='Inspect the initial defense plan')
    parser.add_argument('scenario', nargs='?', help='Optional JSON path for CLI plan inspection')
    args = parser.parse_args()

    if args.scenario is None:
        from Vista.game_window import GameWindow
        GameWindow().run()
        return

    planner = TowerPlanningService(Prim(), DepthFirstSearch())
    service = ScenarioService(JsonScenarioRepository(), Dijkstra(), planner)
    scenario = service.load(args.scenario)
    plan = scenario.defense_plan
    route = scenario.initial_convoy_route

    print(f'Scenario: {scenario.name}')
    print(f'State: {scenario.state.value}')
    print('MST:', ', '.join(edge.id for edge in plan.mst_edges))
    print(f'MST weight: {plan.get_mst_total_weight():.2f} s')
    print('Tree distances:', plan.distances_from_base)
    print('Towers:', ', '.join(scenario.towers))
    print('Covered corridors:', ', '.join(sorted(plan.get_covered_corridors())))
    print(f'Coverage: {plan.get_total_coverage(scenario.maze_graph):.2f} m')
    print('Initial convoy route:', ' -> '.join(v.id for v in route.get_vertices()))
    print(f'Initial convoy travel time: {route.total_cost:.2f} s')


if __name__ == '__main__':
    main()
