"""Reads the YAML file of critical questions. The file is outside input and is validated fully."""

from datetime import date
from pathlib import Path
from typing import Any

import yaml

from revlens.features import Check
from revlens.model import Machine
from revlens.status import Status
from revlens.units import Quantity


def load_checks(path: Path) -> list[Check]:
    try:
        entries = yaml.safe_load(path.read_text(encoding="utf-8"))["questions"]
        checks = [_check(entry, number) for number, entry in enumerate(entries, start=1)]
    except (yaml.YAMLError, KeyError, TypeError, ValueError) as error:
        raise ValueError(f"{path}: not a valid guard file ({error!r})") from error
    if not checks:
        raise ValueError(f"{path}: no questions, so nothing would be checked")
    return checks


def _check(entry: dict[str, Any], number: int) -> Check:
    expect = entry["expect"]
    status = Status(expect["status"])
    quantity = None
    if status is Status.ANSWERED:
        quantity = Quantity(float(expect["value"]), str(expect["unit"]))
    day = entry["date"]
    return Check(
        id=str(entry.get("id", number)),
        kind=str(entry.get("kind", "test")),
        question=str(entry["question"]),
        machine=Machine(str(entry["model"]), int(entry["serial"])),
        on=day if isinstance(day, date) else date.fromisoformat(str(day)),
        status=status,
        quantity=quantity,
    )
