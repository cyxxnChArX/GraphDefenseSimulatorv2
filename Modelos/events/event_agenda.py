from __future__ import annotations

from heapq import heappop, heappush

from Modelos.events.event import Event
from Modelos.enums.event_type import EventType


class EventAgenda:
    def __init__(self):
        self.events: list[tuple[tuple[float, int, int], Event]] = []
        self._active: dict[int, Event] = {}
        self._last_id = 0

    def add_event(self, event: Event) -> None:
        if event.id <= self._last_id:
            raise ValueError('Event identifiers must increase monotonically')
        self._last_id = event.id
        self._active[event.id] = event
        heappush(self.events, (event.get_order_key(), event))

    def schedule(
        self,
        instant: float,
        event_type: EventType,
        reference_id: str | None=None,
        priority: int | None=None,
    ) -> Event:
        event = Event(self._last_id + 1, instant, event_type, reference_id, priority)
        self.add_event(event)
        return event

    def _discard_cancelled(self) -> None:
        while self.events and self.events[0][1].id not in self._active:
            heappop(self.events)

    def peek_next(self) -> Event | None:
        self._discard_cancelled()
        return self.events[0][1] if self.events else None

    def pop_next(self) -> Event | None:
        self._discard_cancelled()
        if not self.events:
            return None
        event = heappop(self.events)[1]
        del self._active[event.id]
        return event

    def cancel_event(self, event_id: int) -> bool:
        return self._active.pop(event_id, None) is not None

    def cancel_by_reference(self, event_type: EventType, reference_id: str) -> int:
        ids = [
            event_id for event_id, event in self._active.items()
            if event.event_type is event_type and event.reference_id == reference_id
        ]
        for id in ids:
            self.cancel_event(id)
        return len(ids)

    def is_empty(self) -> bool:
        return not self._active

    def event_count(self) -> int:
        return len(self._active)

    def clear(self) -> None:
        self.events.clear()
        self._active.clear()
