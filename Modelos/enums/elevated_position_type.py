from __future__ import annotations

from enum import Enum


class ElevatedPositionType(Enum):
    BASE = 'base'
    CANDIDATE = 'candidate'
    TRANSIT = 'transit'
    HELIPORT = 'heliport'
