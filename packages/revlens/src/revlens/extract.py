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
_NUMBER = r"(?:\d{1,3}(?:,\d{3})+|\d+)(?:\.\d+)?"
_QUANTITY = re.compile(rf"(?<![\w.,/±-])({_NUMBER})\s*({_UNIT})(?![\w·])")
_ANY_NUMBER_WITH_UNIT = re.compile(rf"\d\s*(?:{_UNIT})(?![\w·])")
# Text before a number that makes it the tail of a range, tolerance, fraction or spaced number.
_NUMBER_GOES_ON = re.compile(r"\d\s*(?:to|±|\+/-|[-\u2013\u2014/,])?\s*$")
_CLAUSE = re.compile(r"^(\d+(?:\.\d+)*)\s+(.+)$")
_SENTENCE_END = re.compile(r"(?<=\.)\s+(?=[A-Z])")
_REPLACES = re.compile(
    r"\b(?:supersedes|replaces) clause (\d+(?:\.\d+)*) of ([\w-]+(?:\.[\w-]+)*)"
    r"(,? all revisions| in every revision)?",
    re.IGNORECASE,
)
_REFERS = re.compile(
    r"\b(?:clauses?|sections?|paragraphs?) (\d+(?:\.\d+)*(?:(?:\s*,|\s+and|\s+or)\s*\d+(?:\.\d+)*)*)",
    re.IGNORECASE,
)
_NEGATION = re.compile(r"\b(?:not|nothing|never|neither|no)\b", re.IGNORECASE)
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
    values: tuple[str, ...]
    page: int
    box: Box


@dataclass
class _Section:
    clause: str
    title: str
    lines: list[_Line]
    rows: list[_Row]


def find_quantities(text: str) -> list[tuple[Quantity, tuple[int, int]]]:
    """Plain numbers with a known unit. A part of a longer numeric expression is not one."""
    found = []
    for match in _QUANTITY.finditer(text):
        if _NUMBER_GOES_ON.search(text[: match.start()]):
            continue
        number = match[1].replace(",", "")
        value = float(number) if "." in number else int(number)
        found.append((Quantity(value, match[2]), match.span()))
    return found


def _has_unread_number(text: str) -> bool:
    ends = {end for _, (_, end) in find_quantities(text)}
    return any(m.end() not in ends for m in _ANY_NUMBER_WITH_UNIT.finditer(text))


def extract_document(path: Path) -> Document:
    header, sections = _read(path)
    info = _info(path, header)
    if not sections:
        raise ValueError(f"{path.name}: no numbered clause headings")
    whole = _relation(" ".join(line.text for section in sections for line in section.lines))
    statements: list[Statement] = []
    for section in sections:
        found = _statements(info.id, section)
        if not info.is_manual:
            own = _relation(" ".join(line.text for line in section.lines))
            found = _related(info.id, section, found, own if own.refers else whole)
        statements += found
    return Document(info, tuple(statements))


@dataclass(frozen=True)
class _Relation:
    """How a part of a bulletin relates to the manual."""

    clause: str = ""
    document: str = ""
    all_revisions: bool = False
    unread: tuple[str, ...] = ()

    @property
    def refers(self) -> bool:
        return bool(self.clause or self.unread)


def _relation(body: str) -> _Relation:
    """The one clause a text supersedes, or else the clauses it mentions without saying how."""
    mentioned = dict.fromkeys(
        number for match in _REFERS.finditer(body) for number in re.findall(r"\d+(?:\.\d+)*", match[1])
    )
    stated = [
        match
        for sentence in _SENTENCE_END.split(body)
        if not _NEGATION.search(sentence)
        for match in _REPLACES.finditer(sentence)
    ]
    if len(mentioned) == 1 and stated:
        return _Relation(stated[0][1], stated[0][2], bool(stated[0][3]))
    return _Relation(unread=tuple(mentioned))


def _related(
    document: str, section: "_Section", found: list[Statement], relation: _Relation
) -> list[Statement]:
    # A bulletin that names a clause and states no value we can read still says something about it.
    if not found and relation.refers and section.lines:
        text = " ".join(line.text for line in section.lines)
        first = section.lines[0]
        box = _union(section.lines)
        found = [Statement(document, section.clause, section.title, None, first.page, box, text)]
        if relation.clause:
            relation = _Relation(unread=(relation.clause,))
    return [
        replace(
            statement,
            replaces_clause=relation.clause,
            replaces_document=relation.document,
            replaces_all_revisions=relation.all_revisions,
            unread_clauses=relation.unread,
        )
        for statement in found
    ]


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
            values = tuple(cell or "" for cell in cells[1:])
            items.append(_Row(cells[0] or "", values, number, tuple(row.bbox)))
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
    superseded, unknown = _other_lines(header[document.end() :])
    serial_from, serial_to, note = _serials(applies[2].strip())
    if unknown:
        # A line we do not understand may limit where the document applies.
        serial_from, serial_to, note = None, None, " ".join([applies[2], *unknown])
    title = header[: document.start()].lower()
    return DocumentInfo(
        id=document[1],
        revision=document[2],
        model=applies[1],
        issued=date.fromisoformat(dates[1]),
        effective=None if dates[2] == "not stated" else date.fromisoformat(dates[2]),
        serial_from=serial_from,
        serial_to=serial_to,
        serial_note=note,
        supersedes=superseded,
        is_manual="manual" in title and "bulletin" not in title,
    )


def _other_lines(rest: str) -> tuple[tuple[str, ...], list[str]]:
    """The superseded documents, and the header lines that none of the patterns explain."""
    superseded = ""
    unknown: list[str] = []
    for line in filter(None, rest.split("\n")):
        if match := _SUPERSEDES.match(line):
            superseded = match[1]
        elif superseded.endswith(","):
            superseded = f"{superseded} {line}"
        elif not (_DATES.match(line) or _APPLIES.match(line)):
            unknown.append(line)
    return tuple(s.strip() for s in superseded.split(",") if s.strip()), unknown


def _serials(wording: str) -> tuple[int | None, int | None, str]:
    for pattern, (has_from, has_to) in _SERIALS:
        if match := pattern.fullmatch(wording):
            numbers = [int(n) for n in match.groups()]
            return (numbers[0] if has_from else None, numbers[-1] if has_to else None, "")
    return None, None, wording


def _statements(document: str, section: _Section) -> list[Statement]:
    found: list[Statement] = []

    def add(subject: str, quantity: Quantity | None, page: int, box: Box, quote: str) -> None:
        found.append(Statement(document, section.clause, subject, quantity, page, box, quote))

    for row in section.rows:
        subject = f"{section.title} {row.label}"
        quote = " ".join(filter(None, (row.label, *row.values)))
        stated = [q for value in row.values for q, _ in find_quantities(value)]
        unread = any(_has_unread_number(value) for value in row.values)
        # With several value columns, which one applies depends on headers that are not read.
        if unread or (len(row.values) > 1 and len(stated) > 1):
            add(subject, None, row.page, row.box, quote)
        else:
            for quantity in stated:
                add(subject, quantity, row.page, row.box, quote)
    sentences = [
        (s, lines, find_quantities(s), _has_unread_number(s)) for s, lines in _sentences(section.lines)
    ]
    valued = [entry for entry in sentences if entry[2] or entry[3]]
    for sentence, lines, quantities, unread in valued:
        alone = len(valued) == 1 and len(quantities) <= 1 and not section.rows
        if unread:
            subject = section.title if alone else sentence.rstrip(" .")
            add(subject, None, lines[0].page, _union(lines), sentence)
            continue
        for quantity, (start, end) in quantities:
            # A clause with a single value is best named by its heading.
            subject = section.title if alone else _without(sentence, start, end)
            add(subject, quantity, lines[0].page, _union(lines), sentence)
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
