from datetime import date
from pathlib import Path

import pdfplumber
import pytest

from revlens.extract import extract_document
from revlens.status import Status
from revlens.units import Quantity
from revlens_bench.catalog import MACHINES, documents
from revlens_bench.generate import build_questions, generate
from revlens_bench.hard import hard_documents
from revlens_bench.truth import resolve_truth

DOCS = hard_documents()
VH = MACHINES[0]


@pytest.fixture(scope="module")
def corpus(tmp_path_factory):
    target = tmp_path_factory.mktemp("hard")
    generate(target, DOCS)
    return target


def _text(path):
    with pdfplumber.open(path) as pdf:
        return len(pdf.pages), " ".join(" ".join(p.extract_text() for p in pdf.pages).split())


def test_hard_set_is_a_superset_with_sibling_models() -> None:
    assert {d.id for d in documents()} < {d.id for d in DOCS}
    assert {f"{m.model}X" for m in MACHINES} <= {d.model for d in DOCS}
    assert len({d.id for d in DOCS}) == len(DOCS)


def test_manuals_are_long_and_full_of_other_numbers(corpus) -> None:
    pages, text = _text(corpus / "pdf" / f"MM-{VH.code}-A.pdf")

    assert pages >= 4
    assert text.count(" Nm") >= 10


def test_every_value_is_readable_in_its_pdf(corpus) -> None:
    for document in DOCS:
        _, text = _text(corpus / "pdf" / f"{document.id}.pdf")
        for rule in document.rules:
            assert f"{rule.quantity.value:g} {rule.quantity.unit}" in text, (document.id, rule)


def test_a_bulletin_chain_replaces_the_earlier_bulletin() -> None:
    truth = resolve_truth(DOCS, VH.model, 1000, date(2026, 3, 1), "oil_interval")

    assert truth.documents == (f"SB-{VH.code}-08",)
    assert truth.quantity == Quantity(VH.hours[0] // 2, "h")


def test_a_sibling_model_never_changes_the_answer() -> None:
    truth = resolve_truth(DOCS, VH.model, 1000, date(2024, 3, 1), "head_bolt_torque")

    assert (truth.status, truth.quantity) == (Status.ANSWERED, Quantity(VH.torques[0], "Nm"))


def test_hard_questions_keep_enough_abstention_cases() -> None:
    statuses = [q["expected"]["status"] for q in build_questions(DOCS)]

    assert len(statuses) == 198
    assert statuses.count("conflict") >= 9
    assert statuses.count("undetermined") >= 9


def test_some_bulletins_word_the_item_differently_from_the_manual() -> None:
    assert any(rule.wording for d in DOCS for rule in d.rules)


def test_committed_hard_corpus_is_what_the_generator_writes(corpus) -> None:
    committed = Path(__file__).parents[2] / "corpus" / "hard"
    fresh = sorted(p.relative_to(corpus) for p in corpus.rglob("*") if p.is_file())

    assert sorted(p.relative_to(committed) for p in committed.rglob("*") if p.suffix) == fresh
    for name in fresh:
        assert (committed / name).read_bytes() == (corpus / name).read_bytes(), name


def test_every_specified_value_is_extracted_from_the_dev_machines(corpus) -> None:
    dev = {name for m in MACHINES if m.split == "dev" for name in (m.model, f"{m.model}X")}
    for document in (d for d in DOCS if d.model in dev):
        found = {s.quantity for s in extract_document(corpus / "pdf" / f"{document.id}.pdf").statements}
        assert {r.quantity for r in document.rules} <= found, document.id
