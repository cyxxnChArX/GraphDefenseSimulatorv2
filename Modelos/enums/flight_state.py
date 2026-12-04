from __future__ import annotations

from enum import Enum


class FlightState(Enum):
    PICKUP = 'pickup'
    TO_DESTINATION = 'to_destination'
    DISTRIBUTING = 'distributing'
    RETURNING = 'returning'
    FINISHED = 'finished'
