from __future__ import annotations

from Modelos.graph.edge import Edge
from Modelos.graph.elevated_position import ElevatedPosition
from Modelos.graph.vertex import Vertex
from Modelos.common.validation import finite_number


class MovementSegment:
    def __init__(
        self,
        origin: Vertex,
        destination: Vertex,
        edge: Edge | None,
        start_time: float,
        end_time: float,
    ):
        self.origin = origin
        self.destination = destination
        self.edge = edge
        self.start_time = finite_number(start_time, 'start time', 0)
        self.end_time = finite_number(end_time, 'end time', self.start_time)
        if (
            edge is not None
            and (edge.get_neighbor(origin) is not destination or self.end_time == self.start_time)
        ):
            raise ValueError('Invalid edge or duration for movement segment')
        if (
            edge is None
            and not (isinstance(origin, ElevatedPosition) and isinstance(destination, ElevatedPosition))
        ):
            raise ValueError('Air segments require elevated positions')

    def get_duration(self) -> float:
        return self.end_time - self.start_time

    def get_remaining_time(self, current_time: float) -> float:
        return max(0.0, self.end_time - max(current_time, self.start_time))

    def get_progress(self, current_time: float) -> float:
        if self.get_duration() == 0:
            return 1.0 if current_time >= self.end_time else 0.0
        return max(0.0, min(1.0, (current_time - self.start_time) / self.get_duration()))

    def get_position(self, current_time: float) -> tuple[float, float]:
        progress = self.get_progress(current_time)
        return (self.origin.x + (self.destination.x - self.origin.x) * progress,
                self.origin.y + (self.destination.y - self.origin.y) * progress)

    def is_finished(self, current_time: float) -> bool:
        return current_time >= self.end_time
