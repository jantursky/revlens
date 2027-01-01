import json
from datetime import date
from pathlib import Path

import pdfplumber
import pytest
import yaml

from revlens.status import Status
from revlens_bench.catalog import MACHINES, documents
from revlens_bench.generate import build_questions, generate, intervals
from revlens_bench.truth import resolve_truth

DOCS = documents()


@pytest.fixture(scope="module")
def corpus(tmp_path_factory: pytest.TempPathFactory) -> Path:
    target = tmp_path_factory.mktemp("corpus")
    generate(target)
    return target


def test_questions_cover_every_status_and_both_splits() -> None:
    questions = build_questions(DOCS)

    assert len(questions) >= 150
    assert {q["expected"]["status"] for q in questions} == {s.value for s in Status}
    assert {q["split"] for q in questions} == {"dev", "held_out"}
    assert len({q["id"] for q in questions}) == len(questions)


def test_conflicts_and_undetermined_cases_are_numerous_enough_to_measure() -> None:
    statuses = [q["expected"]["status"] for q in build_questions(DOCS)]

    assert statuses.count("conflict") >= 9
    assert statuses.count("undetermined") >= 9


def test_questions_are_deterministic() -> None:
    assert build_questions(DOCS) == build_questions(DOCS)


def test_every_value_is_readable_in_its_pdf(corpus: Path) -> None:
    for document in DOCS:
        with pdfplumber.open(corpus / "pdf" / f"{document.id}.pdf") as pdf:
            text = " ".join(page.extract_text() for page in pdf.pages)
        text = " ".join(text.split())
        for rule in document.rules:
            assert f"{rule.quantity.value:g} {rule.quantity.unit}" in text, (document.id, rule)


def test_pdfs_are_byte_identical_between_runs(corpus: Path, tmp_path: Path) -> None:
    generate(tmp_path)

    for first in sorted((corpus / "pdf").iterdir()):
        assert first.read_bytes() == (tmp_path / "pdf" / first.name).read_bytes(), first.name


def test_intervals_start_where_the_answer_changes() -> None:
    model = MACHINES[0].model
    result = intervals(DOCS, model, 1000, "head_bolt_torque")

    assert [i["from"] for i in result] == ["2024-01-15", "2024-06-01"]
    assert result[1]["caused_by"] == [f"SB-{MACHINES[0].code}-01"]
    for interval in result:
        day = date.fromisoformat(interval["from"])
        truth = resolve_truth(DOCS, model, 1000, day, "head_bolt_torque")
        assert interval["expected"]["status"] == truth.status.value


def test_change_impact_lists_only_saved_items_that_differ(corpus: Path) -> None:
    changes = json.loads((corpus / "changes.json").read_text())

    bulletin = next(c for c in changes if c["added"] == f"SB-{MACHINES[0].code}-02")
    affected = {
        (i["parameter"], i["serial"] >= MACHINES[0].pressure_exception_from) for i in bulletin["invalidated"]
    }

    assert affected == {("operating_pressure", True)}
    assert bulletin["unchanged_count"] > 0


def test_guard_file_entries_match_the_truth(corpus: Path) -> None:
    entries = yaml.safe_load((corpus / "guard.yaml").read_text())["questions"]

    assert len(entries) >= 10
    for entry in entries:
        truth = resolve_truth(DOCS, entry["model"], entry["serial"], entry["date"], entry["parameter"])
        assert entry["expect"]["status"] == truth.status.value


def test_committed_corpus_is_what_the_generator_writes(corpus: Path) -> None:
    committed = Path(__file__).parents[2] / "corpus" / "easy"
    fresh = sorted(p.relative_to(corpus) for p in corpus.rglob("*") if p.is_file())

    assert sorted(p.relative_to(committed) for p in committed.rglob("*") if p.suffix) == fresh
    for name in fresh:
        assert (committed / name).read_bytes() == (corpus / name).read_bytes(), name
