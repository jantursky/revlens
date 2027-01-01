"""Ground truth, computed from the specification only. It never reads the rendered documents."""

from collections.abc import Sequence
from dataclasses import dataclass
from datetime import date

from revlens.status import Status
from revlens.units import Quantity, same_quantity
from revlens_bench.spec import Document, Rule


@dataclass(frozen=True)
class Truth:
    status: Status
    quantity: Quantity | None
    documents: tuple[str, ...]


Candidate = tuple[Document, Rule]


def resolve_truth(documents: Sequence[Document], model: str, serial: int, on: date, parameter: str) -> Truth:
    issued = [d for d in documents if d.model == model and d.issued <= on and d.covers_serial(serial)]
    certain = [d for d in issued if d.effective is not None and d.effective <= on and not d.serial_note]
    unclear = [d for d in issued if d.effective is None or (d.serial_note and d.effective <= on)]

    candidates = _surviving(certain, parameter)
    if any(_could_change(candidates, d, parameter) for d in unclear):
        involved = [d for d, _ in candidates] + unclear
        return Truth(Status.UNDETERMINED, None, _ids(involved))
    if not candidates:
        return Truth(Status.NOT_FOUND, None, ())
    first = candidates[0][1].quantity
    sources = _ids([d for d, _ in candidates])
    if all(same_quantity(first, rule.quantity) for _, rule in candidates):
        return Truth(Status.ANSWERED, first, sources)
    return Truth(Status.CONFLICT, None, sources)


def _surviving(in_force: Sequence[Document], parameter: str) -> list[Candidate]:
    """Drop superseded documents first, then manual values that a bulletin replaces."""
    superseded = {target for d in in_force for target in d.supersedes_documents}
    candidates = [
        (d, rule)
        for d in in_force
        if d.id not in superseded
        for rule in d.rules
        if rule.parameter == parameter
    ]
    if any(rule.replaces_manual for _, rule in candidates):
        return [(d, rule) for d, rule in candidates if not d.is_manual]
    return candidates


def _could_change(candidates: Sequence[Candidate], unclear: Document, parameter: str) -> bool:
    return any(
        not any(same_quantity(rule.quantity, other.quantity) for _, other in candidates)
        for rule in unclear.rules
        if rule.parameter == parameter
    )


def _ids(documents: Sequence[Document]) -> tuple[str, ...]:
    return tuple(sorted({d.id for d in documents}))
