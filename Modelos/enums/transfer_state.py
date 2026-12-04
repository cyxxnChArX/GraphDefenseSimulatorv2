from __future__ import annotations

from enum import Enum


class TransferState(Enum):
    IN_PROGRESS = 'in_progress'
    STOPPED = 'stopped'
    FINISHED = 'finished'
    CANCELLED = 'cancelled'
