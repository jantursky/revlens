from datetime import date
from pathlib import Path

import pytest
from reportlab.lib import colors
from reportlab.lib.styles import getSampleStyleSheet
from reportlab.pdfgen.canvas import Canvas
from reportlab.platypus import Paragraph, SimpleDocTemplate, Table, TableStyle

from revlens.extract import extract_document, find_quantities
from revlens.units import Quantity


@pytest.mark.parametrize(
    ("text", "expected"),
    [
        ("Set it to 45 Nm.", [Quantity(45, "Nm")]),
        ("about 65.6 lbf·ft", [Quantity(65.6, "lbf·ft")]),
        ("1000 h, then 8 bar", [Quantity(1000, "h"), Quantity(8, "bar")]),
        ("cool below 40 degrees", []),
        ("model VH-200, serial 3000 and higher", []),
        ("clause 5.1 of MM-VH200", []),
        ("3 hoses", []),
    ],
)
def test_quantities_need_a_known_unit(text: str, expected: list[Quantity]) -> None:
    assert [q for q, _ in find_quantities(text)] == expected


def test_header_of_a_manual_revision(corpus: Path) -> None:
    info = extract_document(corpus / "easy/pdf/MM-VH200-B.pdf").info

    assert (info.id, info.revision, info.model) == ("MM-VH200-B", "B", "VH-200")
    assert (info.issued, info.effective) == (date(2025, 8, 1), date(2025, 8, 1))
    assert (info.serial_from, info.serial_to, info.serial_note) == (None, None, "")
    assert info.supersedes == ("MM-VH200-A", "SB-VH200-01")
    assert info.is_manual


@pytest.mark.parametrize(
    ("name", "serial_from", "serial_to", "note"),
    [
        ("SB-VH200-02", 3000, None, ""),
        ("SB-VH200-04", None, 1999, ""),
        ("SB-TC40-07", None, None, "units fitted with the revised seal carrier"),
    ],
)
def test_serial_applicability(
    corpus: Path, name: str, serial_from: int | None, serial_to: int | None, note: str
) -> None:
    info = extract_document(corpus / f"easy/pdf/{name}.pdf").info

    assert (info.serial_from, info.serial_to, info.serial_note) == (serial_from, serial_to, note)


def test_missing_effective_date_stays_unknown(corpus: Path) -> None:
    assert extract_document(corpus / "easy/pdf/SB-VH200-07.pdf").info.effective is None


def test_table_rows_and_clauses_become_statements_with_positions(corpus: Path) -> None:
    statements = extract_document(corpus / "easy/pdf/MM-VH200-A.pdf").statements
    found = {(s.clause, s.subject): s.quantity for s in statements}

    assert found[("5.1", "Tightening torques cylinder head bolts")] == Quantity(45, "Nm")
    assert found[("6.1", "Nominal operating pressure")] == Quantity(160, "bar")
    assert len(statements) == 8
    for statement in statements:
        x0, top, x1, bottom = statement.box
        assert (statement.page, x0 < x1, top < bottom) == (1, True, True)


def test_a_supersession_sentence_marks_the_value_and_names_the_clause(corpus: Path) -> None:
    (statement,) = extract_document(corpus / "easy/pdf/SB-VH200-01.pdf").statements

    assert (statement.replaces_clause, statement.clause) == ("5.1", "5.1")
    assert statement.subject == "Tightening torques cylinder head bolts"


def test_each_line_of_a_long_section_is_its_own_subject(corpus: Path) -> None:
    statements = extract_document(corpus / "hard/pdf/MM-VH200-A.pdf").statements
    subjects = [s.subject for s in statements]

    assert any("belt guard screws" in s for s in subjects)
    assert len(subjects) == len(set(subjects))


def test_a_file_without_a_header_is_rejected(tmp_path: Path) -> None:

    path = tmp_path / "x.pdf"
    canvas = Canvas(str(path))
    canvas.drawString(72, 700, "Just a letter.")
    canvas.save()

    with pytest.raises(ValueError, match=r"x\.pdf"):
        extract_document(path)


def test_no_row_is_lost_when_a_table_continues_on_the_next_page(tmp_path: Path) -> None:

    style = getSampleStyleSheet()
    lines = (
        "Document MM-X, revision A",
        "Issued 2025-01-01. Effective from: 2025-01-01",
        "Applies to model X, all serial numbers",
    )
    table = Table([["Item", "Torque"]] + [[f"bolt {i}", f"{i} Nm"] for i in range(1, 61)])
    table.setStyle(TableStyle([("GRID", (0, 0), (-1, -1), 0.5, colors.grey)]))
    path = tmp_path / "MM-X.pdf"
    SimpleDocTemplate(str(path)).build(
        [
            Paragraph("Maintenance manual", style["Title"]),
            *(Paragraph(t, style["Normal"]) for t in lines),
            Paragraph("5.1 Torques", style["Heading2"]),
            table,
        ]
    )

    values = [s.quantity.value for s in extract_document(path).statements]

    assert values == list(range(1, 61))


def _bulletin(tmp_path: Path, closing: str) -> Path:
    style = getSampleStyleSheet()
    lines = (
        "Document SB-X, revision 1",
        "Issued 2025-01-01. Effective from: 2025-01-01",
        "Applies to model X, all serial numbers",
    )
    path = tmp_path / "SB-X.pdf"
    SimpleDocTemplate(str(path)).build(
        [
            Paragraph("Service bulletin", style["Title"]),
            *(Paragraph(t, style["Normal"]) for t in lines),
            Paragraph("1 Screw torque", style["Heading2"]),
            Paragraph("The figure is 60 Nm.", style["Normal"]),
            Paragraph(closing, style["Normal"]),
        ]
    )
    return path


@pytest.mark.parametrize(
    "closing",
    [
        "This figure takes precedence over clause 5.1 of MM-X, whatever its revision.",
        "Disregard the number printed in section 5.1 of the manual.",
        "Read this in place of paragraph 5.1.",
    ],
)
def test_unknown_wording_about_a_clause_is_flagged_not_guessed(tmp_path: Path, closing: str) -> None:
    (statement,) = extract_document(_bulletin(tmp_path, closing)).statements

    assert (statement.replaces_clause, statement.unread_clauses) == ("", ("5.1",))


def test_understood_wording_is_not_flagged(tmp_path: Path) -> None:
    path = _bulletin(tmp_path, "This value supersedes clause 5.1 of MM-X, all revisions.")

    (statement,) = extract_document(path).statements

    assert (statement.replaces_clause, statement.unread_clauses) == ("5.1", ())
