"""Runs the systems over the questions and writes the results.

Replays recorded completions. `--record` asks the local model for the prompts not yet recorded.
"""

import argparse
import json
import platform
from collections import Counter
from collections.abc import Sequence
from datetime import date
from pathlib import Path
from typing import Any, Protocol

import pdfplumber

from revlens.index import build_index
from revlens.llm import OllamaModel, RecordedModel
from revlens.local import EMBEDDING_NAME, RERANKER_NAME, FastEmbedder, local_matcher
from revlens_bench.catalog import documents
from revlens_bench.features import score_guard, score_impact, score_timeline
from revlens_bench.hard import hard_documents
from revlens_bench.rag import (
    CHUNK_OVERLAP,
    CHUNK_SIZE,
    TOP_K,
    Chunk,
    Question,
    Result,
    VectorRag,
    chunk_text,
    metadata_filter,
)
from revlens_bench.revlens_system import RevlensSystem
from revlens_bench.score import Outcome, classify, percentile
from revlens_bench.spec import Document

ROOT = Path(__file__).parents[3]
MODEL_NAME = "qwen3.5:9b"
SYSTEMS = {"A": "Plain vector RAG", "B": "Vector RAG with date and serial filter", "C": "Revlens"}

HEADER_LINES = ("Document ", "Issued ", "Applies to ", "Supersedes:")
"""Repeated on every chunk, so a passage from a long manual still says when and where it applies."""

Row = dict[str, Any]
SUITES = {"easy": documents, "hard": hard_documents}


class System(Protocol):
    def answer(self, question: Question) -> Result: ...


def load_questions(path: Path) -> list[Row]:
    return list(json.loads(path.read_text(encoding="utf-8")))


def load_chunks(folder: Path, docs: Sequence[Document]) -> list[Chunk]:
    chunks: list[Chunk] = []
    for document in docs:
        with pdfplumber.open(folder / f"{document.id}.pdf") as pdf:
            text = "\n".join(page.extract_text() for page in pdf.pages)
        header = "\n".join(line for line in text.splitlines() if line.startswith(HEADER_LINES))
        chunks += [Chunk(document.id, f"{header}\n{part}") for part in chunk_text(text)]
    return chunks


def run_system(system: System, questions: Sequence[Row], docs: Sequence[Document]) -> list[Row]:
    rows = []
    for q in questions:
        result = system.answer(
            Question(q["id"], q["text"], q["model"], q["serial"], date.fromisoformat(q["date"]))
        )
        quantity = result.reply.quantity
        rows.append(
            {
                "id": q["id"],
                "split": q["split"],
                "outcome": classify(q, result.reply, docs).value,
                "exact_status": result.reply.status == q["expected"]["status"],
                "expected": q["expected"],
                "actual": {
                    "status": result.reply.status,
                    "value": quantity.value if quantity else None,
                    "unit": quantity.unit if quantity else None,
                },
                "input_tokens": result.input_tokens,
                "output_tokens": result.output_tokens,
                "seconds": result.seconds,
            }
        )
    return rows


def _metrics(rows: Sequence[Row]) -> Row:
    outcomes = Counter(r["outcome"] for r in rows)
    seconds = [r["seconds"] for r in rows]
    return {
        "questions": len(rows),
        **{o.value: outcomes[o.value] for o in Outcome},
        "expected_abstentions": sum(r["expected"]["status"] != "answered" for r in rows),
        "exact_status": sum(r["exact_status"] for r in rows),
        "input_tokens": sum(r["input_tokens"] for r in rows),
        "output_tokens": sum(r["output_tokens"] for r in rows),
        "latency_median_s": round(percentile(seconds, 50), 2),
        "latency_p95_s": round(percentile(seconds, 95), 2),
    }


def report(results: dict[str, list[Row]]) -> Row:
    correct = {Outcome.CORRECT_ANSWER, Outcome.CORRECT_ABSTENTION}
    return {
        "systems": {
            name: {split: _metrics([r for r in rows if r["split"] == split]) for split in ("dev", "held_out")}
            for name, rows in results.items()
        },
        "failures": {
            name: [
                {k: r[k] for k in ("id", "outcome", "expected", "actual")}
                for r in rows
                if r["outcome"] not in correct
            ]
            for name, rows in results.items()
        },
    }


def markdown(summary: Row, suite: str, settings: str) -> str:
    keys = list(next(iter(summary["systems"].values()))["dev"])
    lines = [f"# Benchmark results: {suite} suite", "", settings, ""]
    for split in ("dev", "held_out"):
        names = list(summary["systems"])
        lines += [f"## {split}", "", f"| metric | {' | '.join(names)} |", "|---" * (len(names) + 1) + "|"]
        lines += [
            f"| {key} | {' | '.join(str(summary['systems'][n][split][key]) for n in names)} |" for key in keys
        ]
        lines.append("")
    if features := summary.get("features"):
        lines += ["## Revlens features", "", "```json", json.dumps(features, indent=1), "```", ""]
    lines += ["Money cost: none, everything runs locally.", ""]
    lines += [f"{name}: {SYSTEMS.get(name, name)}" for name in summary["systems"]]
    lines += ["", f"Every failure is listed in `{suite}.json`.", ""]
    return "\n".join(lines)


def _baseline(name: str, arguments: argparse.Namespace, docs: Sequence[Document], folder: Path) -> System:
    live = OllamaModel(MODEL_NAME) if arguments.record else None
    recordings = ROOT / "benchmark" / "recordings" / f"qwen3.5-9b-{arguments.suite}.json"
    allowed = metadata_filter(docs) if name == "B" else None
    return VectorRag(
        load_chunks(folder, docs),
        FastEmbedder(),
        RecordedModel(MODEL_NAME, recordings, live),
        allowed=allowed,
    )


def main() -> None:
    parser = argparse.ArgumentParser(description=__doc__)
    parser.add_argument("suite", choices=sorted(SUITES))
    parser.add_argument("--systems", default="ABC", help="any of A, B and C")
    parser.add_argument("--record", action="store_true", help="call the local model for new prompts")
    arguments = parser.parse_args()
    if unknown := set(arguments.systems) - set(SYSTEMS):
        parser.error(f"unknown systems: {', '.join(sorted(unknown))}")

    docs = SUITES[arguments.suite]()
    corpus = ROOT / "corpus" / arguments.suite
    questions = load_questions(corpus / "questions.json")

    results, features = {}, None
    for name in arguments.systems:
        if name == "C":
            embedder = FastEmbedder()
            matcher = local_matcher(embedder)
            index = build_index(corpus / "pdf", embedder)
            system: System = RevlensSystem(index, corpus / "pdf", matcher)
            features = {
                "timeline": score_timeline(index, corpus, matcher),
                "impact": score_impact(index, corpus, matcher),
                "guard": score_guard(index, corpus, matcher),
            }
        else:
            system = _baseline(name, arguments, docs, corpus / "pdf")
        results[name] = run_system(system, questions, docs)
        print(f"{name} done", flush=True)

    summary = report(results) | {"features": features}
    settings = (
        f"A and B: model {MODEL_NAME}, embeddings {EMBEDDING_NAME}, chunks of {CHUNK_SIZE} characters with "
        f"{CHUNK_OVERLAP} overlap, top {TOP_K}. C: reranker {RERANKER_NAME}, no language model. "
        f"Measured on {platform.machine()} {platform.system()}; A and B use the recorded model time."
    )
    output = ROOT / "benchmark" / "results"
    output.mkdir(parents=True, exist_ok=True)
    (output / f"{arguments.suite}.json").write_text(json.dumps(summary, indent=1) + "\n", encoding="utf-8")
    (output / f"{arguments.suite}.md").write_text(
        markdown(summary, arguments.suite, settings), encoding="utf-8"
    )


if __name__ == "__main__":
    main()
