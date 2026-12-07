from __future__ import annotations

from Modelos.graph.elevated_connection import ElevatedConnection
from Modelos.graph.elevated_position import ElevatedPosition
from Modelos.enums.ground_medium import GroundMedium
from Modelos.movement.movement_segment import MovementSegment
from Modelos.movement.route import Route
from Modelos.units.soldier import Soldier
from Modelos.enums.transfer_state import TransferState
from Modelos.common.validation import identifier


class GroundTransfer:
    def __init__(
        self,
        id: str,
        medium: GroundMedium,
        soldiers: list[Soldier],
        origin: ElevatedPosition,
        destination: ElevatedPosition,
        route: Route,
    ):
        self.id = identifier(id)
        self.medium = GroundMedium(medium)
        maximum = 1 if self.medium is GroundMedium.WALK else 2
        if not 1 <= len(soldiers) <= maximum or len({s.id for s in soldiers}) != len(soldiers):
            raise ValueError('Invalid number of soldiers for ground transfer')
        self.soldiers = soldiers.copy()
        self.origin = origin
        self.destination = destination
        self.current_vertex = origin
        self.completed_edges: list[ElevatedConnection] = []
        self.route: Route | None = None
        self.next_edge_index = 0
        self.current_segment: MovementSegment | None = None
        self.state = TransferState.IN_PROGRESS
        self.assign_route(route)

    def get_soldier_count(self) -> int:
        return len(self.soldiers)

    def get_next_edge(self) -> ElevatedConnection | None:
        if self.route is None or self.next_edge_index >= len(self.route.edges):
            return None
        return self.route.edges[self.next_edge_index]

    def assign_route(self, route: Route) -> None:
        if (
            self.current_segment is not None
            or route.origin is not self.current_vertex
            or route.get_destination() is not self.destination
        ):
            raise ValueError('Invalid ground route endpoints')
        if any(not isinstance(e, ElevatedConnection) or not e.can_traverse(self.medium) for e in route.edges):
            raise ValueError('Ground route contains an unavailable connection')
        if self.state not in (TransferState.IN_PROGRESS, TransferState.STOPPED):
            raise ValueError('Transfer is no longer active')
        self.route = route
        self.next_edge_index = 0
        self.state = TransferState.IN_PROGRESS

    def start_segment(self, segment: MovementSegment) -> None:
        edge = self.get_next_edge()
        if (
            self.state is not TransferState.IN_PROGRESS
            or self.current_segment is not None
            or edge is None
            or segment.edge is not edge
            or segment.origin is not self.current_vertex
            or not edge.can_traverse(self.medium)
        ):
            raise ValueError('Cannot start ground segment')
        self.current_segment = segment

    def finish_segment(self) -> None:
        if self.current_segment is None:
            raise ValueError('No active ground segment')
        self.completed_edges.append(self.current_segment.edge)
        self.current_vertex = self.current_segment.destination
        self.next_edge_index += 1
        self.current_segment = None

    def is_at_destination(self) -> bool:
        return self.current_segment is None and self.current_vertex is self.destination

    def is_stopped(self) -> bool:
        return self.state is TransferState.STOPPED

    def mark_stopped(self) -> None:
        if self.current_segment is not None or self.state is not TransferState.IN_PROGRESS:
            raise ValueError('Only an active transfer at a vertex can stop')
        self.state = TransferState.STOPPED
        self.route = None
        self.next_edge_index = 0

    def mark_finished(self) -> None:
        if not self.is_at_destination() or self.state is not TransferState.IN_PROGRESS:
            raise ValueError('Transfer has not reached its destination')
        self.state = TransferState.FINISHED

    def mark_cancelled(self) -> None:
        if (
            self.current_segment is not None
            or self.state not in (TransferState.IN_PROGRESS, TransferState.STOPPED)
        ):
            raise ValueError('Transfer cannot be cancelled now')
        self.state = TransferState.CANCELLED

    def get_position(self, current_time: float) -> tuple[float, float]:
        if self.current_segment is not None:
            return self.current_segment.get_position(current_time)
        return self.current_vertex.get_coordinates()
