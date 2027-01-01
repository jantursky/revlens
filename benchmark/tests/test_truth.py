from datetime import date

from revlens.status import Status
from revlens.units import Quantity
from revlens_bench.spec import Document, Rule
from revlens_bench.truth import resolve_truth


def doc(
    doc_id: str,
    value: float,
    *,
    effective: date | None = date(2025, 1, 1),
    serials: tuple[int | None, int | None] = (None, None),
    replaces_manual: bool = False,
    supersedes_documents: tuple[str, ...] = (),
    serial_note: str = "",
    model: str = "M1",
) -> Document:
    return Document(
        id=doc_id,
        model=model,
        title=doc_id,
        revision="1",
        issued=effective or date(2025, 1, 1),
        effective=effective,
        serial_from=serials[0],
        serial_to=serials[1],
        serial_note=serial_note,
        supersedes_documents=supersedes_documents,
        is_manual=doc_id.startswith("MM"),
        rules=(Rule("torque", "5.1", Quantity(value, "Nm"), replaces_manual=replaces_manual),),
    )


def ask(*documents: Document, serial: int = 100, on: date = date(2025, 6, 1)):
    return resolve_truth(documents, "M1", serial, on, "torque")


def test_single_document_in_force_answers() -> None:
    truth = ask(doc("MM", 40))

    assert (truth.status, truth.quantity, truth.documents) == (Status.ANSWERED, Quantity(40, "Nm"), ("MM",))


def test_effective_date_is_inclusive() -> None:
    assert ask(doc("MM", 40), on=date(2025, 1, 1)).status is Status.ANSWERED
    assert ask(doc("MM", 40), on=date(2024, 12, 31)).status is Status.NOT_FOUND


def test_serial_range_ends_are_inclusive() -> None:
    manual = doc("MM", 40)
    exception = doc("SB", 55, serials=(200, 300), replaces_manual=True)

    values = {s: ask(manual, exception, serial=s).quantity.value for s in (199, 200, 300, 301)}

    assert values == {199: 40, 200: 55, 300: 55, 301: 40}


def test_two_values_without_a_rule_conflict() -> None:
    truth = ask(doc("MM", 40), doc("SB", 55))

    assert (truth.status, truth.quantity, truth.documents) == (Status.CONFLICT, None, ("MM", "SB"))


def test_superseded_document_has_no_effect_at_all() -> None:
    old_bulletin = doc("SB", 55, replaces_manual=True)
    new_manual = doc("MM-B", 60, supersedes_documents=("MM-A", "SB"))

    truth = ask(doc("MM-A", 40), old_bulletin, new_manual)

    assert (truth.quantity, truth.documents) == (Quantity(60, "Nm"), ("MM-B",))


def test_bulletin_that_replaces_the_manual_also_applies_to_a_later_revision() -> None:
    bulletin = doc("SB", 55, replaces_manual=True, effective=date(2024, 6, 1))
    revision_b = doc("MM-B", 40, supersedes_documents=("MM-A",))

    assert ask(bulletin, revision_b).documents == ("SB",)


def test_missing_effective_date_leaves_a_differing_value_undetermined() -> None:
    truth = ask(doc("MM", 40), doc("SB", 55, effective=None, replaces_manual=True))

    assert (truth.status, truth.quantity) == (Status.UNDETERMINED, None)


def test_unclear_serial_applicability_is_undetermined() -> None:
    bulletin = doc("SB", 55, serial_note="units with the revised pump", replaces_manual=True)

    assert ask(doc("MM", 40), bulletin).status is Status.UNDETERMINED


def test_unclear_document_that_agrees_changes_nothing() -> None:
    assert ask(doc("MM", 40), doc("SB", 40, effective=None)).status is Status.ANSWERED


def test_other_models_are_ignored() -> None:
    assert ask(doc("MM", 40), doc("X", 99, model="M2")).quantity == Quantity(40, "Nm")
