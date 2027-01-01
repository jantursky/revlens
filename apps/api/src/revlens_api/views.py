"""The JSON shapes the web app reads."""

from collections.abc import Callable
from dataclasses import asdict
from typing import Any

from revlens.features import Change, Check, Period
from revlens.model import Statement
from revlens.review import Finding, Row
from revlens.units import Quantity
from revlens.validity import Exclusion

PageSize = Callable[[str, int], tuple[float, float]]


def quantity(value: Quantity | None) -> dict[str, Any] | None:
    return asdict(value) if value else None


def statement(value: Statement, page_size: PageSize) -> dict[str, Any]:
    return {
        "document": value.document,
        "clause": value.clause,
        "quantity": quantity(value.quantity),
        "page": value.page,
        "page_size": page_size(value.document, value.page),
        "box": value.box,
        "quote": value.quote,
    }


def exclusion(value: Exclusion, page_size: PageSize) -> dict[str, Any]:
    return {**statement(value.statement, page_size), "reason": value.reason, "outdated": value.outdated}


def period(value: Period, page_size: PageSize) -> dict[str, Any]:
    return {
        "start": value.start,
        "status": value.answer.status,
        "quantity": quantity(value.answer.quantity),
        "caused_by": value.caused_by,
        "sources": [statement(s, page_size) for s in value.answer.sources],
    }


def finding(value: Finding, page_size: PageSize) -> dict[str, Any]:
    return {
        "id": value.id,
        "kind": value.kind,
        "model": value.model,
        "item": value.item,
        "serials": value.serials,
        "current": quantity(value.current),
        "statements": [statement(s, page_size) for s in value.statements],
    }


def row(value: Row, page_size: PageSize) -> dict[str, Any]:
    return {
        "item": value.item,
        "changed": value.changed,
        "old": statement(value.old, page_size) if value.old else None,
        "new": statement(value.new, page_size) if value.new else None,
    }


def check(value: Check) -> dict[str, Any]:
    return {
        "id": value.id,
        "kind": value.kind,
        "question": value.question,
        "model": value.machine.model,
        "serial": value.machine.serial,
        "date": value.on,
    }


def change(value: Change, page_size: PageSize) -> dict[str, Any]:
    return {
        "check": check(value.check),
        "before": {"status": value.before.status, "quantity": quantity(value.before.quantity)},
        "after": {"status": value.after.status, "quantity": quantity(value.after.quantity)},
        "evidence": [statement(s, page_size) for s in value.evidence],
    }
