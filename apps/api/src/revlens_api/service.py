"""What the web app can ask, answered by the library."""

import io
import threading
import time
from collections.abc import Callable, Mapping, Sequence
from dataclasses import dataclass, field
from datetime import date
from pathlib import Path
from typing import Any, Literal

import pdfplumber

from revlens.features import Check, impact, timeline
from revlens.index import Index
from revlens.matching import ItemFinder
from revlens.model import Machine
from revlens.review import comparable_pairs, compare, findings, serial_segments
from revlens.verify import verify
from revlens_api import views

PAGE_DPI = 110
Mode = Literal["recorded", "live"]


class NotFound(LookupError):
    """The request names a model, document or page that does not exist."""


@dataclass
class Service:
    index: Index
    finder: ItemFinder
    folder: Path
    checks: Sequence[Check]
    mode: Mode
    questions: Mapping[str, Sequence[str]]
    build_stages: Sequence[Mapping[str, Any]] = ()
    recorded_find: Mapping[str, float] = field(default_factory=dict)
    """Seconds the models needed for each recorded question, since replaying takes none."""
    benchmark: Sequence[Mapping[str, Any]] = ()
    _sizes: dict[str, list[tuple[float, float]]] = field(default_factory=dict)
    # The PDF renderer is not safe to use from several threads at once.
    _pdf_lock: threading.Lock = field(default_factory=threading.Lock)

    def meta(self) -> dict[str, Any]:
        documents = self.index.documents.values()
        models = sorted({d.model for d in documents})
        days = [day for d in documents for day in (d.issued, d.effective) if day]
        return {
            "mode": self.mode,
            "first_date": min(days),
            "default_date": max(days),
            "machines": [
                {
                    "model": model,
                    "serials": serial_segments(self.index, model),
                    "questions": self.questions.get(model, ()),
                }
                for model in models
            ],
        }

    def ask(self, question: str, machine: Machine, on: date) -> dict[str, Any]:
        self._require_model(machine.model)
        stages: list[dict[str, Any]] = []
        item = _timed(stages, "find item", lambda: self.index.item_for(question, machine.model, self.finder))
        found = _timed(stages, "resolve", lambda: item and self.index.resolve_item(item, machine, on))
        answer = _timed(stages, "verify citations", lambda: found and verify(found, self.folder))
        if self.mode == "recorded" and question in self.recorded_find:
            stages[0] |= {"seconds": self.recorded_find[question], "recorded": True}
        return {
            "status": answer.status if answer else "not_found",
            "item": answer.item if answer else "",
            "quantity": views.quantity(answer.quantity) if answer else None,
            "sources": [views.statement(s, self.page_size) for s in answer.sources] if answer else [],
            "excluded": [views.exclusion(e, self.page_size) for e in answer.excluded] if answer else [],
            "stages": stages,
        }

    def pipeline(self) -> dict[str, Any]:
        return {"mode": self.mode, "build": self.build_stages, "benchmark": self.benchmark}

    def timeline(self, question: str, machine: Machine) -> list[dict[str, Any]]:
        self._require_model(machine.model)
        periods = timeline(self.index, question, machine, self.finder)
        return [views.period(p, self.page_size) for p in periods]

    def documents(self, model: str) -> list[dict[str, Any]]:
        self._require_model(model)
        own = sorted(
            (d for d in self.index.documents.values() if d.model == model), key=lambda d: (d.issued, d.id)
        )
        return [
            {
                "id": d.id,
                "revision": d.revision,
                "is_manual": d.is_manual,
                "issued": d.issued,
                "effective": d.effective,
                "serial_from": d.serial_from,
                "serial_to": d.serial_to,
                "serial_note": d.serial_note,
                "supersedes": d.supersedes,
                "items": [i.label for i in self.index.items if any(s.document == d.id for s in i.statements)],
            }
            for d in own
        ]

    def pairs(self, model: str) -> list[dict[str, str]]:
        self._require_model(model)
        return [{"old": old, "new": new} for old, new in comparable_pairs(self.index, model)]

    def compare(self, old: str, new: str) -> list[dict[str, Any]]:
        self._require_document(old)
        self._require_document(new)
        return [views.row(r, self.page_size) for r in compare(self.index, old, new)]

    def findings(self, on: date) -> list[dict[str, Any]]:
        return [views.finding(f, self.page_size) for f in findings(self.index, on)]

    def impact(self, document: str) -> dict[str, Any]:
        """What the saved checks would have answered without this document, against what they do."""
        self._require_document(document)
        before = self.index.without(document)
        changes = impact(before, self.index, self.checks, self.finder)
        return {
            "document": document,
            "checked": len(self.checks),
            "changes": [views.change(c, self.page_size) for c in changes],
        }

    def page_png(self, document: str, page: int) -> bytes:
        self._require_page(document, page)
        buffer = io.BytesIO()
        with self._pdf_lock, pdfplumber.open(self._path(document)) as pdf:
            pdf.pages[page - 1].to_image(resolution=PAGE_DPI).original.save(buffer, "PNG")
        return buffer.getvalue()

    def page_count(self, document: str) -> int:
        self.page_size(document, 1)
        return len(self._sizes[document])

    def page_size(self, document: str, page: int) -> tuple[float, float]:
        if document not in self._sizes:
            with self._pdf_lock, pdfplumber.open(self._path(document)) as pdf:
                self._sizes[document] = [(float(p.width), float(p.height)) for p in pdf.pages]
        return self._sizes[document][page - 1]

    def _path(self, document: str) -> Path:
        return self.folder / f"{document}.pdf"

    def _require_model(self, model: str) -> None:
        if all(d.model != model for d in self.index.documents.values()):
            raise NotFound(f"No documents for model {model}")

    def _require_document(self, document: str) -> None:
        # Only ids from the index are ever turned into a file path.
        if document not in self.index.documents:
            raise NotFound(f"No document {document}")

    def _require_page(self, document: str, page: int) -> None:
        self._require_document(document)
        if not 0 < page <= self.page_count(document):
            raise NotFound(f"Document {document} has no page {page}")


def _timed[T](stages: list[dict[str, Any]], name: str, work: Callable[[], T]) -> T:
    started = time.perf_counter()
    result = work()
    seconds = time.perf_counter() - started
    # None of these stages calls a language model, so they use no tokens and cost nothing.
    stages.append({"name": name, "seconds": seconds, "tokens": 0, "cost": 0})
    return result
