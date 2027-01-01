"""Groups statements that speak about the same item of the same model.

A statement from a bulletin that refers to a manual clause is linked within that clause. Any other one
is linked
only when it uses the same content words, so an unmarked synonym stays a separate item.
"""

import re
from collections.abc import Mapping, Sequence
from dataclasses import dataclass, replace

import numpy as np

from revlens.matching import Embedder
from revlens.model import DocumentInfo, Statement
from revlens.units import same_dimension

MIN_SIMILARITY = 0.75
"""Embedding cosine below which a bulletin item is not taken to be a manual item."""
_FILLER_WORDS = {"the", "of", "for", "a", "an"}
_GENERIC_WORDS = {"tightening", "fastening", "torque", "pressure", "interval", "bolt", "screw"}
"""Shared by many items of one clause, so they do not tell which one is meant."""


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
        referred = (statement.replaces_clause,) if statement.replaces_clause else statement.unread_clauses
        if referred and not document.is_manual:
            found = [t for clause in referred for t in clauses.get((document.model, clause), [])]
            targets = list(dict.fromkeys(found))
            if match := _closest(statement, targets, groups, embedder):
                key = match
            elif targets:
                # Which item it means is not known, so every item of the clause is in doubt.
                doubt = replace(statement, replaces_clause="", unread_clauses=referred)
                for target in targets:
                    groups[target].append(doubt)
                if statement.quantity is None:
                    continue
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
    """The item of the superseded clause that the statement is about, if that can be told."""
    wording = _key(statement.subject)
    exact = [t for t in targets if t[1] == wording]
    if exact:
        return exact[0]
    quantity = statement.quantity
    if embedder is None or quantity is None:
        return None
    alike = [
        t for t in targets if any(s.quantity and same_dimension(s.quantity, quantity) for s in groups[t])
    ]
    if len(targets) > 1:
        alike = [t for t in alike if (t[1] & wording) - _GENERIC_WORDS]
    if not alike:
        return None
    matrix = embedder.embed([statement.subject, *(groups[t][0].subject for t in alike)])
    unit = matrix / np.linalg.norm(matrix, axis=1, keepdims=True)
    similarity = unit[1:] @ unit[0]
    best = int(np.argmax(similarity))
    return alike[best] if similarity[best] >= MIN_SIMILARITY else None
