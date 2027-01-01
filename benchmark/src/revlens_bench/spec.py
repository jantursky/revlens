"""The specification the synthetic documents and the ground truth are both generated from."""

from dataclasses import dataclass
from datetime import date

from revlens.units import Quantity


@dataclass(frozen=True)
class Rule:
    parameter: str
    clause: str
    quantity: Quantity
    replaces_manual: bool = False
    """The document states that this value supersedes the manual's value, in every revision."""
    wording: str = ""
    """How the document names the item when it differs from the usual label."""


@dataclass(frozen=True)
class Document:
    id: str
    model: str
    title: str
    revision: str
    issued: date
    effective: date | None
    rules: tuple[Rule, ...]
    serial_from: int | None = None
    serial_to: int | None = None
    serial_note: str = ""
    """Applicability that cannot be tied to serial numbers, as worded in the document."""
    supersedes_documents: tuple[str, ...] = ()
    is_manual: bool = False
    notes: tuple[tuple[str, tuple[str, ...]], ...] = ()
    """Further sections of running text: (heading, paragraphs)."""

    def covers_serial(self, serial: int) -> bool:
        return (self.serial_from is None or serial >= self.serial_from) and (
            self.serial_to is None or serial <= self.serial_to
        )
