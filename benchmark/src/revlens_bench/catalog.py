"""Invented maker, machines and documents. None of it describes real equipment."""

from dataclasses import dataclass
from datetime import date

from revlens.units import Quantity
from revlens_bench.spec import Document, Rule


@dataclass(frozen=True)
class Parameter:
    key: str
    label: str
    clause: str
    in_table: bool = False


PARAMETERS = {
    p.key: p
    for p in (
        Parameter("head_bolt_torque", "tightening torque of the cylinder head bolts", "5.1", True),
        Parameter("mount_bolt_torque", "tightening torque of the motor mount bolts", "5.1", True),
        Parameter("drain_plug_torque", "tightening torque of the drain plug", "5.1", True),
        Parameter("operating_pressure", "nominal operating pressure", "6.1"),
        Parameter("relief_pressure", "relief valve opening pressure", "6.2"),
        Parameter("oil_interval", "oil change interval", "7.1"),
        Parameter("filter_interval", "filter replacement interval", "7.2"),
        Parameter("seal_interval", "seal inspection interval", "7.3"),
    )
}
UNDOCUMENTED = Parameter("coolant_interval", "coolant flush interval", "")


@dataclass(frozen=True)
class Machine:
    model: str
    code: str
    name: str
    split: str
    serials: tuple[int, int, int]
    pressure_exception_from: int
    unit_change_until: int
    torques: tuple[int, int, int]
    pressures: tuple[int, int]
    hours: tuple[int, int, int]


MACHINES = (
    Machine(
        "VH-200",
        "VH200",
        "Veltrun VH-200 hydraulic press",
        "dev",
        (1000, 2500, 4200),
        3000,
        1999,
        (45, 80, 30),
        (160, 185),
        (1000, 500, 2000),
    ),
    Machine(
        "TC-40",
        "TC40",
        "Tessivar TC-40 conveyor drive",
        "dev",
        (210, 640, 930),
        800,
        399,
        (62, 110, 24),
        (90, 120),
        (1500, 750, 3000),
    ),
    Machine(
        "OA-7",
        "OA7",
        "Ombrel OA-7 air compressor",
        "held_out",
        (5100, 5600, 6300),
        6000,
        5299,
        (38, 95, 20),
        (8, 11),
        (2000, 250, 4000),
    ),
)
LBF_FT_PER_NM = 0.7376


def documents() -> tuple[Document, ...]:
    return tuple(d for machine in MACHINES for d in _machine_documents(machine))


def _rule(key: str, value: float, unit: str, *, replaces: bool = False) -> Rule:
    return Rule(key, PARAMETERS[key].clause, Quantity(value, unit), replaces)


def _machine_documents(m: Machine) -> list[Document]:
    head, mount, drain = m.torques
    operating, relief = m.pressures
    oil, filters, seals = m.hours
    manual_a, manual_b = f"MM-{m.code}-A", f"MM-{m.code}-B"

    def bulletin(number: int, effective: date | None, *rules: Rule, **applicability: object) -> Document:
        return Document(
            id=f"SB-{m.code}-{number:02d}",
            model=m.model,
            title=f"Service bulletin {number:02d} for the {m.name}",
            revision="1",
            issued=effective or date(2026, 1, 10),
            effective=effective,
            rules=rules,
            **applicability,  # type: ignore[arg-type]
        )

    def manual(
        doc_id: str, revision: str, effective: date, values: tuple[float, ...], **extra: object
    ) -> Document:
        units = ("Nm", "Nm", "Nm", "bar", "bar", "h", "h", "h")
        return Document(
            id=doc_id,
            model=m.model,
            title=f"Maintenance manual for the {m.name}",
            revision=revision,
            issued=effective,
            effective=effective,
            rules=tuple(_rule(k, v, u) for k, v, u in zip(PARAMETERS, values, units, strict=True)),
            is_manual=True,
            **extra,  # type: ignore[arg-type]
        )

    revised_head = head + 7
    return [
        manual(
            manual_a, "A", date(2024, 1, 15), (head, mount, drain, operating, relief, oil, filters, seals)
        ),
        bulletin(1, date(2024, 6, 1), _rule("head_bolt_torque", revised_head, "Nm", replaces=True)),
        bulletin(
            2,
            date(2024, 9, 1),
            _rule("operating_pressure", operating + operating // 8 + 1, "bar", replaces=True),
            serial_from=m.pressure_exception_from,
        ),
        bulletin(3, date(2025, 2, 1), _rule("oil_interval", oil * 3 // 4, "h", replaces=True)),
        bulletin(
            4,
            date(2025, 5, 1),
            _rule("mount_bolt_torque", round((mount + 9) * LBF_FT_PER_NM, 1), "lbf·ft", replaces=True),
            serial_to=m.unit_change_until,
        ),
        manual(
            manual_b,
            "B",
            date(2025, 8, 1),
            (revised_head, mount, drain + 4, operating, relief + 5, oil, filters, seals),
            supersedes_documents=(manual_a, f"SB-{m.code}-01"),
        ),
        bulletin(5, date(2025, 10, 1), _rule("filter_interval", filters * 4 // 5, "h", replaces=True)),
        bulletin(6, date(2025, 11, 1), _rule("filter_interval", filters * 3 // 5, "h", replaces=True)),
        _unclear_bulletin(m, bulletin, seals),
    ]


def _unclear_bulletin(m: Machine, bulletin: "callable", seals: int) -> Document:  # type: ignore[valid-type]
    """One machine lacks an effective date, the others lack usable serial numbers."""
    rule = _rule("seal_interval", seals // 2, "h", replaces=True)
    if m.code == "TC40":
        return bulletin(7, date(2026, 1, 10), rule, serial_note="units fitted with the revised seal carrier")  # type: ignore[misc,no-any-return]
    return bulletin(7, None, rule)  # type: ignore[misc,no-any-return]
