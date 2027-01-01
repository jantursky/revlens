"""The harder suite: the easy documents with long manuals, sibling models, bulletin chains, bulletins
about similar parts and items worded differently. It was fixed before any Revlens retrieval code."""

from dataclasses import replace
from datetime import date

from revlens.units import Quantity
from revlens_bench.catalog import MACHINES, Machine, documents
from revlens_bench.spec import Document, Rule

FILLER = (
    (
        "1 Safety",
        (
            "Isolate the machine from the mains and release stored energy before any work.",
            "Allow the oil to cool below 40 degrees before opening a drain or a filler cap.",
            "Guards must be refitted and checked before the machine is started again.",
        ),
    ),
    (
        "2 Lifting and transport",
        (
            "Lift only at the marked points. Check slings for damage before every lift.",
            "Tighten the transport bracket screws to {a} Nm and remove the bracket before commissioning.",
            "Store the machine in a dry place and cover all open ports.",
        ),
    ),
    (
        "3 Guards and covers",
        (
            "Tighten the guard cover screws to {b} Nm in a diagonal sequence.",
            "Tighten the access panel screws to {c} Nm. Do not overtighten plastic inserts.",
            "Replace any cover that no longer closes flush.",
        ),
    ),
    (
        "4 Accessories",
        (
            "The pilot circuit of the optional kit runs at {d} bar and has its own gauge.",
            "Grease the optional linkage every {e} h with a lithium grease.",
            "Tighten the sensor bracket screws to {a} Nm after alignment.",
            "The cooling fan hub screws are tightened to {b} Nm.",
        ),
    ),
    (
        "8 Fault finding",
        (
            "A slow cycle often points to a blocked suction strainer or to air in the circuit.",
            "Check hoses for abrasion and fittings for leaks before adjusting any valve.",
            "Record every adjustment in the machine log with the date and the reading.",
        ),
    ),
    (
        "9 Storage of spares",
        (
            "Keep seals in their sealed bags, away from sunlight and heat.",
            "Rotate stock so that the oldest seals are used first.",
            "Fasteners with a thread locking patch must not be reused.",
        ),
    ),
)
PARTS = (
    "belt guard",
    "drip tray",
    "hose clamp",
    "lamp bracket",
    "terminal box",
    "oil cooler",
    "strainer housing",
    "gauge panel",
    "lifting eye",
    "base plate",
    "coupling shield",
    "inspection hatch",
    "breather cap",
    "pipe saddle",
    "cable gland",
    "handwheel",
    "silencer",
    "end cover",
    "sight glass",
    "junction bracket",
    "chain guard",
    "sensor mast",
    "pump cradle",
    "valve manifold cover",
    "return line clip",
    "fan cowl",
    "control box hinge",
    "emergency stop collar",
    "gearbox vent",
    "roller bracket",
    "tension screw lock",
    "suction elbow",
    "discharge flange",
    "accumulator strap",
    "heater flange",
    "level switch",
    "tie rod cap",
    "wheel chock mount",
    "earth stud",
    "nameplate",
)
SERVICE_LINES = (
    ("Tighten the {part} screws to {value} Nm and mark them with paint.", 7, 1),
    ("The test port at the {part} reads about {value} bar with the machine idle.", 21, 2),
    ("Clean the {part} every {value} h, more often in dusty rooms.", 120, 15),
)
SYNONYMS = {
    "head_bolt_torque": "fastening torque of the head screws",
    "operating_pressure": "working pressure of the system",
    "oil_interval": "renewal interval for the lubricating oil",
    "filter_interval": "service life of the filter element",
    "seal_interval": "check interval for the seals",
    "mount_bolt_torque": "fastening torque of the motor foot screws",
}
DISTRACTORS = (
    ("aux_pump_torque", "tightening torque of the auxiliary pump bolts", "Nm", 27),
    ("fan_torque", "tightening torque of the cooling fan hub screws", "Nm", 16),
    ("pilot_pressure", "pilot circuit pressure", "bar", 34),
    ("grease_interval", "linkage grease interval", "h", 125),
)


def hard_documents() -> tuple[Document, ...]:
    result: list[Document] = []
    for index, machine in enumerate(MACHINES):
        own = [_harder(d, index) for d in documents() if d.model == machine.model]
        result += own + _chains(machine) + _distractors(machine, index) + _sibling(machine, own, index)
    return tuple(result)


def _notes(index: int) -> tuple[tuple[str, tuple[str, ...]], ...]:
    numbers = {"a": 18 + index, "b": 9 + index, "c": 6 + index, "d": 42 + index, "e": 160 + index * 10}
    filled = tuple((head, tuple(line.format(**numbers) for line in lines)) for head, lines in FILLER)
    return (*filled[:4], *_service_sections(index), *filled[4:])


def _service_sections(index: int) -> tuple[tuple[str, tuple[str, ...]], ...]:
    """Routine work on other parts: many values in the same units as the ones asked about."""
    sections = []
    for number, (line, start, step) in enumerate(SERVICE_LINES):
        heading = f"{4}.{number + 1} Routine work, part {number + 1}"
        lines = tuple(
            line.format(part=part, value=start + index + position * step)
            for position, part in enumerate(PARTS)
        )
        sections.append((heading, lines))
    return tuple(sections)


def _harder(document: Document, index: int) -> Document:
    """Manuals grow; every other bulletin rule is worded with a synonym."""
    if document.is_manual:
        return replace(document, notes=_notes(index))
    if int(document.id[-2:]) % 2 == 0 or document.id.endswith("07"):
        rules = tuple(replace(r, wording=SYNONYMS[r.parameter]) for r in document.rules)
        return replace(document, rules=rules)
    return document


def _bulletin(m: Machine, number: int, effective: date, rule: Rule, **extra: object) -> Document:
    return Document(
        id=f"SB-{m.code}-{number:02d}",
        model=m.model,
        title=f"Service bulletin {number:02d} for the {m.name}",
        revision="1",
        issued=effective,
        effective=effective,
        rules=(rule,),
        **extra,  # type: ignore[arg-type]
    )


def _chains(m: Machine) -> list[Document]:
    """Later bulletins that supersede earlier ones."""
    oil = Rule("oil_interval", "7.1", Quantity(m.hours[0] // 2, "h"), True, SYNONYMS["oil_interval"])
    pressure = Rule("operating_pressure", "6.1", Quantity(m.pressures[0] + 3, "bar"), True)
    return [
        _bulletin(m, 8, date(2025, 12, 1), oil, supersedes_documents=(f"SB-{m.code}-03",)),
        _bulletin(
            m,
            9,
            date(2026, 2, 1),
            pressure,
            serial_from=m.pressure_exception_from,
            supersedes_documents=(f"SB-{m.code}-02",),
        ),
    ]


def _distractors(m: Machine, index: int) -> list[Document]:
    return [
        _bulletin(
            m,
            10 + offset,
            date(2024, 3 + offset * 3, 1),
            Rule(key, "4", Quantity(value + index, unit), wording=label),
        )
        for offset, (key, label, unit, value) in enumerate(DISTRACTORS)
    ]


def _sibling(m: Machine, own: list[Document], index: int) -> list[Document]:
    """A near-namesake model whose values all differ."""
    model = f"{m.model}X"
    manual = own[0]
    rules = tuple(
        replace(r, quantity=Quantity(r.quantity.value + 11 + index, r.quantity.unit)) for r in manual.rules
    )
    head = rules[0]
    revised = replace(head, quantity=Quantity(head.quantity.value + 4, "Nm"), replaces_manual=True)
    return [
        replace(
            manual,
            id=f"MM-{m.code}X-A",
            model=model,
            rules=rules,
            title=f"Maintenance manual for the {m.name.replace(m.model, model)}",
        ),
        Document(
            id=f"SB-{m.code}X-01",
            model=model,
            revision="1",
            issued=date(2024, 7, 1),
            title=f"Service bulletin 01 for the {m.name.replace(m.model, model)}",
            effective=date(2024, 7, 1),
            rules=(revised,),
        ),
    ]
