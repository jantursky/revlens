"""Which statements about one item count for a machine on a date, and why the others do not."""

from collections.abc import Iterable, Mapping, Sequence
from dataclasses import dataclass
from datetime import date

from revlens.model import DocumentInfo, Machine, Statement
from revlens.status import Status
from revlens.units import Quantity, same_quantity


@dataclass(frozen=True)
class Exclusion:
    statement: Statement
    reason: str
    outdated: bool = False
    """The value was valid once and a later document took its place."""


@dataclass(frozen=True)
class Resolution:
    status: Status
    quantity: Quantity | None = None
    sources: tuple[Statement, ...] = ()
    excluded: tuple[Exclusion, ...] = ()


def resolve(
    documents: Mapping[str, DocumentInfo], statements: Sequence[Statement], machine: Machine, on: date
) -> Resolution:
    in_force = _superseded_by(documents.values(), machine, on)
    certain: list[Statement] = []
    unclear: list[Statement] = []
    excluded: list[Exclusion] = []
    for statement in statements:
        document = documents[statement.document]
        if reason := _out_of_force(document, machine, on):
            excluded.append(Exclusion(statement, reason))
        elif unknown := _unknown(document):
            unclear.append(statement)
            excluded.append(Exclusion(statement, unknown))
        elif newer := in_force.get(document.id):
            excluded.append(Exclusion(statement, f"superseded by {newer}", outdated=True))
        elif statement.unread_clause:
            unclear.append(statement)
            reason = f"cannot tell how it relates to clause {statement.unread_clause}"
            excluded.append(Exclusion(statement, reason))
        else:
            certain.append(statement)

    certain, replaced = _apply_replacements(documents, certain)
    excluded += replaced
    return _decide(certain, unclear, tuple(excluded))


def _decide(
    certain: list[Statement], unclear: list[Statement], excluded: tuple[Exclusion, ...]
) -> Resolution:
    differing = [u for u in unclear if not any(same_quantity(u.quantity, c.quantity) for c in certain)]
    if differing:
        return Resolution(Status.UNDETERMINED, None, (*certain, *differing), excluded)
    if not certain:
        return Resolution(Status.NOT_FOUND, excluded=excluded)
    first = certain[0].quantity
    if all(same_quantity(first, s.quantity) for s in certain):
        return Resolution(Status.ANSWERED, first, tuple(certain), excluded)
    return Resolution(Status.CONFLICT, None, tuple(certain), excluded)


def _out_of_force(document: DocumentInfo, machine: Machine, on: date) -> str:
    if document.model != machine.model:
        return f"applies to model {document.model}"
    if not document.covers_serial(machine.serial):
        return "this serial number is outside its range"
    if document.issued > on:
        return f"not issued until {document.issued}"
    if document.effective and document.effective > on:
        return f"not effective until {document.effective}"
    return ""


def _unknown(document: DocumentInfo) -> str:
    if document.effective is None:
        return "its effective date is not stated"
    if document.serial_note:
        return f"cannot tell whether it applies: {document.serial_note}"
    return ""


def _superseded_by(documents: Iterable[DocumentInfo], machine: Machine, on: date) -> dict[str, str]:
    """Documents superseded by another one that certainly applies."""
    return {
        target: d.id
        for d in documents
        if not _out_of_force(d, machine, on) and not _unknown(d)
        for target in d.supersedes
    }


def _apply_replacements(
    documents: Mapping[str, DocumentInfo], statements: list[Statement]
) -> tuple[list[Statement], list[Exclusion]]:
    """A statement that says it supersedes the manual clause removes the manual's values."""
    replacing = next((s for s in statements if s.replaces_clause), None)
    if replacing is None:
        return statements, []
    kept = [s for s in statements if not documents[s.document].is_manual]
    reason = f"replaced by {replacing.document}"
    return kept, [Exclusion(s, reason, outdated=True) for s in statements if documents[s.document].is_manual]
