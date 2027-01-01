from datetime import date

import pytest

from revlens.status import Status
from revlens.units import Quantity
from revlens_bench.rag import Reply
from revlens_bench.score import Outcome, classify, percentile
from revlens_bench.spec import Document, Rule


def _document(doc_id: str, value: float, **changes: object) -> Document:
    fields: dict[str, object] = {
        "id": doc_id,
        "model": "M1",
        "title": doc_id,
        "revision": "1",
        "issued": date(2025, 1, 1),
        "effective": date(2025, 1, 1),
        "rules": (Rule("torque", "5.1", Quantity(value, "Nm")),),
    }
    return Document(**(fields | changes))  # type: ignore[arg-type]


DOCS = [
    _document("current", 45),
    _document("old", 40),
    _document("other", 60, serial_from=500),
    _document("elsewhere", 70, model="M2"),
]
ANSWERED = {"status": "answered", "value": 45, "unit": "Nm"}
CONFLICT = {"status": "conflict", "value": None, "unit": None}


def outcome(expected: dict[str, object], status: Status | None, value: float | None = None) -> Outcome:
    reply = Reply(status, Quantity(value, "Nm") if value is not None else None)
    question = {"model": "M1", "serial": 100, "parameter": "torque", "expected": expected}
    return classify(question, reply, DOCS)


@pytest.mark.parametrize(
    ("expected", "status", "value", "result"),
    [
        (ANSWERED, Status.ANSWERED, 45, Outcome.CORRECT_ANSWER),
        (ANSWERED, Status.ANSWERED, 40, Outcome.STALE),
        (ANSWERED, Status.ANSWERED, 60, Outcome.WRONG_MACHINE),
        (ANSWERED, Status.ANSWERED, 70, Outcome.WRONG_MACHINE),
        (ANSWERED, Status.ANSWERED, 99, Outcome.WRONG_VALUE),
        (ANSWERED, Status.CONFLICT, None, Outcome.FALSE_ALARM),
        (ANSWERED, None, None, Outcome.INVALID),
        (CONFLICT, Status.CONFLICT, None, Outcome.CORRECT_ABSTENTION),
        (CONFLICT, Status.NOT_FOUND, None, Outcome.CORRECT_ABSTENTION),
        (CONFLICT, Status.ANSWERED, 40, Outcome.STALE),
        (CONFLICT, Status.ANSWERED, 60, Outcome.WRONG_MACHINE),
    ],
)
def test_classification(
    expected: dict[str, object], status: Status | None, value: float | None, result: Outcome
) -> None:
    assert outcome(expected, status, value) is result


def test_percentile_uses_the_nearest_rank() -> None:
    values = [float(i) for i in range(1, 21)]

    assert (percentile(values, 50), percentile(values, 95), percentile([3.0], 95)) == (10, 19, 3)
