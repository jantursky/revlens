from dataclasses import replace
from datetime import date
from pathlib import Path

import pytest
from fakes import CoverageReranker, WordEmbedder

from revlens.index import Index, build_index
from revlens.llm import RecordingMissing
from revlens.matching import Matcher, RecordedMatcher
from revlens.model import DocumentInfo, Machine, Statement
from revlens.status import Status
from revlens.units import Quantity
from revlens.verify import verify

HEAD = "What is the tightening torque of the cylinder head bolts?"
VH = Machine("VH-200", 1000)
TODAY = date(2026, 3, 1)


def matcher() -> Matcher:
    return Matcher(WordEmbedder(), CoverageReranker(), min_score=0.7)


@pytest.fixture(scope="module")
def index(corpus: Path) -> Index:
    return build_index(corpus / "easy/pdf")


def test_statements_of_one_item_are_linked_across_revisions_and_bulletins(index: Index) -> None:
    item = next(i for i in index.items if i.model == "VH-200" and "head" in i.label)

    assert {s.document for s in item.statements} == {"MM-VH200-A", "SB-VH200-01", "MM-VH200-B"}


def test_the_same_question_has_different_answers_by_machine_and_date(index: Index) -> None:
    early = index.ask(HEAD, VH, date(2024, 3, 1), matcher())
    late = index.ask(HEAD, VH, TODAY, matcher())

    assert (early.quantity, late.quantity) == (Quantity(45, "Nm"), Quantity(52, "Nm"))
    assert [s.document for s in late.sources] == ["MM-VH200-B"]
    assert "superseded by MM-VH200-B" in {e.reason for e in late.excluded}


def test_conflicting_bulletins_are_reported_without_a_value(index: Index) -> None:
    answer = index.ask("What is the filter replacement interval?", VH, TODAY, matcher())

    assert (answer.status, answer.quantity) == (Status.CONFLICT, None)


def test_an_unrelated_question_is_not_found(index: Index) -> None:
    answer = index.ask("What is the coolant flush interval?", VH, TODAY, matcher())

    assert (answer.status, answer.sources) == (Status.NOT_FOUND, ())


def test_unknown_model_is_not_found(index: Index) -> None:
    assert index.ask(HEAD, Machine("ZZ-1", 1), TODAY, matcher()).status is Status.NOT_FOUND


def test_a_value_without_a_supersession_sentence_still_conflicts_with_the_manual() -> None:
    documents = {
        name: DocumentInfo(name, "1", "M1", date(2025, 1, 1), date(2025, 1, 1), is_manual=name == "MM")
        for name in ("MM", "SB")
    }
    statements = [
        Statement(name, clause, subject, Quantity(value, "Nm"), 1, (0, 0, 1, 1), subject)
        for name, clause, subject, value in (
            ("MM", "5.1", "Tightening torques cylinder head bolts", 45),
            ("SB", "1", "Tightening torque of the cylinder head bolts", 60),
        )
    ]
    index = Index.build(documents, statements, WordEmbedder())

    assert index.ask(HEAD, Machine("M1", 1), TODAY, matcher()).status is Status.CONFLICT


def test_index_survives_saving_and_loading(index: Index, tmp_path: Path) -> None:
    index.save(tmp_path / "index.json")

    assert Index.load(tmp_path / "index.json") == index


def test_recorded_matching_replays_and_fails_on_unknown_questions(index: Index, tmp_path: Path) -> None:
    path = tmp_path / "matches.json"
    first = index.ask(HEAD, VH, TODAY, RecordedMatcher(path, matcher()))

    assert index.ask(HEAD, VH, TODAY, RecordedMatcher(path)) == first
    with pytest.raises(RecordingMissing):
        index.ask("Something new?", VH, TODAY, RecordedMatcher(path))


def test_citations_are_checked_against_the_page(index: Index, corpus: Path) -> None:
    answer = index.ask(HEAD, VH, TODAY, matcher())
    forged = replace(answer, sources=(replace(answer.sources[0], quantity=Quantity(99, "Nm")),))

    assert verify(answer, corpus / "easy/pdf") == answer
    checked = verify(forged, corpus / "easy/pdf")
    assert (checked.status, checked.quantity) == (Status.UNDETERMINED, None)


def test_the_shortlist_of_candidates_can_come_from_elsewhere() -> None:
    finder = Matcher(
        WordEmbedder(), CoverageReranker(), min_score=0.5, shortlist=lambda question, labels: [1]
    )

    assert finder.find("head torque", ["head torque", "torque"]) == 1
