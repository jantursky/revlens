"""What a person should look at: conflicts, values that cannot be decided and values that went out of date.

Also the side by side comparison of two documents.
"""

import hashlib
from collections.abc import Iterator
from dataclasses import dataclass, replace
from datetime import date
from enum import StrEnum
from itertools import pairwise

from revlens.index import Answer, Index
from revlens.linking import Item
from revlens.model import Machine, Statement
from revlens.status import Status
from revlens.units import Quantity, same_quantity

Serials = tuple[int, int | None]
ID_LENGTH = 12


class Kind(StrEnum):
    CONFLICT = "conflict"
    UNDETERMINED = "undetermined"
    OUTDATED = "outdated"


@dataclass(frozen=True)
class Finding:
    id: str
    kind: Kind
    model: str
    item: str
    serials: tuple[Serials, ...]
    """Serial ranges it applies to; an end of None is open."""
    statements: tuple[Statement, ...]
    current: Quantity | None


@dataclass(frozen=True)
class Row:
    item: str
    old: Statement | None
    new: Statement | None
    changed: bool


def serial_segments(index: Index, model: str) -> list[Serials]:
    """Serial ranges within which every document of the model applies or does not."""
    starts = {1}
    for document in index.documents.values():
        if document.model != model:
            continue
        if document.serial_from is not None:
            starts.add(document.serial_from)
        if document.serial_to is not None:
            starts.add(document.serial_to + 1)
    ordered = sorted(starts)
    return [(start, end - 1) for start, end in pairwise(ordered)] + [(ordered[-1], None)]


def findings(index: Index, on: date) -> list[Finding]:
    found: dict[str, Finding] = {}
    for item in index.items:
        for serials in serial_segments(index, item.model):
            answer = index.resolve_item(item, Machine(item.model, serials[0]), on)
            for kind, statements in _problems(answer):
                key = _finding_id(item, kind, statements)
                known = found.get(key)
                if known:
                    found[key] = replace(known, serials=_join(known.serials, serials))
                else:
                    found[key] = Finding(
                        key, kind, item.model, item.label, (serials,), statements, answer.quantity
                    )
    order = list(Kind)
    return sorted(found.values(), key=lambda f: (order.index(f.kind), f.model, f.item, f.id))


def _problems(answer: Answer) -> Iterator[tuple[Kind, tuple[Statement, ...]]]:
    if answer.status is Status.CONFLICT:
        yield Kind.CONFLICT, answer.sources
    elif answer.status is Status.UNDETERMINED:
        yield Kind.UNDETERMINED, answer.sources
    elif answer.quantity is not None:
        for exclusion in answer.excluded:
            value = exclusion.statement.quantity
            if exclusion.outdated and value and not same_quantity(value, answer.quantity):
                yield Kind.OUTDATED, (exclusion.statement, *answer.sources)


def _finding_id(item: Item, kind: Kind, statements: tuple[Statement, ...]) -> str:
    parts = sorted(
        f"{s.document}:{s.clause}:{s.quantity.value}:{s.quantity.unit}"
        if s.quantity
        else f"{s.document}:{s.clause}:unread"
        for s in statements
    )
    text = "|".join((item.model, item.label, kind, *parts))
    return hashlib.sha256(text.encode()).hexdigest()[:ID_LENGTH]


def _join(ranges: tuple[Serials, ...], added: Serials) -> tuple[Serials, ...]:
    start, end = ranges[-1]
    if end is not None and end + 1 == added[0]:
        return (*ranges[:-1], (start, added[1]))
    return (*ranges, added)


def comparable_pairs(index: Index, model: str) -> list[tuple[str, str]]:
    """(older, newer): revisions that supersede each other, and bulletins against their manual."""
    own = sorted((d for d in index.documents.values() if d.model == model), key=lambda d: (d.issued, d.id))
    known = {d.id for d in own}
    pairs = [(old, d.id) for d in own for old in d.supersedes if old in known]
    for document in own:
        if document.is_manual:
            continue
        shared = [
            manual
            for manual in own
            if manual.is_manual
            and manual.issued <= document.issued
            and any({manual.id, document.id} <= {s.document for s in i.statements} for i in index.items)
        ]
        if shared:
            pairs.append((shared[-1].id, document.id))
    return pairs


def compare(index: Index, old_id: str, new_id: str) -> list[Row]:
    old_document, new_document = index.documents[old_id], index.documents[new_id]
    rows = []
    for item in index.items:
        old = next((s for s in item.statements if s.document == old_document.id), None)
        new = next((s for s in item.statements if s.document == new_document.id), None)
        # A bulletin says nothing about the items it leaves out, a new manual does.
        if new is None and (old is None or not new_document.is_manual):
            continue
        changed = old is None or new is None or not same_quantity(old.quantity, new.quantity)
        rows.append(Row(item.label, old, new, changed))
    return sorted(rows, key=lambda r: _clause_order(r.new or r.old))


def _clause_order(statement: Statement | None) -> tuple[int, ...]:
    return tuple(int(n) for n in statement.clause.split(".")) if statement else ()
