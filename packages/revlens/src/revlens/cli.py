"""Command line: build an index, ask, show a timeline, list change impact, run the answer guard.

Exit codes: 0 fine, 1 a check failed, 2 the command could not run.
"""

import argparse
import sys
from collections.abc import Sequence
from datetime import date
from pathlib import Path

from revlens.features import impact, run_checks, timeline
from revlens.guard_file import load_checks
from revlens.index import Answer, Index, build_index
from revlens.llm import RecordingMissing
from revlens.matching import ItemFinder, RecordedMatcher
from revlens.model import Machine

FAILED, UNUSABLE = 1, 2


def main(argv: Sequence[str] | None = None) -> int:
    arguments = _parser().parse_args(argv)
    try:
        return int(arguments.run(arguments))
    except (OSError, ValueError, RecordingMissing, ImportError) as error:
        print(f"revlens: {error}", file=sys.stderr)
        return UNUSABLE


def _finder(arguments: argparse.Namespace) -> ItemFinder:
    live = None
    if arguments.record or not arguments.recordings:
        from revlens.local import local_matcher  # noqa: PLC0415 - optional extra

        live = local_matcher()
    return RecordedMatcher(arguments.recordings, live) if arguments.recordings else live  # type: ignore[return-value]


def _describe(answer: Answer) -> str:
    value = f" {answer.quantity.value:g} {answer.quantity.unit}" if answer.quantity else ""
    lines = [f"{answer.status}{value}"]
    lines += [f"  item: {answer.item}"] if answer.item else []
    lines += [f'  source {s.document} page {s.page}: "{s.quote}"' for s in answer.sources]
    lines += [f"  not used {e.statement.document}: {e.reason}" for e in answer.excluded]
    return "\n".join(lines)


def _index(arguments: argparse.Namespace) -> int:
    from revlens.local import FastEmbedder  # noqa: PLC0415 - optional extra

    build_index(arguments.folder, FastEmbedder()).save(arguments.output)
    return 0


def _ask(arguments: argparse.Namespace) -> int:
    machine = Machine(arguments.model, arguments.serial)
    index = Index.load(arguments.index)
    answer = index.ask(arguments.question, machine, arguments.date, _finder(arguments))
    if arguments.pdfs:
        from revlens.verify import verify  # noqa: PLC0415 - reads PDFs

        answer = verify(answer, arguments.pdfs)
    print(_describe(answer))
    return 0


def _timeline(arguments: argparse.Namespace) -> int:
    machine = Machine(arguments.model, arguments.serial)
    index = Index.load(arguments.index)
    for period in timeline(index, arguments.question, machine, _finder(arguments)):
        print(f"from {period.start} ({', '.join(period.caused_by)}): {_describe(period.answer)}")
    return 0


def _impact(arguments: argparse.Namespace) -> int:
    old, new = Index.load(arguments.old), Index.load(arguments.new)
    for change in impact(old, new, load_checks(arguments.checks), _finder(arguments)):
        print(f"{change.check.kind} {change.check.id}: {change.check.question}")
        print(f"before {_describe(change.before)}\nafter  {_describe(change.after)}")
    return 0


def _guard(arguments: argparse.Namespace) -> int:
    checks = load_checks(arguments.checks)
    failures = run_checks(Index.load(arguments.index), checks, _finder(arguments))
    for failure in failures:
        expected = failure.check.quantity
        wanted = f" {expected.value:g} {expected.unit}" if expected else ""
        print(f"FAIL {failure.check.id}: {failure.check.question}")
        print(f"expected {failure.check.status}{wanted}\ngot {_describe(failure.answer)}")
    print(f"{len(checks) - len(failures)} of {len(checks)} checks passed")
    return FAILED if failures else 0


def _parser() -> argparse.ArgumentParser:
    parser = argparse.ArgumentParser(prog="revlens", description=__doc__)
    commands = parser.add_subparsers(required=True)
    index = commands.add_parser("index", help="read a folder of PDFs")
    index.add_argument("folder", type=Path)
    index.add_argument("-o", "--output", type=Path, required=True)
    index.set_defaults(run=_index)

    shared = argparse.ArgumentParser(add_help=False)
    shared.add_argument("--recordings", type=Path, help="replay matches from this file")
    shared.add_argument("--record", action="store_true", help="add missing matches to the recordings")
    for name, run in (("ask", _ask), ("timeline", _timeline)):
        command = commands.add_parser(name, parents=[shared])
        command.add_argument("question")
        command.add_argument("--index", type=Path, required=True)
        command.add_argument("--model", required=True)
        command.add_argument("--serial", type=int, required=True)
        if name == "ask":
            command.add_argument("--date", type=date.fromisoformat, default=date.today())
            command.add_argument("--pdfs", type=Path, help="look up every citation in this folder")
        command.set_defaults(run=run)

    change = commands.add_parser("impact", parents=[shared], help="what a new set of documents changes")
    change.add_argument("checks", type=Path)
    change.add_argument("--old", type=Path, required=True)
    change.add_argument("--new", type=Path, required=True)
    change.set_defaults(run=_impact)

    guard = commands.add_parser("guard", parents=[shared], help="fail when an answer changed")
    guard.add_argument("checks", type=Path)
    guard.add_argument("--index", type=Path, required=True)
    guard.set_defaults(run=_guard)
    return parser
