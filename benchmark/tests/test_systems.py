from pathlib import Path

import pytest
from fakes import CoverageReranker, WordEmbedder

from revlens.index import build_index
from revlens.matching import Matcher
from revlens_bench.catalog import documents
from revlens_bench.features import score_guard, score_impact, score_timeline
from revlens_bench.generate import generate
from revlens_bench.revlens_system import RevlensSystem
from revlens_bench.run import load_questions, run_system


@pytest.fixture(scope="module")
def corpus(tmp_path_factory: pytest.TempPathFactory) -> Path:
    target = tmp_path_factory.mktemp("easy")
    generate(target)
    return target


@pytest.fixture(scope="module")
def matcher() -> Matcher:
    return Matcher(WordEmbedder(), CoverageReranker(), min_score=0.7)


def test_revlens_answers_every_easy_question(corpus: Path, matcher: Matcher) -> None:
    system = RevlensSystem(build_index(corpus / "pdf"), corpus / "pdf", matcher)

    rows = run_system(system, load_questions(corpus / "questions.json"), documents())

    assert [r for r in rows if not r["outcome"].startswith("correct")] == []
    assert sum(r["input_tokens"] + r["output_tokens"] for r in rows) == 0


def test_features_are_scored_against_the_ground_truth(corpus: Path, matcher: Matcher) -> None:
    index = build_index(corpus / "pdf")

    timeline = score_timeline(index, corpus, matcher)
    impact = score_impact(index, corpus, matcher)
    guard = score_guard(index, corpus, matcher)

    assert timeline["correct"] == timeline["timelines"] == 72
    assert (impact["precision"], impact["recall"]) == (1.0, 1.0)
    assert (guard["checks"], guard["failed_on_unchanged"]) == (12, 0)
    assert guard["planted_caught"] == guard["planted_changes"] >= 6
