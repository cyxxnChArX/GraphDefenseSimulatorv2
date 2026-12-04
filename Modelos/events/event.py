from __future__ import annotations

from Modelos.enums.event_type import EventType
from Modelos.common.validation import finite_number, integer


# Resolve arrivals and repairs before attacks, then convoy arrival and the time limit.
# The business layer checks outcomes after processing the relevant same-time events.
EVENT_PRIORITIES = {
    EventType.GROUND_SEGMENT_END: 0,
    EventType.FLIGHT_SEGMENT_END: 0,
    EventType.RECONSTRUCTION_END: 0,
    EventType.SOLDIER_ATTACK: 1,
    EventType.CONVOY_SEGMENT_END: 2,
    EventType.TIME_LIMIT: 3,
}


class Event:
    def __init__(
        self,
        id: int,
        instant: float,
        event_type: EventType,
        reference_id: str | None=None,
        priority: int | None=None,
    ):
        self.id = integer(id, 'event id', 1)
        self.instant = finite_number(instant, 'event time', 0)
        self.event_type = EventType(event_type)
        self.reference_id = reference_id
        self.priority = EVENT_PRIORITIES[self.event_type] if priority is None else integer(priority, 'priority')

    def get_order_key(self) -> tuple[float, int, int]:
        return self.instant, self.priority, self.id
