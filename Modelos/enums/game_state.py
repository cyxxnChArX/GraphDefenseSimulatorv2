from __future__ import annotations

from enum import Enum


class GameState(Enum):
    LOADED = 'loaded'
    PLANNED = 'planned'
    RUNNING = 'running'
    FINISHED = 'finished'
