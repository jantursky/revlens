"""Groups statements that speak about the same item of the same model.

A statement from a bulletin that refers to a manual clause is linked within that clause. Any other one
is linked
only when it uses the same content words, so an unmarked synonym stays a separate item.
"""

import re
from collections.abc import Mapping, Sequence
from dataclasses import dataclass

import numpy as np

from revlens.matching import Embedder
from revlens.model import DocumentInfo, Statement

_FILLER_WORDS = {"the", "of", "for", "a", "an"}


@dataclass(frozen=True)
class Item:
    model: str
    label: str
    statements: tuple[Statement, ...]


def _key(subject: str) -> frozenset[str]:
    found = re.findall(r"[a-z0-9]+", subject.lower())
    return frozenset(w.rstrip("s") for w in found if w not in _FILLER_WORDS)


def link(
    documents: Mapping[str, DocumentInfo], statements: Sequence[Statement], embedder: Embedder | None
) -> tuple[Item, ...]:
    groups: dict[tuple[str, frozenset[str]], list[Statement]] = {}
    clauses: dict[tuple[str, str], list[tuple[str, frozenset[str]]]] = {}
    manuals_first = sorted(statements, key=lambda s: not documents[s.document].is_manual)
    for statement in manuals_first:
        document = documents[statement.document]
        key = (document.model, _key(statement.subject))
        referred = statement.replaces_clause or statement.unread_clause
        if referred and not document.is_manual:
            targets = clauses.get((document.model, referred), [])
            key = _closest(statement, targets, groups, embedder) or key
        groups.setdefault(key, []).append(statement)
        if document.is_manual:
            targets = clauses.setdefault((document.model, statement.clause), [])
            if key not in targets:
                targets.append(key)
    return tuple(Item(model, found[0].subject, tuple(found)) for (model, _), found in groups.items())


def _closest(
    statement: Statement,
    targets: list[tuple[str, frozenset[str]]],
    groups: Mapping[tuple[str, frozenset[str]], list[Statement]],
    embedder: Embedder | None,
) -> tuple[str, frozenset[str]] | None:
    """The item of the superseded clause that the statement is about."""
    if len(targets) <= 1:
        return targets[0] if targets else None
    wording = _key(statement.subject)
    exact = [t for t in targets if t[1] == wording]
    if exact or embedder is None:
        return exact[0] if exact else None
    matrix = embedder.embed([statement.subject, *(groups[t][0].subject for t in targets)])
    unit = matrix / np.linalg.norm(matrix, axis=1, keepdims=True)
    return targets[int(np.argmax(unit[1:] @ unit[0]))]
