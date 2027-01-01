"""Documents worded a little differently from the corpus must never give a confident wrong value."""

from collections.abc import Sequence
from datetime import date
from pathlib import Path
from typing import Any

import numpy as np
import pytest
from fakes import CoverageReranker, WordEmbedder
from reportlab.lib.styles import getSampleStyleSheet
from reportlab.platypus import Paragraph, SimpleDocTemplate, Table

from revlens.cli import main
from revlens.extract import find_quantities
from revlens.guard_file import load_checks
from revlens.index import Answer, Index, build_index
from revlens.matching import Matcher, RecordedMatcher
from revlens.model import Machine
from revlens.status import Status
from revlens.units import Quantity, same_quantity
from revlens.verify import verify

TODAY = date(2026, 6, 1)
HEAD = "cylinder head bolts torque"
DRAIN = "drain plug torque"
VALVE = "relief valve opening pressure"
SUPERSEDES_5 = "This value supersedes clause 5.1 of MM-A."
SUPERSEDES_6 = "This value supersedes clause 6.1 of MM-A."
SET_65 = f"Set to 65 Nm. {SUPERSEDES_5}"

Block = str | list[list[str]]


def pdf(
    folder: Path,
    document: str,
    blocks: Sequence[Block],
    *,
    title: str = "Service bulletin",
    issued: str = "2026-01-01",
    effective: str | None = None,
    applies: str = "all serial numbers",
    extra: Sequence[str] = (),
    supersedes: str = "",
    filename: str = "",
) -> None:
    style = getSampleStyleSheet()
    header = [
        f"Document {document}, revision 1",
        f"Issued {issued}. Effective from: {effective or issued}",
        f"Applies to model ZQ-9, {applies}",
        *extra,
        *([f"Supersedes: {supersedes}"] if supersedes else []),
    ]
    story: list[Any] = [Paragraph(title, style["Title"])]
    story += [Paragraph(line, style["Normal"]) for line in header]
    for block in blocks:
        if isinstance(block, list):
            story.append(Table(block, style=[("GRID", (0, 0), (-1, -1), 0.5, "grey")]))
        elif block.startswith("#"):
            story.append(Paragraph(block[1:], style["Heading2"]))
        else:
            story.append(Paragraph(block, style["Normal"]))
    SimpleDocTemplate(str(folder / (filename or f"{document}.pdf"))).build(story)


def manual(folder: Path, **options: Any) -> None:
    options = {"title": "Maintenance manual", "issued": "2025-01-01"} | options
    blocks: list[Block] = [
        "#5.1 Tightening torques",
        [["Item", "Torque"], ["cylinder head bolts", "52 Nm"], ["drain plug", "30 Nm"]],
        "#6.1 Relief valve opening pressure",
        "The relief valve opening pressure is 180 bar.",
    ]
    pdf(folder, "MM-A", blocks, **options)


def bulletin(folder: Path, *blocks: Block, heading: str = "#1 Cylinder head bolts", **options: Any) -> None:
    pdf(folder, "SB-1", [heading, *blocks], **options)


def ask(folder: Path, question: str = HEAD, serial: int = 1000, embed: bool = True) -> Answer:
    index = build_index(folder, WordEmbedder() if embed else None)
    finder = Matcher(WordEmbedder(), CoverageReranker(), min_score=0.5)
    return verify(index.ask(question, Machine("ZQ-9", serial), TODAY, finder), folder)


def no_value(answer: Answer) -> None:
    assert (answer.status, answer.quantity) == (Status.UNDETERMINED, None)


def value(answer: Answer, expected: float, unit: str = "Nm") -> None:
    assert (answer.status, answer.quantity) == (Status.ANSWERED, Quantity(expected, unit))


@pytest.mark.parametrize(
    "wording",
    [
        "52 ± 5 Nm",
        "52 +/- 5 Nm",
        "52,5 Nm",
        "50\u201360 Nm",
        "50-60 Nm",
        "50 to 60 Nm",
        "1 200 psi",
        "1/2 h",
    ],
)
def test_part_of_a_longer_number_is_not_a_value(wording: str, tmp_path: Path) -> None:
    assert [q for q, _ in find_quantities(f"Set to {wording}.")] == []

    pdf(tmp_path, "MM-A", ["#5.1 Cylinder head bolts torque", f"Set to {wording}."], title="Manual")

    no_value(ask(tmp_path))


def test_thousands_separators_are_read() -> None:
    assert [q for q, _ in find_quantities("Set to 1,200 psi.")] == [Quantity(1200, "psi")]


@pytest.mark.parametrize(
    "text",
    [
        "The value in clause 5.1 of MM-A is withdrawn. Do not tighten these bolts.",
        "The value of 52 Nm in clause 5.1 of MM-A must no longer be used.",
        f"Set to 6.5 kgf·m. {SUPERSEDES_5}",
    ],
)
def test_a_bulletin_that_cannot_be_read_blocks_the_old_value(text: str, tmp_path: Path) -> None:
    manual(tmp_path)
    bulletin(tmp_path, text)

    no_value(ask(tmp_path))


def test_a_successor_of_unknown_date_that_omits_the_item_blocks_it(tmp_path: Path) -> None:
    manual(tmp_path)
    pdf(
        tmp_path,
        "MM-B",
        ["#6.1 Relief valve opening pressure", "The relief valve opening pressure is 180 bar."],
        title="Maintenance manual",
        effective="not stated",
        supersedes="MM-A",
    )

    no_value(ask(tmp_path))


def test_an_older_bulletin_does_not_override_a_newer_manual(tmp_path: Path) -> None:
    manual(tmp_path)
    bulletin(tmp_path, f"Set to 60 Nm. {SUPERSEDES_5}", issued="2025-03-01")
    pdf(
        tmp_path,
        "MM-B",
        ["#5.1 Tightening torques", [["Item", "Torque"], ["cylinder head bolts", "70 Nm"]]],
        title="Maintenance manual",
        issued="2026-02-01",
        supersedes="MM-A",
    )

    assert ask(tmp_path).status is Status.CONFLICT


@pytest.mark.parametrize("head_first", [True, False])
def test_each_section_of_a_bulletin_keeps_its_own_clause(head_first: bool, tmp_path: Path) -> None:
    manual(tmp_path)
    head = ["#1 Cylinder head bolts", SET_65]
    valve = ["#2 Relief valve opening pressure", f"Set to 150 bar. {SUPERSEDES_6}"]
    pdf(tmp_path, "SB-1", head + valve if head_first else valve + head)

    value(ask(tmp_path), 65)
    value(ask(tmp_path, VALVE), 150, "bar")
    value(ask(tmp_path, DRAIN), 30)


@pytest.mark.parametrize(
    "text",
    [
        "Read section 2.1 first. Set to 65 Nm. This takes precedence over clause 5.1 of MM-A.",
        "Set to 65 Nm. This value supersedes clauses 5.1 and 5.2 of MM-A.",
        "For trial units the value is 65 Nm. Nothing here supersedes clause 5.1 of MM-A.",
    ],
)
def test_several_plural_or_negated_references_are_not_guessed(text: str, tmp_path: Path) -> None:
    manual(tmp_path)
    bulletin(tmp_path, text)

    no_value(ask(tmp_path))


def test_a_table_with_previous_and_new_values_is_not_guessed(tmp_path: Path) -> None:
    manual(tmp_path)
    table = [["Item", "Previous", "New"], ["cylinder head bolts", "52 Nm", "65 Nm"]]
    bulletin(tmp_path, table, "This table supersedes clause 5.1 of MM-A.")

    no_value(ask(tmp_path))


def test_a_table_with_one_column_per_serial_range_is_not_guessed(tmp_path: Path) -> None:
    table = [
        ["Item", "Serial up to 3999", "Serial 4000 and higher"],
        ["cylinder head bolts", "52 Nm", "65 Nm"],
    ]
    pdf(tmp_path, "MM-A", ["#5.1 Tightening torques", table], title="Maintenance manual")

    no_value(ask(tmp_path, serial=5000))


def test_an_exception_on_the_next_header_line_is_not_lost(tmp_path: Path) -> None:
    manual(tmp_path)
    bulletin(tmp_path, SET_65, extra=["except serial numbers 900 to 1100"])

    no_value(ask(tmp_path))


@pytest.mark.parametrize("question", [HEAD, DRAIN])
def test_a_value_for_an_unknown_item_is_not_moved_to_another_item(question: str, tmp_path: Path) -> None:
    manual(tmp_path)
    bulletin(tmp_path, f"Set to 9 Nm. {SUPERSEDES_5}", heading="#1 Guard fastening screws")

    no_value(ask(tmp_path, question))


def test_a_renamed_item_without_an_embedder_is_not_missed(tmp_path: Path) -> None:
    manual(tmp_path)
    bulletin(tmp_path, SET_65, heading="#1 Head fastener torque")

    no_value(ask(tmp_path, embed=False))


def test_a_bulletin_to_a_manual_is_not_a_manual(tmp_path: Path) -> None:
    manual(tmp_path)
    bulletin(tmp_path, SET_65, title="Service bulletin to the maintenance manual")

    value(ask(tmp_path), 65)


def test_an_upper_case_extension_is_read(tmp_path: Path) -> None:
    manual(tmp_path)
    bulletin(tmp_path, SET_65, filename="SB-1.PDF")

    value(ask(tmp_path), 65)


def test_documents_in_subfolders_are_not_skipped_silently(tmp_path: Path) -> None:
    manual(tmp_path)
    (tmp_path / "new").mkdir()
    bulletin(tmp_path / "new", SET_65)

    with pytest.raises(ValueError, match="subfolder"):
        build_index(tmp_path)


def test_values_in_one_unit_are_compared_exactly() -> None:
    assert not same_quantity(Quantity(200, "bar"), Quantity(198, "bar"))
    assert same_quantity(Quantity(89, "Nm"), Quantity(65.6, "lbf·ft"))


@pytest.mark.parametrize(
    "question",
    [
        "cylinder head bolts torque on the ZQ-7",
        "cylinder head bolts torque for serial number 9999",
        "relief valve closing pressure",
    ],
)
def test_a_question_about_something_else_is_not_answered(question: str, tmp_path: Path) -> None:
    manual(tmp_path)

    assert ask(tmp_path, question).status is Status.NOT_FOUND


def test_naming_the_selected_machine_in_the_question_is_fine(tmp_path: Path) -> None:
    manual(tmp_path)

    value(ask(tmp_path, "cylinder head bolts torque on the ZQ-9, serial number 1000"), 52)


def test_the_command_line_names_the_item_and_checks_citations(
    tmp_path: Path, capsys: pytest.CaptureFixture[str]
) -> None:
    manual(tmp_path)
    saved = tmp_path / "index.json"
    build_index(tmp_path).save(saved)
    matches = tmp_path / "matches.json"
    finder = RecordedMatcher(matches, Matcher(WordEmbedder(), CoverageReranker(), min_score=0.5))
    Index.load(saved).ask(HEAD, Machine("ZQ-9", 1000), TODAY, finder)
    saved.write_text(saved.read_text().replace('"value": 52', '"value": 99'))
    command = ["ask", HEAD, "--index", str(saved), "--model", "ZQ-9", "--serial", "1000"]
    command += ["--date", TODAY.isoformat(), "--recordings", str(matches)]

    assert main([*command, "--pdfs", str(tmp_path)]) == 0

    printed = capsys.readouterr().out
    assert printed.startswith("undetermined")
    assert "item: Tightening torques cylinder head bolts" in printed


def test_a_broken_index_is_not_reported_as_a_failed_check(tmp_path: Path) -> None:
    checks = tmp_path / "checks.yaml"
    checks.write_text(_guard(serial="1000", day="2026-06-01"))
    (tmp_path / "index.json").write_text("{}")

    assert main(["guard", str(checks), "--index", str(tmp_path / "index.json")]) == 2


def _guard(serial: str, day: str) -> str:
    return (
        f"questions:\n- question: torque\n  model: ZQ-9\n  serial: {serial}\n  date: {day}\n"
        "  expect: {status: answered, value: 52, unit: Nm}\n"
    )


@pytest.mark.parametrize(("serial", "day"), [("01000", "2026-06-01"), ("1000", "2026-06-01 10:00:00")])
def test_guard_serials_and_dates_are_plain(serial: str, day: str, tmp_path: Path) -> None:
    path = tmp_path / "checks.yaml"
    path.write_text(_guard(serial, day))

    with pytest.raises(ValueError, match="guard file"):
        load_checks(path)


class EverythingAlike:
    """An embedding model that finds every label similar, as real ones nearly do within one domain."""

    def embed(self, texts: list[str]) -> np.ndarray:
        return np.ones((len(texts), 3))


def test_similar_embeddings_alone_do_not_pick_among_several_items(tmp_path: Path) -> None:
    manual(tmp_path)
    bulletin(tmp_path, f"Set to 9 Nm. {SUPERSEDES_5}", heading="#1 Guard fastening screws")
    index = build_index(tmp_path, EverythingAlike())
    finder = Matcher(WordEmbedder(), CoverageReranker(), min_score=0.5)

    no_value(index.ask(HEAD, Machine("ZQ-9", 1000), TODAY, finder))


def test_deeper_clause_numbers_are_headings_too(tmp_path: Path) -> None:
    blocks = ["#5.1 Cylinder head bolts torque", "Set to 52 Nm.", "#5.1.2 Drain plug torque", "Set to 30 Nm."]
    pdf(tmp_path, "MM-A", blocks, title="Maintenance manual")

    value(ask(tmp_path, DRAIN), 30)
