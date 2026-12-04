from __future__ import annotations

from Modelos.common.validation import finite_number, integer


class Configuration:
    def __init__(self, max_towers: int, reference_time: float, alpha: float, beta: float):
        self.max_towers = integer(max_towers, 'maximum towers', 1)
        self.reference_time = finite_number(reference_time, 'reference time', 0, True)
        self.alpha = finite_number(alpha, 'alpha', 0)
        self.beta = finite_number(beta, 'beta', 0)

    def is_valid(self) -> bool:
        try:
            Configuration(self.max_towers, self.reference_time, self.alpha, self.beta)
            return True
        except ValueError:
            return False
