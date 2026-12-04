from __future__ import annotations

from enum import Enum


class EventType(Enum):
    GROUND_SEGMENT_END = 'ground_segment_end'
    FLIGHT_SEGMENT_END = 'flight_segment_end'
    CONVOY_SEGMENT_END = 'convoy_segment_end'
    SOLDIER_ATTACK = 'soldier_attack'
    RECONSTRUCTION_END = 'reconstruction_end'
    TIME_LIMIT = 'time_limit'
