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
        self.last_decision = None
        self.last_scenario = None

    def potential_damage(self, scenario: Scenario, corridor: Corridor) -> float:
        points = [corridor.vertex_a.get_coordinates(), corridor.get_midpoint(),
                  corridor.vertex_b.get_coordinates()]
        total = 0.0
        for point in points:
            total += self.combat.damage_rate(scenario, point)
        return total / 3 * corridor.get_travel_time()

    def calculate_weight_details(self, scenario: Scenario):
        rows = {}
        for corridor in scenario.maze_graph.get_edges():
            time = corridor.get_travel_time()
            danger = self.potential_damage(scenario, corridor)
            rows[corridor.id] = (time, danger, time + scenario.configuration.alpha * danger)
        return rows

    def calculate_weights(self, scenario: Scenario) -> dict[str, float]:
        return {id: row[2] for id, row in self.calculate_weight_details(scenario).items()}

    def calculate_route(self, scenario: Scenario) -> Route | None:
        convoy = scenario.convoy
        # Record the exact weights used in this decision, not the current frame.
        rows = self.calculate_weight_details(scenario)

        def weight(edge):
            return rows[edge.id][2]

        route = self.dijkstra.execute(scenario.maze_graph, convoy.current_vertex,
                                      scenario.exit, weight)
        original_route = route
        reason = 'Minimum dynamic cost'
        if route is None:
            reason = 'No route to the exit'
        elif not route.is_empty() and convoy.previous_vertex is not None:
            if route.edges[0].get_neighbor(convoy.current_vertex) is convoy.previous_vertex:
                alternative = self.dijkstra.execute(scenario.maze_graph, convoy.current_vertex,
                                                    scenario.exit, weight, convoy.previous_vertex)
                if alternative is not None:
                    route = alternative
                    reason = 'Immediate backtrack avoided: alternative route exists'
                else:
                    reason = 'Backtrack allowed: no alternative route'

        self.last_scenario = scenario
        self.last_decision = {
            'time': scenario.clock.current_time,
            'origin': convoy.current_vertex.id,
            'previous': convoy.previous_vertex.id if convoy.previous_vertex else None,
            'alpha': scenario.configuration.alpha,
            'weights': rows,
            'original': original_route,
            'selected': route,
            'reason': reason,
        }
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
        scenario.register_message('Convoy route: ' + ' -> '.join(v.id for v in route.get_vertices())
                                  + f' | cost {route.total_cost:.2f} | ' + self.last_decision['reason'])

    def finish_segment(self, scenario: Scenario) -> None:
        convoy = scenario.convoy
        if convoy.current_segment is None:
            return
        if not convoy.current_segment.is_finished(scenario.clock.current_time):
            return
        convoy.finish_segment()
        scenario.register_message(f'Convoy reached {convoy.current_vertex.id}')
