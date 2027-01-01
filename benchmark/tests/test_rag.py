from datetime import date

import numpy as np
import pytest

from revlens.llm import Completion
from revlens.status import Status
from revlens.units import Quantity
from revlens_bench.rag import Chunk, Question, VectorRag, chunk_text, metadata_filter, parse_reply
from revlens_bench.spec import Document


def test_chunks_overlap_and_lose_no_text() -> None:
    text = "".join(str(i % 10) for i in range(250))

    chunks = chunk_text(text, size=100, overlap=20)

    assert [len(c) for c in chunks] == [100, 100, 90]
    assert chunks[0][-20:] == chunks[1][:20]
    assert chunks[0] + "".join(c[20:] for c in chunks[1:]) == text


@pytest.mark.parametrize(("length", "expected"), [(0, 0), (1, 1), (100, 1), (101, 2)])
def test_chunk_count_at_the_boundaries(length: int, expected: int) -> None:
    assert len(chunk_text("x" * length, size=100, overlap=20)) == expected


def test_overlap_must_be_smaller_than_size() -> None:
    with pytest.raises(ValueError, match="overlap"):
        chunk_text("abc", size=10, overlap=10)


def test_reply_is_parsed() -> None:
    reply = parse_reply('{"status": "answered", "value": 45, "unit": "Nm"}')

    assert (reply.status, reply.quantity) == (Status.ANSWERED, Quantity(45, "Nm"))


@pytest.mark.parametrize(
    "text",
    [
        "not json",
        "[]",
        '{"status": "maybe"}',
        '{"status": "answered"}',
        '{"status": "answered", "value": "45 Nm", "unit": "Nm"}',
    ],
)
def test_unusable_reply_is_invalid_and_not_an_abstention(text: str) -> None:
    assert parse_reply(text).status is None


def test_abstention_carries_no_value() -> None:
    reply = parse_reply('{"status": "conflict", "value": 45, "unit": "Nm"}')

    assert (reply.status, reply.quantity) == (Status.CONFLICT, None)


def _document(doc_id: str, **changes: object) -> Document:
    fields: dict[str, object] = {
        "id": doc_id,
        "model": "M1",
        "title": doc_id,
        "revision": "1",
        "issued": date(2025, 1, 1),
        "effective": date(2025, 1, 1),
        "rules": (),
    }
    return Document(**(fields | changes))  # type: ignore[arg-type]


def test_metadata_filter_keeps_only_documents_that_can_apply() -> None:
    docs = [
        _document("ok"),
        _document("undated", effective=None),
        _document("other-model", model="M2"),
        _document("other-serial", serial_from=500),
        _document("future", effective=date(2026, 1, 1)),
    ]
    question = Question("q", "?", "M1", 100, date(2025, 6, 1))

    assert metadata_filter(docs)(question) == {"ok", "undated"}


class WordEmbedder:
    words = ("torque", "pressure")

    def embed(self, texts: list[str]) -> np.ndarray:
        return np.array([[float(t.count(w)) + 0.01 for w in self.words] for t in texts])


class SpyModel:
    name = "spy"
    prompt = ""

    def complete(self, prompt: str) -> Completion:
        self.prompt = prompt
        return Completion('{"status": "not_found"}', 10, 2, 0.25)


def test_answer_uses_the_closest_allowed_chunks_and_states_machine_and_date() -> None:
    chunks = [Chunk("A", "torque torque"), Chunk("B", "pressure"), Chunk("C", "torque")]
    model = SpyModel()
    rag = VectorRag(chunks, WordEmbedder(), model, top_k=1, allowed=lambda _: {"B", "C"})

    result = rag.answer(Question("q", "What torque?", "M1", 100, date(2025, 6, 1)))

    assert "[C] torque" in model.prompt
    assert "[A]" not in model.prompt
    assert "[B]" not in model.prompt
    for fact in ("M1", "100", "2025-06-01", "What torque?"):
        assert fact in model.prompt
    assert (result.input_tokens, result.output_tokens) == (10, 2)
    assert result.seconds >= 0.25
