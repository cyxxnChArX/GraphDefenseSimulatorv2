from __future__ import annotations

from Modelos.graph.corridor import Corridor
from Modelos.units.enemy_unit import EnemyUnit
from Modelos.graph.maze_position import MazePosition
from Modelos.movement.movement_segment import MovementSegment
from Modelos.movement.route import Route


class Convoy:
    def __init__(self, entry: MazePosition, units: list[EnemyUnit] | None = None):
        self.units: dict[str, EnemyUnit] = {}
        self.current_vertex = entry
        self.previous_vertex: MazePosition | None = None
        self.route: Route | None = None
        self.current_segment: MovementSegment | None = None
        for unit in units or []:
            self.add_unit(unit)

    def add_unit(self, unit: EnemyUnit) -> None:
        if unit.id in self.units:
            raise ValueError('Duplicate enemy identifier')
        self.units[unit.id] = unit

    def get_unit(self, id: str) -> EnemyUnit | None:
        return self.units.get(id)

    def get_alive_units(self) -> list[EnemyUnit]:
        return [unit for unit in self.units.values() if unit.is_alive()]

    def alive_count(self) -> int:
        return len(self.get_alive_units())

    def eliminated_count(self) -> int:
        return len(self.units) - self.alive_count()

    def get_total_resistance(self) -> int:
        return sum(unit.current_resistance for unit in self.units.values())

    def is_eliminated(self) -> bool:
        return self.alive_count() == 0

    def assign_route(self, route: Route) -> None:
        if (
            self.is_moving()
            or route.origin is not self.current_vertex
            or any(not isinstance(e, Corridor) for e in route.edges)
        ):
            raise ValueError('Invalid convoy route')
        self.route = route

    def is_moving(self) -> bool:
        return self.current_segment is not None

    def get_position(self, current_time: float) -> tuple[float, float]:
        if self.current_segment is not None:
            return self.current_segment.get_position(current_time)
        return self.current_vertex.get_coordinates()

    def start_segment(self, segment: MovementSegment) -> None:
        if (
            self.is_moving()
            or segment.origin is not self.current_vertex
            or not isinstance(segment.edge, Corridor)
        ):
            raise ValueError('Invalid convoy segment')
        if (
            not segment.edge.enabled
            or self.route is None
            or not self.route.edges
            or self.route.edges[0] is not segment.edge
        ):
            raise ValueError('Segment must be the first edge of the selected route')
        self.current_segment = segment

    def finish_segment(self) -> None:
        if self.current_segment is None:
            raise ValueError('No active convoy segment')
        self.previous_vertex = self.current_vertex
        self.current_vertex = self.current_segment.destination
        self.current_segment = None
        self.route = None
