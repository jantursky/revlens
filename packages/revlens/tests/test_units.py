import pytest

from revlens.units import Quantity, same_quantity


@pytest.mark.parametrize(
    ("left", "right", "expected"),
    [
        (Quantity(45, "Nm"), Quantity(45, "Nm"), True),
        (Quantity(45, "Nm"), Quantity(33.2, "lbf·ft"), True),
        (Quantity(45, "Nm"), Quantity(45, "lbf·ft"), False),
        (Quantity(10, "bar"), Quantity(145, "psi"), True),
        (Quantity(1.0, "MPa"), Quantity(10, "bar"), True),
        (Quantity(500, "h"), Quantity(500, "operating hours"), True),
        (Quantity(45, "Nm"), Quantity(45, "bar"), False),
        (Quantity(45, "Nm"), Quantity(45, "bananas"), False),
    ],
)
def test_same_quantity(left: Quantity, right: Quantity, expected: bool) -> None:
    assert same_quantity(left, right) is expected
