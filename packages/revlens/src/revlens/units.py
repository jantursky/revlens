"""Values with units, compared by physical quantity and not by text."""

import math
from dataclasses import dataclass
from functools import lru_cache

import pint

RELATIVE_TOLERANCE = 0.01
_ALIASES = {
    "nm": "newton * meter",
    "n·m": "newton * meter",
    "lbf·ft": "pound_force * foot",
    "lbf.ft": "pound_force * foot",
    "lbf ft": "pound_force * foot",
    "ft·lbf": "pound_force * foot",
    "ft-lb": "pound_force * foot",
    "bar": "bar",
    "psi": "pound_force_per_square_inch",
    "mpa": "megapascal",
    "kpa": "kilopascal",
    "h": "hour",
    "hours": "hour",
    "operating hours": "hour",
}


@dataclass(frozen=True)
class Quantity:
    value: float
    unit: str


@lru_cache(maxsize=1)
def _registry() -> pint.UnitRegistry:
    return pint.UnitRegistry()


def same_dimension(left: Quantity, right: Quantity) -> bool:
    units = [_ALIASES.get(q.unit.strip().lower()) for q in (left, right)]
    if None in units:
        return False
    registry = _registry()
    first, second = (registry.Quantity(1, unit) for unit in units)
    return bool(first.dimensionality == second.dimensionality)


def same_quantity(left: Quantity | None, right: Quantity | None) -> bool:
    """True when both describe the same physical value. Only a conversion between units allows rounding.

    A value that could not be read, and an unknown unit, never match.
    """
    if left is None or right is None:
        return False
    units = [_ALIASES.get(q.unit.strip().lower()) for q in (left, right)]
    if None in units:
        return False
    registry = _registry()
    first = registry.Quantity(left.value, units[0])
    second = registry.Quantity(right.value, units[1])
    if first.dimensionality != second.dimensionality:
        return False
    converted = second.to(first.units).magnitude
    if units[0] == units[1]:
        return bool(math.isclose(first.magnitude, converted))
    return bool(abs(first.magnitude - converted) <= RELATIVE_TOLERANCE * abs(first.magnitude))
