from pathlib import Path

import numpy as np

from revlens.llm import Completion
from revlens_bench.catalog import documents
from revlens_bench.generate import generate
from revlens_bench.hard import hard_documents
from revlens_bench.rag import VectorRag
from revlens_bench.run import load_chunks, load_questions, report, run_system


class ConstantEmbedder:
    def embed(self, texts: list[str]) -> np.ndarray:
        return np.ones((len(texts), 2))


class NeverFinds:
    name = "stub"

    def complete(self, prompt: str) -> Completion:
        return Completion('{"status": "not_found"}', 100, 5, 1.0)


def test_run_reports_every_split_and_lists_failures(tmp_path: Path) -> None:
    generate(tmp_path)
    docs = documents()
    questions = load_questions(tmp_path / "questions.json")
    rag = VectorRag(load_chunks(tmp_path / "pdf", docs), ConstantEmbedder(), NeverFinds())

    rows = run_system(rag, questions, docs)
    summary = report({"A": rows})

    for split in ("dev", "held_out"):
        metrics = summary["systems"]["A"][split]
        total = sum(q["split"] == split for q in questions)
        assert metrics["questions"] == total
        assert metrics["correct_abstention"] + metrics["false_alarm"] == total
        assert metrics["input_tokens"] == 100 * total
    assert len(summary["failures"]["A"]) == sum(r["outcome"] == "false_alarm" for r in rows)


def test_every_document_is_chunked(tmp_path: Path) -> None:
    generate(tmp_path)

    chunks = load_chunks(tmp_path / "pdf", documents())

    assert {c.document for c in chunks} == {d.id for d in documents()}


def test_every_chunk_carries_its_document_header(tmp_path: Path) -> None:
    generate(tmp_path, hard_documents())

    chunks = [c for c in load_chunks(tmp_path / "pdf", hard_documents()) if c.document == "MM-VH200-A"]

    assert len(chunks) > 5
    for chunk in chunks:
        assert "Effective from: 2024-01-15" in chunk.text
        assert "Applies to model VH-200, all serial numbers" in chunk.text
