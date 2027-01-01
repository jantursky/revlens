"""Reads a PDF into its applicability header and the values it states, with their positions.

The header wording it understands is listed in the patterns below. Other wording is not guessed.
"""

import re
from collections.abc import Sequence
from dataclasses import dataclass, replace
from datetime import date
from pathlib import Path
from typing import Any

import pdfplumber

from revlens.model import Box, DocumentInfo, Statement
from revlens.units import Quantity

MAX_PAGES = 200
HEADING_MIN_SIZE = 12.0
_UNIT = r"(?:lbf·ft|lbf\.ft|ft·lbf|Nm|N·m|MPa|kPa|bar|psi|operating hours|hours|h)"
_QUANTITY = re.compile(rf"(?<![\w.-])(\d+(?:\.\d+)?)\s*({_UNIT})(?![\w·])")
_CLAUSE = re.compile(r"^(\d+(?:\.\d+)?)\s+(.+)$")
_SENTENCE_END = re.compile(r"(?<=\.)\s+(?=[A-Z])")
_REPLACES = re.compile(r"(?:supersedes|replaces) clause (\d+(?:\.\d+)?) of \S+")
_REFERS = re.compile(r"\b(?:clause|section|paragraph) (\d+(?:\.\d+)?)\b", re.IGNORECASE)
_DOCUMENT = re.compile(r"^Document (\S+), revision (\S+)$", re.MULTILINE)
_DATES = re.compile(r"^Issued (\S+)\. Effective from: (\d{4}-\d{2}-\d{2}|not stated)$", re.MULTILINE)
_APPLIES = re.compile(r"^Applies to model (\S+), (.+)$", re.MULTILINE)
_SUPERSEDES = re.compile(r"^Supersedes: (.+)$", re.MULTILINE)
_SERIALS = (
    (re.compile(r"all serial numbers"), (False, False)),
    (re.compile(r"serial numbers (\d+) and higher"), (True, False)),
    (re.compile(r"serial numbers up to and including (\d+)"), (False, True)),
    (re.compile(r"serial numbers (\d+) to (\d+)"), (True, True)),
)


@dataclass(frozen=True)
class Document:
    info: DocumentInfo
    statements: tuple[Statement, ...]


@dataclass(frozen=True)
class _Line:
    text: str
    page: int
    box: Box
    heading: bool


@dataclass(frozen=True)
class _Row:
    label: str
    value: str
    page: int
    box: Box


@dataclass
class _Section:
    clause: str
    title: str
    lines: list[_Line]
    rows: list[_Row]


def find_quantities(text: str) -> list[tuple[Quantity, tuple[int, int]]]:
    return [
        (Quantity(float(m[1]) if "." in m[1] else int(m[1]), m[2]), m.span())
        for m in _QUANTITY.finditer(text)
    ]


def extract_document(path: Path) -> Document:
    header, sections = _read(path)
    info = _info(path, header)
    body = " ".join(line.text for section in sections for line in section.lines)
    replaces, unread = _relation(info, body)
    statements = [
        replace(statement, replaces_clause=replaces, unread_clause=unread)
        for section in sections
        for statement in _statements(info.id, section)
    ]
    return Document(info, tuple(statements))


def _relation(info: DocumentInfo, body: str) -> tuple[str, str]:
    """The clause a bulletin supersedes, or else the clause it mentions without saying how."""
    if info.is_manual:
        return "", ""
    if replaced := _REPLACES.search(body):
        return replaced[1], ""
    referred = _REFERS.search(body)
    return "", referred[1] if referred else ""


def _read(path: Path) -> tuple[str, list[_Section]]:
    header: list[str] = []
    sections: list[_Section] = []
    with pdfplumber.open(path) as pdf:
        if len(pdf.pages) > MAX_PAGES:
            raise ValueError(f"{path.name}: more than {MAX_PAGES} pages")
        for number, page in enumerate(pdf.pages, start=1):
            for item in _page_items(page, number):
                if isinstance(item, _Line) and item.heading and (match := _CLAUSE.match(item.text)):
                    sections.append(_Section(match[1], match[2], [], []))
                elif not sections:
                    if isinstance(item, _Line):
                        header.append(item.text)
                elif isinstance(item, _Row):
                    sections[-1].rows.append(item)
                else:
                    sections[-1].lines.append(item)
    return "\n".join(header), sections


def _page_items(page: Any, number: int) -> list[_Line | _Row]:
    """Text lines and table rows of a page, in reading order."""
    tables = page.find_tables()
    items: list[_Line | _Row] = []
    for table in tables:
        # Header rows state no quantity. A table continued on the next page has none at all.
        for row, cells in zip(table.rows, table.extract(), strict=True):
            items.append(_Row(cells[0] or "", cells[1] or "", number, tuple(row.bbox)))
    for line in page.extract_text_lines():
        box = (line["x0"], line["top"], line["x1"], line["bottom"])
        if not any(t.bbox[1] <= line["top"] < t.bbox[3] for t in tables):
            heading = line["chars"][0]["size"] >= HEADING_MIN_SIZE
            items.append(_Line(line["text"], number, box, heading))
    return sorted(items, key=lambda i: i.box[1])


def _info(path: Path, header: str) -> DocumentInfo:
    document, dates, applies = (p.search(header) for p in (_DOCUMENT, _DATES, _APPLIES))
    if not (document and dates and applies):
        raise ValueError(f"{path.name}: no readable header (document, dates and applicability)")
    serial_from, serial_to, note = _serials(applies[2].strip())
    supersedes = _SUPERSEDES.search(header)
    return DocumentInfo(
        id=document[1],
        revision=document[2],
        model=applies[1],
        issued=date.fromisoformat(dates[1]),
        effective=None if dates[2] == "not stated" else date.fromisoformat(dates[2]),
        serial_from=serial_from,
        serial_to=serial_to,
        serial_note=note,
        supersedes=tuple(s.strip() for s in supersedes[1].split(",")) if supersedes else (),
        is_manual="manual" in header.split("Document ", maxsplit=1)[0].lower(),
    )


def _serials(wording: str) -> tuple[int | None, int | None, str]:
    for pattern, (has_from, has_to) in _SERIALS:
        if match := pattern.fullmatch(wording):
            numbers = [int(n) for n in match.groups()]
            return (numbers[0] if has_from else None, numbers[-1] if has_to else None, "")
    return None, None, wording


def _statements(document: str, section: _Section) -> list[Statement]:
    found: list[Statement] = []
    for row in section.rows:
        for quantity, _ in find_quantities(row.value):
            subject = f"{section.title} {row.label}"
            quote = f"{row.label} {row.value}"
            found.append(Statement(document, section.clause, subject, quantity, row.page, row.box, quote))
    sentences = [(s, lines, find_quantities(s)) for s, lines in _sentences(section.lines)]
    valued = [(s, lines, q) for s, lines, q in sentences if q]
    for sentence, lines, quantities in valued:
        for quantity, (start, end) in quantities:
            # A clause with a single value is best named by its heading.
            alone = len(valued) == 1 and len(quantities) == 1 and not section.rows
            subject = section.title if alone else _without(sentence, start, end)
            found.append(
                Statement(
                    document,
                    section.clause,
                    subject,
                    quantity,
                    lines[0].page,
                    _union(lines),
                    sentence,
                )
            )
    return found


def _without(sentence: str, start: int, end: int) -> str:
    return " ".join(f"{sentence[:start]} {sentence[end:]}".split()).rstrip(" .")


def _sentences(lines: Sequence[_Line]) -> list[tuple[str, list[_Line]]]:
    text = ""
    spans: list[tuple[int, int, _Line]] = []
    for line in lines:
        start = len(text) + 1 if text else 0
        text = f"{text} {line.text}" if text else line.text
        spans.append((start, len(text), line))
    result = []
    position = 0
    for sentence in _SENTENCE_END.split(text):
        start = text.index(sentence, position)
        position = start + len(sentence)
        covering = [line for s, e, line in spans if s < position and e > start]
        if covering:
            result.append((sentence, covering))
    return result


def _union(lines: Sequence[_Line]) -> Box:
    same_page = [line.box for line in lines if line.page == lines[0].page]
    x0, top, x1, bottom = zip(*same_page, strict=True)
    return (min(x0), min(top), max(x1), max(bottom))
