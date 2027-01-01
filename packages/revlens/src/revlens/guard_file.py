"""Reads the YAML file of critical questions. The file is outside input and is validated fully."""

import re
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
        # BaseLoader keeps every value as written: YAML would read 01000 as the octal number 512.
        entries = yaml.load(path.read_text(encoding="utf-8"), Loader=yaml.BaseLoader)["questions"]  # noqa: S506 - text only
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
    serial = str(entry["serial"])
    if not re.fullmatch(r"[1-9]\d*", serial):
        raise ValueError(f"serial {serial!r} is not a plain number")
    return Check(
        id=str(entry.get("id", number)),
        kind=str(entry.get("kind", "test")),
        question=str(entry["question"]),
        machine=Machine(str(entry["model"]), int(serial)),
        on=date.fromisoformat(str(entry["date"])),
        status=status,
        quantity=quantity,
    )
