"""Writes demo/: the index, the saved checks and every match the sample questions need.

Runs the local models once. Afterwards the demo needs none.
"""

import json
import platform
import statistics
import time
from collections.abc import Callable, Sequence
from pathlib import Path
from typing import Any

import yaml

from revlens.extract import extract_document
from revlens.features import Check
from revlens.guard_file import load_checks
from revlens.index import Index
from revlens.matching import Embedder, ItemFinder, RecordedMatcher
from revlens.model import Machine

KINDS = ("answer", "procedure", "test")


def record(corpus: Path, demo: Path, embedder: Embedder, live: ItemFinder) -> None:
    demo.mkdir(exist_ok=True)
    stages: list[dict[str, Any]] = []
    read = _timed(
        stages, "read PDFs", lambda: [extract_document(p) for p in sorted((corpus / "pdf").glob("*.pdf"))]
    )
    documents = {d.info.id: d.info for d in read}
    statements = [s for d in read for s in d.statements]
    index = _timed(stages, "link statements", lambda: Index.build(documents, statements, embedder))
    index.save(demo / "index.json")
    checks = _write_checks(corpus / "guard.yaml", demo / "checks.yaml")
    questions = _sample_questions(corpus / "questions.json")

    (demo / "matches.json").unlink(missing_ok=True)
    finder = RecordedMatcher(demo / "matches.json", live)
    seconds = _record(index, questions, checks, finder, live)
    recording = {
        "machine": f"{platform.machine()} {platform.system()}",
        "build": stages,
        "questions": questions,
        "find_seconds": seconds,
    }
    (demo / "recording.json").write_text(json.dumps(recording, indent=1) + "\n", encoding="utf-8")


def _record(
    index: Index,
    questions: dict[str, list[str]],
    checks: Sequence[Check],
    finder: ItemFinder,
    live: ItemFinder,
) -> dict[str, float]:
    # Impact compares the full set with each set that lacks one document.
    variants = [index, *(index.without(d) for d in index.documents)]
    for variant in variants:
        for check in checks:
            variant.item_for(check.question, check.machine, finder)
    seconds = {}
    for model, asked in questions.items():
        for question in asked:
            index.item_for(question, Machine(model, 1), finder)  # samples name no serial
            labels = [i.label for i in index.items if i.model == model]
            durations = []
            for _ in range(3):
                started = time.perf_counter()
                live.find(question, labels)
                durations.append(time.perf_counter() - started)
            seconds[question] = statistics.median(durations)
    return seconds


def _sample_questions(path: Path) -> dict[str, list[str]]:
    questions: dict[str, list[str]] = {}
    for entry in json.loads(path.read_text(encoding="utf-8")):
        asked = questions.setdefault(entry["model"], [])
        if entry["text"] not in asked:
            asked.append(entry["text"])
    return questions


def _write_checks(source: Path, target: Path) -> list[Check]:
    entries = yaml.safe_load(source.read_text(encoding="utf-8"))["questions"]
    for number, entry in enumerate(entries):
        entry["kind"] = KINDS[number % len(KINDS)]
    target.write_text(yaml.safe_dump({"questions": entries}, sort_keys=False), encoding="utf-8")
    return load_checks(target)


def _timed[T](stages: list[dict[str, Any]], name: str, work: Callable[[], T]) -> T:
    started = time.perf_counter()
    result = work()
    stages.append({"name": name, "seconds": time.perf_counter() - started, "tokens": 0, "cost": 0})
    return result


def main() -> None:  # pragma: no cover - needs the local models
    from revlens.local import FastEmbedder, local_matcher  # noqa: PLC0415 - optional extra

    embedder = FastEmbedder()
    record(Path("corpus/easy"), Path("demo"), embedder, local_matcher(embedder))


if __name__ == "__main__":  # pragma: no cover
    main()
