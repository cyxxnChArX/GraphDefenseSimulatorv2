from Business.algorithms.dijkstra import Dijkstra
from Business.services.combat_service import CombatService
from Modelos.enums.event_type import EventType
from Modelos.graph.corridor import Corridor
from Modelos.movement.movement_segment import MovementSegment
from Modelos.movement.route import Route
from Modelos.scenario.scenario import Scenario


class ConvoyService:
    def __init__(self, dijkstra: Dijkstra, combat: CombatService):
        self.dijkstra = dijkstra
        self.combat = combat

    def potential_damage(self, scenario: Scenario, corridor: Corridor) -> float:
        points = [corridor.vertex_a.get_coordinates(), corridor.get_midpoint(),
                  corridor.vertex_b.get_coordinates()]
        total = 0.0
        for point in points:
            total += self.combat.damage_rate(scenario, point)
        return total / 3 * corridor.get_travel_time()

    def calculate_weights(self, scenario: Scenario) -> dict[str, float]:
        weights = {}
        for corridor in scenario.maze_graph.edges.values():
            damage = self.potential_damage(scenario, corridor)
            weights[corridor.id] = corridor.get_travel_time() + scenario.configuration.alpha * damage
        return weights

    def calculate_route(self, scenario: Scenario) -> Route | None:
        convoy = scenario.convoy
        weights = self.calculate_weights(scenario)
        def weight(edge):
            return weights.get(edge.id)

        route = self.dijkstra.execute(scenario.maze_graph, convoy.current_vertex,
                                      scenario.exit, weight)
        if route is None or route.is_empty() or convoy.previous_vertex is None:
            return route
        if route.edges[0].get_neighbor(convoy.current_vertex) is convoy.previous_vertex:
            alternative = self.dijkstra.execute(scenario.maze_graph, convoy.current_vertex,
                                                scenario.exit, weight, convoy.previous_vertex)
            if alternative is not None:
                return alternative
        return route

    def start_next_segment(self, scenario: Scenario) -> None:
        convoy = scenario.convoy
        if convoy.is_moving() or convoy.is_eliminated() or convoy.current_vertex is scenario.exit:
            return
        route = self.calculate_route(scenario)
        if route is None or route.is_empty():
            raise ValueError('No route to the maze exit')
        convoy.assign_route(route)
        edge = route.edges[0]
        now = scenario.clock.current_time
        segment = MovementSegment(convoy.current_vertex, edge.get_neighbor(convoy.current_vertex),
                                  edge, now, now + edge.get_travel_time())
        convoy.start_segment(segment)
        scenario.event_agenda.schedule(segment.end_time, EventType.CONVOY_SEGMENT_END)
        scenario.register_message('Convoy route: ' + ' -> '.join(v.id for v in route.get_vertices()))

    def finish_segment(self, scenario: Scenario) -> None:
        convoy = scenario.convoy
        if convoy.current_segment is None:
            return
        if not convoy.current_segment.is_finished(scenario.clock.current_time):
            return
        convoy.finish_segment()
        scenario.register_message(f'Convoy reached {convoy.current_vertex.id}')
