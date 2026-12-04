from __future__ import annotations

from enum import Enum


class ReconstructionState(Enum):
    PENDING = 'pending'
    IN_PROGRESS = 'in_progress'
    FINISHED = 'finished'
