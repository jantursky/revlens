"""Writes the corpus: PDFs, questions with ground truth, time intervals, change pairs and a guard file."""

import json
import random
from collections.abc import Sequence
from datetime import date
from pathlib import Path

import yaml

from revlens_bench.catalog import MACHINES, PARAMETERS, UNDOCUMENTED, Machine, documents
from revlens_bench.hard import hard_documents
from revlens_bench.render import render
from revlens_bench.spec import Document
from revlens_bench.truth import Truth, resolve_truth

SEED = 7
QUESTIONS_PER_PARAMETER = 6
TRAP_PARAMETERS = ("filter_interval", "seal_interval")
"""Every case is asked, so conflicts and undetermined answers are numerous enough to measure."""
QUESTION_DATES = tuple(date(*d) for d in ((2024, 3, 1), (2024, 12, 1), (2025, 6, 1), (2026, 3, 1)))
SAVED_ITEM_DATE = date(2026, 3, 1)
GUARD_PARAMETERS = ("head_bolt_torque", "operating_pressure", "oil_interval", "filter_interval")

Entry = dict[str, object]


def expected(truth: Truth) -> Entry:
    quantity = truth.quantity
    return {
        "status": truth.status.value,
        "value": quantity.value if quantity else None,
        "unit": quantity.unit if quantity else None,
        "documents": list(truth.documents),
    }


def build_questions(docs: Sequence[Document]) -> list[Entry]:
    chooser = random.Random(SEED)  # noqa: S311 - reproducible sampling, not security
    questions: list[Entry] = []
    for machine in MACHINES:
        for parameter in (*PARAMETERS.values(), UNDOCUMENTED):
            cases = [(s, d) for s in machine.serials for d in QUESTION_DATES]
            count = len(cases) if parameter.key in TRAP_PARAMETERS else QUESTIONS_PER_PARAMETER
            for serial, day in sorted(chooser.sample(cases, count)):
                truth = resolve_truth(docs, machine.model, serial, day, parameter.key)
                questions.append(
                    {
                        "id": f"{machine.code}-{parameter.key}-{serial}-{day.isoformat()}",
                        "split": machine.split,
                        "model": machine.model,
                        "serial": serial,
                        "date": day.isoformat(),
                        "parameter": parameter.key,
                        "text": question_text(machine, parameter.key),
                        "expected": expected(truth),
                    }
                )
    return questions


def intervals(docs: Sequence[Document], model: str, serial: int, parameter: str) -> list[Entry]:
    """Periods with a constant answer, each naming the documents whose start caused it."""
    own = [d for d in docs if d.model == model]
    days = sorted({day for d in own for day in (d.issued, d.effective) if day})
    result: list[Entry] = []
    previous: Truth | None = None
    for day in days:
        truth = resolve_truth(docs, model, serial, day, parameter)
        if previous and (truth.status, truth.quantity) == (previous.status, previous.quantity):
            continue
        if previous or truth.documents:
            causes = sorted(
                d.id
                for d in own
                if day in (d.effective, d.issued)
                and d.covers_serial(serial)
                and any(r.parameter == parameter for r in d.rules)
            )
            result.append({"from": day.isoformat(), "expected": expected(truth), "caused_by": causes})
            previous = truth
    return result


def question_text(machine: Machine, parameter: str) -> str:
    label = {**PARAMETERS, UNDOCUMENTED.key: UNDOCUMENTED}[parameter].label
    return f"What is the {label} on the {machine.name}?"


def _saved_items(machine: Machine) -> list[tuple[int, str]]:
    return [(serial, parameter) for serial in machine.serials for parameter in PARAMETERS]


def change_pairs(docs: Sequence[Document]) -> list[Entry]:
    """For each document: which saved answers differ once it is added to the rest."""
    pairs: list[Entry] = []
    for machine in MACHINES:
        for added in (d for d in docs if d.model == machine.model):
            without = [d for d in docs if d.id != added.id]
            invalidated = []
            for serial, parameter in _saved_items(machine):
                before, after = (
                    resolve_truth(corpus, machine.model, serial, SAVED_ITEM_DATE, parameter)
                    for corpus in (without, docs)
                )
                if (before.status, before.quantity) != (after.status, after.quantity):
                    invalidated.append(
                        {
                            "serial": serial,
                            "parameter": parameter,
                            "before": expected(before),
                            "after": expected(after),
                        }
                    )
            pairs.append(
                {
                    "added": added.id,
                    "model": machine.model,
                    "date": SAVED_ITEM_DATE.isoformat(),
                    "invalidated": invalidated,
                    "unchanged_count": len(_saved_items(machine)) - len(invalidated),
                }
            )
    return pairs


def guard_entries(docs: Sequence[Document]) -> list[Entry]:
    entries: list[Entry] = []
    for machine in MACHINES:
        for serial, parameter in zip(machine.serials * 2, GUARD_PARAMETERS, strict=False):
            truth = resolve_truth(docs, machine.model, serial, SAVED_ITEM_DATE, parameter)
            entries.append(
                {
                    "id": f"{machine.code}-{parameter}-{serial}",
                    "question": question_text(machine, parameter),
                    "model": machine.model,
                    "serial": serial,
                    "date": SAVED_ITEM_DATE,
                    "parameter": parameter,
                    "expect": expected(truth),
                }
            )
    return entries


def generate(target: Path, docs: Sequence[Document] | None = None) -> None:
    docs = documents() if docs is None else docs
    for document in docs:
        sibling = document.model.endswith("X")
        code = next(m.code for m in MACHINES if m.model == document.model.removesuffix("X"))
        code += "X" if sibling else ""
        render(document, target / "pdf" / f"{document.id}.pdf", manual_id=f"MM-{code}")
    _write_json(target / "questions.json", build_questions(docs))
    _write_json(
        target / "timeline.json",
        [
            {
                "model": m.model,
                "serial": serial,
                "parameter": parameter,
                "intervals": intervals(docs, m.model, serial, parameter),
            }
            for m in MACHINES
            for serial, parameter in _saved_items(m)
        ],
    )
    _write_json(target / "changes.json", change_pairs(docs))
    (target / "guard.yaml").write_text(
        yaml.safe_dump({"questions": guard_entries(docs)}, sort_keys=False, allow_unicode=True),
        encoding="utf-8",
    )


def _write_json(path: Path, content: object) -> None:
    path.write_text(json.dumps(content, indent=1, ensure_ascii=False) + "\n", encoding="utf-8")


if __name__ == "__main__":
    corpus = Path(__file__).parents[3] / "corpus"
    generate(corpus / "easy")
    generate(corpus / "hard", hard_documents())
