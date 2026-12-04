from __future__ import annotations

from enum import Enum


class GameResult(Enum):
    VICTORY_ELIMINATION = 'victory_elimination'
    VICTORY_SURVIVAL = 'victory_survival'
    DEFEAT = 'defeat'
