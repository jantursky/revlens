"""The local embedding and reranking models. Needs the `local` extra."""

import numpy as np
from fastembed import TextEmbedding
from fastembed.rerank.cross_encoder import TextCrossEncoder

from revlens.matching import Matcher

EMBEDDING_NAME = "BAAI/bge-small-en-v1.5"
RERANKER_NAME = "Xenova/ms-marco-MiniLM-L-6-v2"
MIN_SCORE = -4.0
"""Reranker logit below which the question counts as not covered. Chosen on the development set."""


class FastEmbedder:
    """Keeps the vector of each text, since item labels are embedded again for every question."""

    def __init__(self, name: str = EMBEDDING_NAME) -> None:
        self._model = TextEmbedding(name)
        self._vectors: dict[str, np.ndarray] = {}

    def embed(self, texts: list[str]) -> np.ndarray:
        new = [t for t in dict.fromkeys(texts) if t not in self._vectors]
        if new:
            self._vectors.update(zip(new, self._model.embed(new), strict=True))
        return np.array([self._vectors[t] for t in texts])


class CrossEncoderReranker:
    def __init__(self, name: str = RERANKER_NAME) -> None:
        self._model = TextCrossEncoder(name)

    def scores(self, query: str, candidates: list[str]) -> list[float]:
        return list(self._model.rerank(query, candidates))


def local_matcher(embedder: FastEmbedder | None = None, min_score: float = MIN_SCORE) -> Matcher:
    return Matcher(embedder or FastEmbedder(), CrossEncoderReranker(), min_score=min_score)
