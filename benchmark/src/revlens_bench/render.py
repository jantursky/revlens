"""Renders a specified document to PDF, with a header block, clauses and a torque table."""

from datetime import date
from pathlib import Path

from reportlab.lib import colors
from reportlab.lib.pagesizes import A4
from reportlab.lib.styles import getSampleStyleSheet
from reportlab.platypus import Flowable, Paragraph, SimpleDocTemplate, Spacer, Table, TableStyle

from revlens_bench.catalog import MACHINES, PARAMETERS
from revlens_bench.spec import Document, Rule

PHRASES = (
    "The {label} is {value}.",
    "Set the {label} to {value}.",
    "For the {label}, the required figure is {value}.",
)
SUPERSESSION = (
    "This value supersedes clause {clause} of {manual}, all revisions.",
    "This value replaces clause {clause} of {manual} in every revision.",
)
LATE_SUPERSESSION = "This figure takes precedence over clause {clause} of {manual}, whatever its revision."
"""Used only for the held-out machine in the harder suite."""
STYLES = getSampleStyleSheet()


def render(document: Document, path: Path, *, manual_id: str) -> None:
    """`manual_id` names the manual a bulletin refers to in its supersession sentence."""
    story: list[Flowable] = [
        Paragraph(document.title, STYLES["Title"]),
        *(Paragraph(line, STYLES["Normal"]) for line in _header(document)),
        Spacer(1, 12),
    ]
    before = [n for n in document.notes if n[0] < "5"]
    for heading, paragraphs in before:
        story += _section(heading, paragraphs)
    tabled = [r for r in document.rules if r.parameter in PARAMETERS and PARAMETERS[r.parameter].in_table]
    if tabled:
        story += _table(tabled)
    for index, rule in enumerate(r for r in document.rules if r not in tabled):
        story += _clause(document, rule, PHRASES[(index + len(document.id)) % len(PHRASES)])
    for heading, paragraphs in (n for n in document.notes if n not in before):
        story += _section(heading, paragraphs)
    for rule in document.rules:
        if rule.replaces_manual:
            sentence = _supersession(document, rule).format(clause=rule.clause, manual=manual_id)
            story.append(Paragraph(sentence, STYLES["Normal"]))
    path.parent.mkdir(parents=True, exist_ok=True)
    SimpleDocTemplate(str(path), pagesize=A4, invariant=1, title=document.id).build(story)


def _section(heading: str, paragraphs: tuple[str, ...]) -> list[Flowable]:
    return [
        Paragraph(heading, STYLES["Heading2"]),
        *(Paragraph(text, STYLES["Normal"]) for text in paragraphs),
    ]


def _supersession(document: Document, rule: Rule) -> str:
    if not rule.wording:
        return SUPERSESSION[0]
    held_out = any(document.model == m.model and m.split == "held_out" for m in MACHINES)
    return LATE_SUPERSESSION if held_out else SUPERSESSION[1]


def _label(rule: Rule) -> str:
    return rule.wording or PARAMETERS[rule.parameter].label


def _header(document: Document) -> list[str]:
    def day(value: date | None) -> str:
        return value.isoformat() if value else "not stated"

    lines = [
        f"Document {document.id}, revision {document.revision}",
        f"Issued {day(document.issued)}. Effective from: {day(document.effective)}",
        f"Applies to model {document.model}, {_serials(document)}",
    ]
    if document.supersedes_documents:
        lines.append(f"Supersedes: {', '.join(document.supersedes_documents)}")
    return lines


def _serials(document: Document) -> str:
    if document.serial_note:
        return document.serial_note
    match document.serial_from, document.serial_to:
        case None, None:
            return "all serial numbers"
        case start, None:
            return f"serial numbers {start} and higher"
        case None, end:
            return f"serial numbers up to and including {end}"
        case start, end:
            return f"serial numbers {start} to {end}"


def _table(rules: list[Rule]) -> list[Flowable]:
    rows = [["Item", "Torque"]] + [
        [
            _label(r).removeprefix("tightening torque of the "),
            f"{r.quantity.value:g} {r.quantity.unit}",
        ]
        for r in rules
    ]
    table = Table(rows, hAlign="LEFT")
    table.setStyle(TableStyle([("GRID", (0, 0), (-1, -1), 0.5, colors.grey)]))
    return [Paragraph(f"{rules[0].clause} Tightening torques", STYLES["Heading2"]), table, Spacer(1, 12)]


def _clause(document: Document, rule: Rule, phrase: str) -> list[Flowable]:
    label = _label(rule)
    value = f"{rule.quantity.value:g} {rule.quantity.unit}"
    number = rule.clause if document.is_manual else "1"
    return [
        Paragraph(f"{number} {label.capitalize()}", STYLES["Heading2"]),
        Paragraph(phrase.format(label=label, value=value), STYLES["Normal"]),
    ]
