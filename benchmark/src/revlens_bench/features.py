"""Scores time travel, change impact and the answer guard against the generated ground truth."""

import json
from datetime import date
from pathlib import Path
from typing import Any

from revlens.features import Check, impact, run_checks, timeline
from revlens.guard_file import load_checks
from revlens.index import Answer, Index
from revlens.matching import ItemFinder
from revlens.model import Machine
from revlens.status import Status
from revlens.units import Quantity, same_quantity
from revlens_bench.catalog import MACHINES
from revlens_bench.generate import question_text

Expected = dict[str, Any]


def _matches(answer: Answer, expected: Expected) -> bool:
    if answer.status != expected["status"]:
        return False
    if answer.quantity is None:
        return expected["value"] is None
    return same_quantity(Quantity(expected["value"], expected["unit"]), answer.quantity)


def _machine(model: str) -> Any:
    return next(m for m in MACHINES if m.model == model)


def score_timeline(index: Index, corpus: Path, finder: ItemFinder) -> dict[str, int]:
    entries = json.loads((corpus / "timeline.json").read_text(encoding="utf-8"))
    correct = causes = 0
    for entry in entries:
        model = entry["model"]
        question = question_text(_machine(model), entry["parameter"])
        periods = timeline(index, question, Machine(model, entry["serial"]), finder)
        truth = entry["intervals"]
        same = len(periods) == len(truth) and all(
            p.start.isoformat() == t["from"] and _matches(p.answer, t["expected"])
            for p, t in zip(periods, truth, strict=True)
        )
        correct += same
        causes += same and all(
            list(p.caused_by) == t["caused_by"] for p, t in zip(periods, truth, strict=True)
        )
    return {"timelines": len(entries), "correct": correct, "correct_with_causing_documents": causes}


def score_impact(index: Index, corpus: Path, finder: ItemFinder) -> dict[str, float]:
    found = expected = hit = 0
    for pair in json.loads((corpus / "changes.json").read_text(encoding="utf-8")):
        machine = _machine(pair["model"])
        day = date.fromisoformat(pair["date"])
        checks = [
            Check(
                f"{serial}:{parameter}",
                "answer",
                question_text(machine, parameter),
                Machine(machine.model, serial),
                day,
                Status.NOT_FOUND,
            )
            for serial in machine.serials
            for parameter in _parameters(corpus, machine.model)
        ]
        old = index.without(pair["added"])
        reported = {c.check.id for c in impact(old, index, checks, finder)}
        wanted = {f"{i['serial']}:{i['parameter']}" for i in pair["invalidated"]}
        found, expected, hit = found + len(reported), expected + len(wanted), hit + len(reported & wanted)
    return {
        "expected": expected,
        "reported": found,
        "precision": round(hit / found, 3) if found else 0.0,
        "recall": round(hit / expected, 3) if expected else 0.0,
    }


def _parameters(corpus: Path, model: str) -> list[str]:
    entries = json.loads((corpus / "timeline.json").read_text(encoding="utf-8"))
    return list(dict.fromkeys(e["parameter"] for e in entries if e["model"] == model))


def score_guard(index: Index, corpus: Path, finder: ItemFinder) -> dict[str, int]:
    """A planted change removes one document. The guard must fail on exactly the affected entries."""
    checks = load_checks(corpus / "guard.yaml")
    ids = {c.id for c in checks}
    planted = caught = 0
    for pair in json.loads((corpus / "changes.json").read_text(encoding="utf-8")):
        code = _machine(pair["model"]).code
        wanted = {f"{code}-{i['parameter']}-{i['serial']}" for i in pair["invalidated"]} & ids
        if not wanted:
            continue
        failed = {f.check.id for f in run_checks(index.without(pair["added"]), checks, finder)}
        planted += 1
        caught += failed == wanted
    return {
        "checks": len(checks),
        "failed_on_unchanged": len(run_checks(index, checks, finder)),
        "planted_changes": planted,
        "planted_caught": caught,
    }
