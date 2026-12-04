from __future__ import annotations

from Modelos.common.validation import identifier, integer


class Budget:
    def __init__(self, balance: int):
        self.balance = integer(balance, 'initial budget')
        self.reservations: dict[str, int] = {}

    def get_available_balance(self) -> int:
        return self.balance - self.get_reserved_balance()

    def get_reserved_balance(self) -> int:
        return sum(self.reservations.values())

    def can_pay(self, amount: int) -> bool:
        return integer(amount, 'amount') <= self.get_available_balance()

    def debit(self, amount: int) -> bool:
        if not self.can_pay(amount):
            return False
        self.balance -= amount
        return True

    def credit(self, amount: int) -> None:
        self.balance += integer(amount, 'amount')

    def reserve(self, operation_id: str, amount: int) -> bool:
        identifier(operation_id)
        if operation_id in self.reservations or not self.can_pay(amount):
            return False
        self.reservations[operation_id] = amount
        return True

    def confirm_reservation(self, operation_id: str) -> bool:
        if operation_id not in self.reservations:
            return False
        self.balance -= self.reservations.pop(operation_id)
        return True

    def cancel_reservation(self, operation_id: str) -> bool:
        return self.reservations.pop(operation_id, None) is not None
