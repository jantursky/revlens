"""Plain vector RAG, optionally with a date and serial metadata filter. This is what Revlens is
compared with, so it gets the same model, the machine, the date and careful instructions."""

import json
import time
from collections.abc import Callable, Sequence
from dataclasses import dataclass
from datetime import date

import numpy as np

from revlens.llm import Model
from revlens.matching import Embedder
from revlens.status import Status
from revlens.units import Quantity
from revlens_bench.spec import Document

CHUNK_SIZE = 600
CHUNK_OVERLAP = 100
TOP_K = 20
"""With 5, the right passage reached the model for only 57 of 108 development questions of the hard
suite, which capped the baselines. With 20 it reaches all of them."""

PROMPT = """You answer a maintenance question from excerpts of manuals and service bulletins.

Rules:
- Use only a value that applies to this machine model, this serial number and this date.
- A newer or narrower document wins only if it says that it supersedes the other.
- If two values apply and no rule decides, the status is "conflict".
- If you cannot tell whether a document applies, the status is "undetermined".
- If the excerpts do not answer the question, the status is "not_found".

Reply with JSON only:
{{"status": "answered|conflict|undetermined|not_found", "value": number or null, "unit": string or null}}

Excerpts:
{excerpts}

Machine model: {model}
Serial number: {serial}
Date: {day}
Question: {text}
"""


@dataclass(frozen=True)
class Question:
    id: str
    text: str
    model: str
    serial: int
    on: date


@dataclass(frozen=True)
class Chunk:
    document: str
    text: str


@dataclass(frozen=True)
class Reply:
    status: Status | None
    """None when the model output could not be used."""
    quantity: Quantity | None = None


@dataclass(frozen=True)
class Result:
    reply: Reply
    input_tokens: int
    output_tokens: int
    seconds: float


Allowed = Callable[[Question], set[str]]


def chunk_text(text: str, size: int = CHUNK_SIZE, overlap: int = CHUNK_OVERLAP) -> list[str]:
    if not 0 <= overlap < size:
        raise ValueError("overlap must be at least 0 and smaller than size")
    step = size - overlap
    starts = range(0, max(len(text) - overlap, 1 if text else 0), step)
    return [text[start : start + size] for start in starts]


def parse_reply(text: str) -> Reply:
    try:
        body = json.loads(text)
        status = Status(body["status"])
        if status is not Status.ANSWERED:
            return Reply(status)
        value, unit = body["value"], body["unit"]
    except (ValueError, KeyError, TypeError):
        return Reply(None)
    if isinstance(value, bool) or not isinstance(value, int | float) or not isinstance(unit, str):
        return Reply(None)
    return Reply(status, Quantity(value, unit))


def metadata_filter(documents: Sequence[Document]) -> Allowed:
    def allowed(question: Question) -> set[str]:
        return {
            d.id
            for d in documents
            if d.model == question.model
            and d.covers_serial(question.serial)
            and d.issued <= question.on
            and (d.effective is None or d.effective <= question.on)
        }

    return allowed


def _unit_rows(matrix: np.ndarray) -> np.ndarray:
    normalised: np.ndarray = matrix / np.linalg.norm(matrix, axis=1, keepdims=True)
    return normalised


class VectorRag:
    def __init__(
        self,
        chunks: Sequence[Chunk],
        embedder: Embedder,
        model: Model,
        *,
        top_k: int = TOP_K,
        allowed: Allowed | None = None,
    ) -> None:
        self._chunks = chunks
        self._embedder = embedder
        self._model = model
        self._top_k = top_k
        self._allowed = allowed
        self._matrix = _unit_rows(embedder.embed([c.text for c in chunks]))

    def answer(self, question: Question) -> Result:
        started = time.perf_counter()
        prompt = self._prompt(question)
        retrieval_seconds = time.perf_counter() - started
        completion = self._model.complete(prompt)
        return Result(
            parse_reply(completion.text),
            completion.input_tokens,
            completion.output_tokens,
            retrieval_seconds + completion.seconds,
        )

    def _prompt(self, question: Question) -> str:
        query = f"{question.text} Model {question.model}, serial {question.serial}, {question.on}."
        scores = self._matrix @ _unit_rows(self._embedder.embed([query]))[0]
        permitted = self._allowed(question) if self._allowed else None
        ranked = [
            self._chunks[i]
            for i in np.argsort(-scores, kind="stable")
            if permitted is None or self._chunks[i].document in permitted
        ]
        return PROMPT.format(
            excerpts="\n\n".join(f"[{c.document}] {c.text}" for c in ranked[: self._top_k]),
            model=question.model,
            serial=question.serial,
            day=question.on.isoformat(),
            text=question.text,
        )
