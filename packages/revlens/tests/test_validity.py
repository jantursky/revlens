from dataclasses import replace
from datetime import date

from revlens.model import DocumentInfo, Machine, Statement
from revlens.status import Status
from revlens.units import Quantity
from revlens.validity import resolve


def statement(doc: str, value: float, *, replaces: str = "") -> Statement:
    return Statement(
        doc,
        "5.1",
        "head bolts",
        Quantity(value, "Nm"),
        1,
        (0, 0, 1, 1),
        f"{value} Nm",
        replaces,
        replaces_document="MM" if replaces else "",
    )


def info(doc: str, **changes: object) -> DocumentInfo:
    fields: dict[str, object] = {
        "id": doc,
        "revision": "1",
        "model": "M1",
        "issued": date(2025, 1, 1),
        "effective": date(2025, 1, 1),
        "is_manual": doc.startswith("MM"),
    }
    return DocumentInfo(**(fields | changes))  # type: ignore[arg-type]


def ask(documents, statements, *, serial: int = 100, on: date = date(2025, 6, 1)):
    return resolve({d.id: d for d in documents}, statements, Machine("M1", serial), on)


def test_answer_names_its_source_and_why_others_do_not_count() -> None:
    result = ask(
        [info("MM"), info("SB", serial_from=500), info("NEW", effective=date(2026, 1, 1))],
        [statement("MM", 40), statement("SB", 55), statement("NEW", 60)],
    )

    assert (result.status, result.quantity) == (Status.ANSWERED, Quantity(40, "Nm"))
    assert [s.document for s in result.sources] == ["MM"]
    assert {(e.statement.document, e.reason) for e in result.excluded} == {
        ("SB", "this serial number is outside its range"),
        ("NEW", "not effective until 2026-01-01"),
    }


def test_replacement_drops_the_manual_value_and_says_so() -> None:
    result = ask([info("MM"), info("SB")], [statement("MM", 40), statement("SB", 55, replaces="5.1")])

    assert result.quantity == Quantity(55, "Nm")
    assert [(e.statement.document, e.reason) for e in result.excluded] == [("MM", "replaced by SB")]


def test_superseded_document_has_no_effect() -> None:
    result = ask(
        [info("MM-A"), info("SB"), info("MM-B", supersedes=("MM-A", "SB"))],
        [statement("MM-A", 40), statement("SB", 55, replaces="5.1"), statement("MM-B", 60)],
    )

    assert result.quantity == Quantity(60, "Nm")
    assert {e.reason for e in result.excluded} == {"superseded by MM-B"}


def test_two_values_without_a_rule_conflict() -> None:
    result = ask([info("MM"), info("SB")], [statement("MM", 40), statement("SB", 55)])

    assert (result.status, result.quantity) == (Status.CONFLICT, None)
    assert {s.document for s in result.sources} == {"MM", "SB"}


def test_unknown_applicability_that_could_change_the_value_is_undetermined() -> None:
    for unclear in (info("SB", effective=None), info("SB", serial_note="revised units")):
        result = ask([info("MM"), unclear], [statement("MM", 40), statement("SB", 55, replaces="5.1")])

        assert (result.status, result.quantity) == (Status.UNDETERMINED, None)


def test_nothing_in_force_is_not_found() -> None:
    assert ask([info("MM")], [statement("MM", 40)], on=date(2024, 12, 31)).status is Status.NOT_FOUND
    assert ask([info("MM", model="M2")], [statement("MM", 40)]).status is Status.NOT_FOUND


def test_a_reference_that_was_not_understood_leaves_a_differing_value_undetermined() -> None:
    unread = replace(statement("SB", 55), unread_clauses=("5.1",))

    result = ask([info("MM"), info("SB")], [statement("MM", 40), unread])

    assert (result.status, result.quantity) == (Status.UNDETERMINED, None)
    assert [e.reason for e in result.excluded] == ["cannot tell how it relates to clause 5.1"]


def test_an_unread_reference_in_a_superseded_document_no_longer_matters() -> None:
    unread = replace(statement("SB", 55), unread_clauses=("5.1",))

    result = ask([info("MM-B", supersedes=("SB",)), info("SB")], [statement("MM-B", 40), unread])

    assert result.quantity == Quantity(40, "Nm")
