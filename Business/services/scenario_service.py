from Business.algorithms.dijkstra import Dijkstra
from Business.ports.scenario_repository import ScenarioRepository
from Business.services.tower_planning_service import TowerPlanningService
from Modelos.enums.game_state import GameState
from Modelos.graph.corridor import Corridor
from Modelos.graph.edge import Edge
from Modelos.scenario.scenario import Scenario
from Modelos.units.tower import Tower


class ScenarioService:
    def __init__(
        self, repository: ScenarioRepository, dijkstra: Dijkstra,
        planner: TowerPlanningService,
    ):
        self.repository = repository
        self.dijkstra = dijkstra
        self.planner = planner

    @staticmethod
    def corridor_cost(edge: Edge) -> float | None:
        return edge.get_travel_time() if isinstance(edge, Corridor) else None

    def load(self, source: str) -> Scenario:
        scenario = self.repository.load(source)
        self.prepare(scenario)
        return scenario

    def load_unplanned(self, source: str) -> Scenario:
        # Validate connectivity before presenting editable settings.
        scenario = self.repository.load(source)
        if self.dijkstra.execute(scenario.maze_graph, scenario.entry,
                                 scenario.exit, self.corridor_cost) is None:
            raise ValueError('No route exists between the maze entry and exit')
        return scenario

    def prepare(self, scenario: Scenario) -> None:
        if scenario.state is not GameState.LOADED or scenario.towers:
            raise ValueError('Only an unplanned scenario can be prepared')

        route = self.dijkstra.execute(
            scenario.maze_graph, scenario.entry, scenario.exit, self.corridor_cost,
        )
        if route is None:
            raise ValueError('No route exists between the maze entry and exit')

        plan = self.planner.create_plan(scenario)
        towers = [Tower(position) for position in plan.selected_positions]

        # Commit only after validation and planning have succeeded.
        for tower in towers:
            scenario.register_tower(tower)
        scenario.initial_convoy_route = route
        scenario.convoy.assign_route(route)
        scenario.defense_plan = plan
        scenario.state = GameState.PLANNED
        scenario.register_message('Scenario validated and defense plan created')
