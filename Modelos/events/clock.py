from __future__ import annotations

from Modelos.common.validation import finite_number


class Clock:
    TIME_LIMIT = 300.0

    def __init__(self):
        self.current_time = 0.0

    @property
    def time_limit(self) -> float:
        return self.TIME_LIMIT

    def get_current_time(self) -> float:
        return self.current_time

    def advance_to(self, instant: float) -> None:
        instant = finite_number(instant, 'clock time', self.current_time)
        if instant > self.time_limit:
            raise ValueError('Clock cannot advance beyond the time limit')
        self.current_time = instant

    def advance(self, delta_time: float) -> None:
        self.advance_to(self.current_time + finite_number(delta_time, 'delta time', 0))

    def get_remaining_time(self) -> float:
        return self.time_limit - self.current_time

    def reached_limit(self) -> bool:
        return self.current_time >= self.time_limit

    def reset(self) -> None:
        self.current_time = 0.0
