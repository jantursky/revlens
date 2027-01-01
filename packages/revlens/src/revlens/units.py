"""Values with units, compared by physical quantity and not by text."""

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


def same_quantity(left: Quantity, right: Quantity) -> bool:
    """True when both describe the same physical value within rounding. Unknown units never match."""
    units = [_ALIASES.get(q.unit.strip().lower()) for q in (left, right)]
    if None in units:
        return False
    registry = _registry()
    first = registry.Quantity(left.value, units[0])
    second = registry.Quantity(right.value, units[1])
    if first.dimensionality != second.dimensionality:
        return False
    converted = second.to(first.units).magnitude
    return bool(abs(first.magnitude - converted) <= RELATIVE_TOLERANCE * abs(first.magnitude))
