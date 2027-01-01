"""Everything read from a set of documents, and the answers it gives."""

import json
import re
from collections.abc import Mapping, Sequence
from dataclasses import asdict, dataclass
from datetime import date
from pathlib import Path
from typing import Any

from revlens.extract import extract_document
from revlens.linking import Item, link
from revlens.matching import Embedder, ItemFinder
from revlens.model import DocumentInfo, Machine, Statement
from revlens.status import Status
from revlens.units import Quantity
from revlens.validity import Resolution, resolve


@dataclass(frozen=True)
class Answer(Resolution):
    item: str = ""


@dataclass(frozen=True)
class Index:
    documents: Mapping[str, DocumentInfo]
    items: tuple[Item, ...]

    @classmethod
    def build(
        cls,
        documents: Mapping[str, DocumentInfo],
        statements: Sequence[Statement],
        embedder: Embedder | None = None,
    ) -> "Index":
        return cls(dict(documents), link(documents, statements, embedder))

    def item_for(self, question: str, machine: Machine, finder: ItemFinder) -> Item | None:
        """None when the documents have nothing on it, or it asks about a machine other than the one."""
        model = machine.model
        if _names_another_machine(question, machine, {d.model for d in self.documents.values()}):
            return None
        items = [i for i in self.items if i.model == model]
        position = finder.find(question, [i.label for i in items])
        return None if position is None else items[position]

    def resolve_item(self, item: Item, machine: Machine, on: date) -> Answer:
        resolution = resolve(self.documents, item.statements, machine, on)
        return Answer(**vars(resolution), item=item.label)

    def ask(self, question: str, machine: Machine, on: date, finder: ItemFinder) -> Answer:
        item = self.item_for(question, machine, finder)
        return self.resolve_item(item, machine, on) if item else Answer(Status.NOT_FOUND)

    def without(self, *document_ids: str) -> "Index":
        documents = {k: v for k, v in self.documents.items() if k not in document_ids}
        items = []
        for item in self.items:
            kept = tuple(s for s in item.statements if s.document in documents)
            if kept:
                items.append(Item(item.model, item.label, kept))
        return Index(documents, tuple(items))

    def save(self, path: Path) -> None:
        content = {
            "documents": [asdict(d) for d in self.documents.values()],
            "items": [asdict(i) for i in self.items],
        }
        path.write_text(json.dumps(content, indent=1, default=date.isoformat) + "\n", encoding="utf-8")

    @classmethod
    def load(cls, path: Path) -> "Index":
        try:
            content = json.loads(path.read_text(encoding="utf-8"))
            documents = {d["id"]: _document(d) for d in content["documents"]}
            items = tuple(
                Item(i["model"], i["label"], tuple(_statement(s) for s in i["statements"]))
                for i in content["items"]
            )
        except (KeyError, TypeError, ValueError) as error:
            reason = f"not an index of this version, build it again ({error!r})"
            raise ValueError(f"{path}: {reason}") from error
        return cls(documents, items)


def _names_another_machine(question: str, machine: Machine, models: set[str]) -> bool:
    """A model or serial number written in the question that is not the selected one."""
    text = question.lower()
    selected = machine.model.lower()
    family = selected.rsplit("-", 1)[0]
    named = {m.lower() for m in models if re.search(rf"(?<![\w-]){re.escape(m.lower())}(?![\w-])", text)}
    if "-" in selected:
        named |= set(re.findall(rf"(?<![\w-]){re.escape(family)}-\w+", text))
    if named - {selected}:
        return True
    serials = re.findall(r"\bserial(?: number| no\.?)?\s*#?\s*(\d+)", text)
    return any(int(s) != machine.serial for s in serials)


def _document(data: dict[str, Any]) -> DocumentInfo:
    effective = data["effective"]
    return DocumentInfo(
        **{
            **data,
            "issued": date.fromisoformat(data["issued"]),
            "effective": date.fromisoformat(effective) if effective else None,
            "supersedes": tuple(data["supersedes"]),
        }
    )


def _statement(data: dict[str, Any]) -> Statement:
    quantity = data["quantity"]
    return Statement(
        **{
            **data,
            "quantity": Quantity(**quantity) if quantity else None,
            "box": tuple(data["box"]),
            "unread_clauses": tuple(data["unread_clauses"]),
        }
    )


def build_index(folder: Path, embedder: Embedder | None = None) -> Index:
    found = sorted(p for p in folder.rglob("*") if p.is_file() and p.suffix.lower() == ".pdf")
    if nested := [p for p in found if p.parent != folder]:
        raise ValueError(f"{nested[0]}: PDF files in a subfolder are not read, move them to {folder}")
    paths = found
    if not paths:
        raise ValueError(f"No PDF files in {folder}")
    read = [extract_document(p) for p in paths]
    documents = {d.info.id: d.info for d in read}
    if len(documents) != len(read):
        raise ValueError(f"Two files in {folder} carry the same document id")
    return Index.build(documents, [s for d in read for s in d.statements], embedder)
