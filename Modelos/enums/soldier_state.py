from __future__ import annotations

from enum import Enum


class SoldierState(Enum):
    AVAILABLE = 'available'
    IN_TOWER = 'in_tower'
    RESERVED_FLIGHT = 'reserved_flight'
    IN_TRANSIT = 'in_transit'
    STOPPED = 'stopped'
    REBUILDING = 'rebuilding'
