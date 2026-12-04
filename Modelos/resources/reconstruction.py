from __future__ import annotations

from Modelos.graph.bridge import Bridge
from Modelos.enums.reconstruction_state import ReconstructionState
from Modelos.units.soldier import Soldier
from Modelos.common.validation import finite_number, identifier


class Reconstruction:
    def __init__(self, id: str, bridge: Bridge):
        self.id = identifier(id)
        self.bridge = bridge
        self.workers: list[Soldier] = []
        self.start_time: float | None = None
        self.end_time: float | None = None
        self.state = ReconstructionState.PENDING

    def assign_workers(self, soldiers: list[Soldier]) -> None:
        if (
            self.state is not ReconstructionState.PENDING
            or len(soldiers) != self.bridge.required_workers
            or len({s.id for s in soldiers}) != len(soldiers)
        ):
            raise ValueError('Invalid reconstruction workers')
        self.workers = soldiers.copy()

    def worker_count(self) -> int:
        return len(self.workers)

    def has_enough_workers(self) -> bool:
        return self.worker_count() == self.bridge.required_workers

    def start(self, current_time: float) -> None:
        if (
            self.state is not ReconstructionState.PENDING
            or not self.bridge.is_destroyed()
            or not self.has_enough_workers()
        ):
            raise ValueError('Reconstruction cannot start')
        self.start_time = finite_number(current_time, 'reconstruction start', 0)
        self.end_time = self.start_time + self.bridge.reconstruction_time
        self.state = ReconstructionState.IN_PROGRESS

    def get_remaining_time(self, current_time: float) -> float | None:
        return None if self.end_time is None else max(0.0, self.end_time - current_time)

    def is_finished(self, current_time: float) -> bool:
        return self.end_time is not None and current_time >= self.end_time

    def release_workers(self) -> list[Soldier]:
        if self.state is not ReconstructionState.FINISHED:
            raise ValueError('Reconstruction is not finished')
        workers, self.workers = self.workers, []
        return workers

    def mark_finished(self, current_time: float) -> None:
        if self.state is not ReconstructionState.IN_PROGRESS or not self.is_finished(current_time):
            raise ValueError('Reconstruction has not reached its completion time')
        self.state = ReconstructionState.FINISHED
