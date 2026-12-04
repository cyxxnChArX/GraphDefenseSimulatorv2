from __future__ import annotations

from enum import Enum


class MazePositionType(Enum):
    ENTRY = 'entry'
    EXIT = 'exit'
    INTERSECTION = 'intersection'
