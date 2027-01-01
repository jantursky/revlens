"""Time travel, change impact and checks. All three are the same resolution run in different ways."""

from collections.abc import Sequence
from dataclasses import dataclass
from datetime import date

from revlens.index import Answer, Index
from revlens.linking import Item
from revlens.matching import ItemFinder
from revlens.model import Machine, Statement
from revlens.status import Status
from revlens.units import Quantity, same_quantity


@dataclass(frozen=True)
class Period:
    start: date
    answer: Answer
    caused_by: tuple[str, ...]


@dataclass(frozen=True)
class Check:
    """A saved answer, a procedure step or a test: a question and what it is expected to give."""

    id: str
    kind: str
    question: str
    machine: Machine
    on: date
    status: Status
    quantity: Quantity | None = None


@dataclass(frozen=True)
class Change:
    check: Check
    before: Answer
    after: Answer
    evidence: tuple[Statement, ...]
    """Sources of the new answer that the old set of documents did not have."""


@dataclass(frozen=True)
class Failure:
    check: Check
    answer: Answer


def _same(status: Status, quantity: Quantity | None, answer: Answer) -> bool:
    if status != answer.status or (quantity is None) != (answer.quantity is None):
        return False
    return quantity is None or answer.quantity is None or same_quantity(quantity, answer.quantity)


def timeline(index: Index, question: str, machine: Machine, finder: ItemFinder) -> list[Period]:
    item = index.item_for(question, machine.model, finder)
    if item is None:
        return []
    own = [d for d in index.documents.values() if d.model == machine.model]
    periods: list[Period] = []
    for day in sorted({day for d in own for day in (d.issued, d.effective) if day}):
        answer = index.resolve_item(item, machine, day)
        previous = periods[-1].answer if periods else None
        if previous and _same(previous.status, previous.quantity, answer):
            continue
        if previous or answer.status is not Status.NOT_FOUND:
            periods.append(Period(day, answer, _causes(index, item, machine, day)))
    return periods


def _causes(index: Index, item: Item, machine: Machine, day: date) -> tuple[str, ...]:
    stating = {s.document for s in item.statements}
    return tuple(
        sorted(
            d.id
            for d in index.documents.values()
            if d.model == machine.model
            and day in (d.issued, d.effective)
            and d.covers_serial(machine.serial)
            and (d.id in stating or stating & set(d.supersedes))
        )
    )


def impact(old: Index, new: Index, checks: Sequence[Check], finder: ItemFinder) -> list[Change]:
    """Checks whose answer differs. All are resolved again, not only those citing changed text."""
    added = set(new.documents) - set(old.documents)
    changes = []
    for check in checks:
        before, after = (i.ask(check.question, check.machine, check.on, finder) for i in (old, new))
        if not _same(before.status, before.quantity, after):
            evidence = tuple(s for s in after.sources if s.document in added)
            changes.append(Change(check, before, after, evidence))
    return changes


def run_checks(index: Index, checks: Sequence[Check], finder: ItemFinder) -> list[Failure]:
    failures = []
    for check in checks:
        answer = index.ask(check.question, check.machine, check.on, finder)
        if not _same(check.status, check.quantity, answer):
            failures.append(Failure(check, answer))
    return failures
