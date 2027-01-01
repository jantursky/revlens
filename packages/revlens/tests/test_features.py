from datetime import date
from pathlib import Path

import pytest
from fakes import CoverageReranker, WordEmbedder

from revlens.cli import main
from revlens.features import Check, impact, run_checks, timeline
from revlens.index import Index, build_index
from revlens.matching import Matcher, RecordedMatcher
from revlens.model import Machine
from revlens.status import Status
from revlens.units import Quantity

HEAD = "What is the tightening torque of the cylinder head bolts?"
VH = Machine("VH-200", 1000)


def matcher() -> Matcher:
    return Matcher(WordEmbedder(), CoverageReranker(), min_score=0.7)


def check(value: int) -> Check:
    return Check("head", "test", HEAD, VH, date(2026, 3, 1), Status.ANSWERED, Quantity(value, "Nm"))


@pytest.fixture(scope="module")
def index(corpus: Path) -> Index:
    return build_index(corpus / "easy/pdf")


def test_timeline_names_the_document_behind_each_change(index: Index) -> None:
    periods = timeline(index, HEAD, VH, matcher())

    assert [(p.start, p.answer.quantity.value, p.caused_by) for p in periods] == [
        (date(2024, 1, 15), 45, ("MM-VH200-A",)),
        (date(2024, 6, 1), 52, ("SB-VH200-01",)),
    ]


def test_impact_lists_only_changed_items_with_the_new_evidence(index: Index) -> None:
    before = index.without("SB-VH200-01", "MM-VH200-B")
    unrelated = Check(
        "oil",
        "answer",
        "What is the oil change interval?",
        VH,
        date(2026, 3, 1),
        Status.ANSWERED,
        Quantity(750, "h"),
    )

    changes = impact(before, index, [check(45), unrelated], matcher())

    assert [(c.check.id, c.before.quantity.value, c.after.quantity.value) for c in changes] == [
        ("head", 45, 52)
    ]
    assert {s.document for s in changes[0].evidence} == {"MM-VH200-B"}


def test_checks_report_only_answers_that_differ(index: Index) -> None:
    assert run_checks(index, [check(52)], matcher()) == []

    (failure,) = run_checks(index, [check(45)], matcher())
    assert failure.answer.quantity == Quantity(52, "Nm")


def _guard_file(path: Path, value: int) -> Path:
    path.write_text(
        f"""questions:
- id: head
  question: {HEAD}
  model: VH-200
  serial: 1000
  date: 2026-03-01
  expect: {{status: answered, value: {value}, unit: Nm}}
""",
        encoding="utf-8",
    )
    return path


def test_guard_command_exit_codes(index: Index, tmp_path: Path, capsys: pytest.CaptureFixture[str]) -> None:
    index.save(tmp_path / "index.json")
    recordings = tmp_path / "matches.json"
    index.ask(HEAD, VH, date(2026, 3, 1), RecordedMatcher(recordings, matcher()))

    def run(value: int, record: Path = recordings) -> int:
        guard = _guard_file(tmp_path / "guard.yaml", value)
        return main(
            ["guard", str(guard), "--index", str(tmp_path / "index.json"), "--recordings", str(record)]
        )

    assert run(52) == 0
    assert run(45) == 1
    assert "MM-VH200-B" in capsys.readouterr().out
    assert run(52, tmp_path / "none.json") == 2
    assert "No recording" in capsys.readouterr().err


def test_malformed_guard_file_is_an_error_not_a_pass(tmp_path: Path, index: Index) -> None:
    index.save(tmp_path / "index.json")
    for content in ("questions: []\n", "nonsense", "questions:\n- id: x\n"):
        (tmp_path / "guard.yaml").write_text(content, encoding="utf-8")

        assert (
            main(
                [
                    "guard",
                    str(tmp_path / "guard.yaml"),
                    "--index",
                    str(tmp_path / "index.json"),
                    "--recordings",
                    str(tmp_path / "m.json"),
                ]
            )
            == 2
        )
