"""Checks every citation of an answer against the page it points at."""

from dataclasses import replace
from pathlib import Path

import pdfplumber

from revlens.extract import find_quantities
from revlens.index import Answer
from revlens.model import Statement
from revlens.status import Status

BOX_MARGIN = 1.0


def is_on_page(statement: Statement, folder: Path) -> bool:
    named = (p for p in folder.iterdir() if p.stem == statement.document and p.suffix.lower() == ".pdf")
    path = next(named, None)
    if path is None:
        return False
    with pdfplumber.open(path) as pdf:
        if not 0 < statement.page <= len(pdf.pages):
            return False
        x0, top, x1, bottom = statement.box
        page = pdf.pages[statement.page - 1]
        box = (x0 - BOX_MARGIN, top - BOX_MARGIN, x1 + BOX_MARGIN, bottom + BOX_MARGIN)
        text = " ".join(page.crop(box, strict=False).extract_text().split())
    if statement.quantity is None:
        return statement.quote.split()[0] in text.split()
    return statement.quantity in [q for q, _ in find_quantities(text)]


def verify(answer: Answer, folder: Path) -> Answer:
    """An answer with a citation that cannot be found on its page is not given."""
    if all(is_on_page(s, folder) for s in answer.sources):
        return answer
    return replace(answer, status=Status.UNDETERMINED, quantity=None)
