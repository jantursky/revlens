from datetime import date
from itertools import pairwise
from pathlib import Path

import pytest

from revlens.index import Index, build_index
from revlens.review import Kind, comparable_pairs, compare, findings, serial_segments

TODAY = date(2026, 3, 1)


@pytest.fixture(scope="module")
def index(corpus: Path) -> Index:
    return build_index(corpus / "easy/pdf")


def test_serial_segments_split_where_applicability_changes(index: Index) -> None:
    segments = serial_segments(index, "VH-200")

    assert segments[0][0] == 1
    assert segments[-1][1] is None
    assert all(end is not None and end + 1 == start for (_, end), (start, _) in pairwise(segments))


def test_conflicts_are_found_with_both_sources_and_no_value(index: Index) -> None:
    conflict = next(f for f in findings(index, TODAY) if f.kind is Kind.CONFLICT and f.model == "VH-200")

    assert len({s.document for s in conflict.statements}) == 2
    assert conflict.current is None
    assert conflict.serials


def test_a_superseded_value_that_differs_is_reported_as_outdated(index: Index) -> None:
    outdated = [
        f
        for f in findings(index, TODAY)
        if f.kind is Kind.OUTDATED and f.model == "VH-200" and "head" in f.item
    ]

    assert any(s.document == "MM-VH200-A" for f in outdated for s in f.statements)
    assert all(f.current is not None for f in outdated)


def test_nothing_is_outdated_before_the_newer_documents_exist(index: Index) -> None:
    assert findings(index, date(2020, 1, 1)) == []


def test_finding_ids_are_unique_and_stable(index: Index) -> None:
    first, second = findings(index, TODAY), findings(index, TODAY)

    assert [f.id for f in first] == [f.id for f in second]
    assert len({f.id for f in first}) == len(first)


def test_revisions_and_bulletins_are_offered_for_comparison(index: Index) -> None:
    pairs = comparable_pairs(index, "VH-200")

    assert ("MM-VH200-A", "MM-VH200-B") in pairs
    assert any(new.startswith("SB-") for _, new in pairs)


def test_compare_marks_the_changed_values(index: Index) -> None:
    rows = compare(index, "MM-VH200-A", "MM-VH200-B")
    head = next(r for r in rows if "head" in r.item)

    assert head.old is not None
    assert head.new is not None
    assert (head.old.quantity.value, head.new.quantity.value, head.changed) == (45, 52, True)
    assert any(not r.changed for r in rows)


def test_a_bulletin_is_compared_only_on_what_it_states(index: Index) -> None:
    _, bulletin = next(p for p in comparable_pairs(index, "VH-200") if p[1].startswith("SB-"))
    old = next(o for o, n in comparable_pairs(index, "VH-200") if n == bulletin)

    assert all(r.new is not None for r in compare(index, old, bulletin))


def test_comparing_an_unknown_document_is_an_error(index: Index) -> None:
    with pytest.raises(KeyError):
        compare(index, "MM-VH200-A", "nope")
