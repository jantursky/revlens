"""Everything read from a set of documents, and the answers it gives."""

import json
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

    def item_for(self, question: str, model: str, finder: ItemFinder) -> Item | None:
        items = [i for i in self.items if i.model == model]
        position = finder.find(question, [i.label for i in items])
        return None if position is None else items[position]

    def resolve_item(self, item: Item, machine: Machine, on: date) -> Answer:
        resolution = resolve(self.documents, item.statements, machine, on)
        return Answer(**vars(resolution), item=item.label)

    def ask(self, question: str, machine: Machine, on: date, finder: ItemFinder) -> Answer:
        item = self.item_for(question, machine.model, finder)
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
        content = json.loads(path.read_text(encoding="utf-8"))
        documents = {d["id"]: _document(d) for d in content["documents"]}
        items = tuple(
            Item(i["model"], i["label"], tuple(_statement(s) for s in i["statements"]))
            for i in content["items"]
        )
        return cls(documents, items)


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
    return Statement(**{**data, "quantity": Quantity(**data["quantity"]), "box": tuple(data["box"])})


def build_index(folder: Path, embedder: Embedder | None = None) -> Index:
    paths = sorted(folder.glob("*.pdf"))
    if not paths:
        raise ValueError(f"No PDF files in {folder}")
    read = [extract_document(p) for p in paths]
    documents = {d.info.id: d.info for d in read}
    if len(documents) != len(read):
        raise ValueError(f"Two files in {folder} carry the same document id")
    return Index.build(documents, [s for d in read for s in d.statements], embedder)
