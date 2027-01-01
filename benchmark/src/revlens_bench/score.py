"""Turns a reply and the ground truth into one outcome."""

import math
from collections.abc import Sequence
from enum import StrEnum
from typing import Any

from revlens.status import Status
from revlens.units import Quantity, same_quantity
from revlens_bench.rag import Reply
from revlens_bench.spec import Document


class Outcome(StrEnum):
    CORRECT_ANSWER = "correct_answer"
    CORRECT_ABSTENTION = "correct_abstention"
    STALE = "stale"
    WRONG_MACHINE = "wrong_machine"
    WRONG_VALUE = "wrong_value"
    FALSE_ALARM = "false_alarm"
    INVALID = "invalid"


def classify(question: dict[str, Any], reply: Reply, documents: Sequence[Document]) -> Outcome:
    if reply.status is None:
        return Outcome.INVALID
    expected = question["expected"]
    answer_expected = expected["status"] == Status.ANSWERED
    if reply.quantity is None:
        return Outcome.FALSE_ALARM if answer_expected else Outcome.CORRECT_ABSTENTION
    if answer_expected and same_quantity(Quantity(expected["value"], expected["unit"]), reply.quantity):
        return Outcome.CORRECT_ANSWER
    return _kind_of_wrong(question, reply.quantity, documents)


def _kind_of_wrong(question: dict[str, Any], given: Quantity, documents: Sequence[Document]) -> Outcome:
    """A value from a document for this machine is out of date; from another one, the wrong machine."""
    sources = [
        d
        for d in documents
        if any(r.parameter == question["parameter"] and same_quantity(r.quantity, given) for r in d.rules)
    ]
    if any(d.model == question["model"] and d.covers_serial(question["serial"]) for d in sources):
        return Outcome.STALE
    return Outcome.WRONG_MACHINE if sources else Outcome.WRONG_VALUE


def percentile(values: Sequence[float], percent: int) -> float:
    ordered = sorted(values)
    return ordered[max(math.ceil(len(ordered) * percent / 100) - 1, 0)]
