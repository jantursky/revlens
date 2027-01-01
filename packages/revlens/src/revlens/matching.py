"""Finds the item a question asks about: embeddings narrow the candidates, a reranker decides."""

import hashlib
import json
import re
from collections.abc import Callable, Sequence
from pathlib import Path
from typing import Protocol

import numpy as np

from revlens.llm import RecordingMissing

CANDIDATES = 20
_OPPOSITES = (("opening", "closing"), ("minimum", "maximum"), ("inlet", "outlet"))

Shortlist = Callable[[str, Sequence[str]], Sequence[int]]
"""The positions of the labels worth reranking for a question."""


class Embedder(Protocol):
    def embed(self, texts: list[str]) -> np.ndarray: ...


class Reranker(Protocol):
    def scores(self, query: str, candidates: list[str]) -> list[float]: ...


class ItemFinder(Protocol):
    def find(self, question: str, labels: Sequence[str]) -> int | None:
        """The position of the label the question is about, or None."""


class Matcher:
    def __init__(
        self,
        embedder: Embedder,
        reranker: Reranker,
        *,
        min_score: float,
        shortlist: Shortlist | None = None,
    ) -> None:
        self._embedder = embedder
        self._reranker = reranker
        self._min_score = min_score
        self._shortlist = shortlist or self._nearest

    def find(self, question: str, labels: Sequence[str]) -> int | None:
        if not labels:
            return None
        candidates = self._shortlist(question, labels)
        if not candidates:
            return None
        scores = self._reranker.scores(question, [labels[i] for i in candidates])
        best = int(np.argmax(scores))
        if scores[best] < self._min_score or _opposite(question, labels[candidates[best]]):
            return None
        return candidates[best]

    def _nearest(self, question: str, labels: Sequence[str]) -> Sequence[int]:
        matrix = self._embedder.embed([question, *labels])
        unit = matrix / np.linalg.norm(matrix, axis=1, keepdims=True)
        order = np.argsort(-(unit[1:] @ unit[0]), kind="stable")[:CANDIDATES]
        return [int(i) for i in order]


def _opposite(question: str, label: str) -> bool:
    asked, named = (set(re.findall(r"[a-z]+", text.lower())) for text in (question, label))
    return any(
        (one in asked and other in named and other not in asked)
        or (other in asked and one in named and one not in asked)
        for one, other in _OPPOSITES
    )


class RecordedMatcher:
    """Replays stored matches, so checks run without any model. With `live`, records new ones."""

    def __init__(self, path: Path, live: ItemFinder | None = None) -> None:
        self._path = path
        self._live = live
        self._records: dict[str, str | None] = (
            json.loads(path.read_text(encoding="utf-8")) if path.exists() else {}
        )

    def find(self, question: str, labels: Sequence[str]) -> int | None:
        key = hashlib.sha256("\0".join((question, *sorted(labels))).encode()).hexdigest()
        if key in self._records:
            label = self._records[key]
        elif self._live is None:
            raise RecordingMissing(f"No recording for the question {question!r} in {self._path}")
        else:
            position = self._live.find(question, labels)
            label = None if position is None else labels[position]
            self._records[key] = label
            self._path.parent.mkdir(parents=True, exist_ok=True)
            self._path.write_text(json.dumps(self._records, indent=1, sort_keys=True), encoding="utf-8")
        return None if label is None else list(labels).index(label)
