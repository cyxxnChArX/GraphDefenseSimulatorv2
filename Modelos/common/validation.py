from math import isfinite


def finite_number(
    value: float,
    name: str,
    minimum: float | None=None,
    strict: bool=False,
) -> float:
    if isinstance(value, bool) or not isinstance(value, (int, float)) or not isfinite(value):
        raise ValueError(f'{name} must be a finite number')
    if minimum is not None and (value < minimum or (strict and value == minimum)):
        raise ValueError(f'Invalid {name}: {value}')
    return float(value)


def integer(value: int, name: str, minimum: int = 0) -> int:
    if isinstance(value, bool) or not isinstance(value, int) or value < minimum:
        raise ValueError(f'{name} must be an integer >= {minimum}')
    return value


def identifier(value: str) -> str:
    if not isinstance(value, str) or not value.strip():
        raise ValueError('Identifier must be a non-empty string')
    return value
