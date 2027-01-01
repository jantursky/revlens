"""What is read from the documents."""

from dataclasses import dataclass
from datetime import date

from revlens.units import Quantity

Box = tuple[float, float, float, float]


@dataclass(frozen=True)
class Machine:
    model: str
    serial: int


@dataclass(frozen=True)
class DocumentInfo:
    id: str
    revision: str
    model: str
    issued: date
    effective: date | None
    serial_from: int | None = None
    serial_to: int | None = None
    serial_note: str = ""
    """Applicability worded in a way that cannot be tied to serial numbers."""
    supersedes: tuple[str, ...] = ()
    is_manual: bool = False

    def covers_serial(self, serial: int) -> bool:
        return (self.serial_from is None or serial >= self.serial_from) and (
            self.serial_to is None or serial <= self.serial_to
        )


@dataclass(frozen=True)
class Statement:
    """One value as one document states it."""

    document: str
    clause: str
    subject: str
    quantity: Quantity | None
    """None when the document says something about the item that could not be read as one value."""
    page: int
    box: Box
    quote: str
    replaces_clause: str = ""
    """Manual clause this document says it supersedes, if any."""
    replaces_document: str = ""
    """The manual named as superseded."""
    replaces_all_revisions: bool = False
    unread_clauses: tuple[str, ...] = ()
    """Clauses a bulletin refers to in wording that was not understood, if any."""
