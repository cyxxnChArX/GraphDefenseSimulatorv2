from __future__ import annotations

from Modelos.graph.elevated_position import ElevatedPosition
from Modelos.enums.flight_state import FlightState
from Modelos.movement.helicopter import Helicopter
from Modelos.movement.movement_segment import MovementSegment
from Modelos.units.soldier import Soldier
from Modelos.common.validation import identifier, integer


class Flight:
    def __init__(
        self,
        id: str,
        helicopter: Helicopter,
        requested_soldiers: list[Soldier],
        origin: ElevatedPosition,
        requested_destination: ElevatedPosition,
    ):
        self.id = identifier(id)
        self.helicopter = helicopter
        if (
            not helicopter.can_transport(len(requested_soldiers))
            or len({s.id for s in requested_soldiers}) != len(requested_soldiers)
        ):
            raise ValueError('Invalid flight passengers')
        if helicopter.position is None:
            raise ValueError('Helicopter must start at a known position')
        self.requested_soldiers = requested_soldiers.copy()
        self.passengers: list[Soldier] = []
        self.origin = origin
        self.requested_destination = requested_destination
        self.current_position: ElevatedPosition | None = helicopter.position
        self.current_segment: MovementSegment | None = None
        self.state = FlightState.PICKUP

    def passenger_count(self) -> int:
        return len(self.passengers)

    def get_passengers(self) -> list[Soldier]:
        return self.passengers.copy()

    def has_passengers(self) -> bool:
        return bool(self.passengers)

    def board(self, soldiers: list[Soldier]) -> None:
        if (
            self.state is not FlightState.PICKUP
            or self.current_segment is not None
            or self.current_position is not self.origin
            or self.passengers
            or len(soldiers) != len(self.requested_soldiers)
            or set(soldiers) != set(self.requested_soldiers)
            or any(s.position is not self.origin for s in soldiers)
        ):
            raise ValueError('Invalid boarding operation')
        self.passengers = soldiers.copy()
        self.state = FlightState.TO_DESTINATION

    def disembark(self, quantity: int) -> list[Soldier]:
        integer(quantity, 'passenger count')
        if (
            self.current_segment is not None
            or self.state is FlightState.PICKUP
            or quantity > self.passenger_count()
        ):
            raise ValueError('Invalid disembarkation')
        selected = self.passengers[:quantity]
        del self.passengers[:quantity]
        return selected

    def start_segment(self, segment: MovementSegment) -> None:
        if (
            self.state is FlightState.FINISHED
            or self.current_segment is not None
            or segment.edge is not None
            or segment.origin is not self.current_position
        ):
            raise ValueError('Invalid air segment')
        self.current_segment = segment
        self.current_position = None
        self.helicopter.position = None

    def finish_segment(self) -> None:
        if self.current_segment is None:
            raise ValueError('No active air segment')
        self.current_position = self.current_segment.destination
        self.helicopter.position = self.current_position
        self.current_segment = None

    def get_position(self, current_time: float) -> tuple[float, float]:
        if self.current_segment:
            return self.current_segment.get_position(current_time)
        return self.current_position.get_coordinates()

    def mark_finished(self) -> None:
        if self.state is FlightState.PICKUP or self.current_segment is not None or self.passengers:
            raise ValueError('Flight cannot finish with pending movement or passengers')
        self.state = FlightState.FINISHED
