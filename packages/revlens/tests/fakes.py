"""Word-overlap stand-ins for the local embedding and reranking models."""

import re

import numpy as np

_IGNORED = {"what", "is", "the", "of", "on", "a", "for"}


def words(text: str) -> set[str]:
    return {w.rstrip("s") for w in re.findall(r"[a-z]+", text.lower())} - _IGNORED


class WordEmbedder:
    def embed(self, texts: list[str]) -> np.ndarray:
        vocabulary = sorted(set().union(*(words(t) for t in texts), {"-"}))
        return np.array([[float(w in words(t)) for w in vocabulary] + [0.01] for t in texts])


class CoverageReranker:
    """The share of a label's words that the question contains."""

    def scores(self, query: str, candidates: list[str]) -> list[float]:
        return [len(words(c) & words(query)) / max(len(words(c)), 1) for c in candidates]
