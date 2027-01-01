"""Writes everything the web app can ask as files, for a hosted demo with no backend.

An answer only changes on a day when some document is issued or takes effect, and at a serial number
where some document starts or stops applying. One stored answer per such interval is therefore enough.
"""

import argparse
import json
from collections.abc import Mapping
from datetime import date, timedelta
from pathlib import Path
from typing import Any

from revlens.model import Machine
from revlens_api.serve import build_service
from revlens_api.service import Service

PACKAGE = "revlens"


def export(environment: Mapping[str, str], target: Path, site: str, docs: str) -> None:
    service = build_service(environment)
    meta = service.meta()
    data = target / "data"
    every_day = sorted({day for m in meta["machines"] for day in _change_days(service, m["model"])})
    _write(data / "meta.json", meta | {"finding_days": every_day})
    _write(data / "pipeline.json", service.pipeline())
    for day in every_day:
        _write(data / f"findings/{day}.json", service.findings(date.fromisoformat(day)))
    for machine in meta["machines"]:
        _export_model(service, data, machine)
    for document in service.index.documents:
        _write(data / f"impact/{document}.json", service.impact(document))
        _export_pages(service, data / "pages", document)
    _write_text(target / "robots.txt", f"User-agent: *\nAllow: /\nSitemap: {site}/sitemap.xml\n")
    _write_text(target / "sitemap.xml", _sitemap(site))
    _write_text(target / "llms.txt", _llms(meta, docs))


def _change_days(service: Service, model: str) -> list[str]:
    own = [d for d in service.index.documents.values() if d.model == model]
    days = {day for d in own for day in (d.issued, d.effective) if day}
    # The day before the first document stands for every earlier date.
    days.add(min(days) - timedelta(days=1))
    return [day.isoformat() for day in sorted(days)]


def _export_model(service: Service, data: Path, machine: Mapping[str, Any]) -> None:
    model = machine["model"]
    days = _change_days(service, model)
    answers, timelines = {}, {}
    for question in machine["questions"]:
        for start, _ in machine["serials"]:
            on_machine = Machine(model, start)
            timelines[f"{question}|{start}"] = service.timeline(question, on_machine)
            for day in days:
                answer = service.ask(question, on_machine, date.fromisoformat(day))
                answers[f"{question}|{start}|{day}"] = answer
    _write(data / f"answers/{model}.json", {"days": days, "answers": answers})
    _write(data / f"timelines/{model}.json", timelines)
    _write(data / f"documents-{model}.json", service.documents(model))
    pairs = service.pairs(model)
    _write(data / f"pairs-{model}.json", pairs)
    for pair in pairs:
        rows = service.compare(pair["old"], pair["new"])
        _write(data / f"compare/{pair['old']}__{pair['new']}.json", rows)


def _export_pages(service: Service, folder: Path, document: str) -> None:
    folder.mkdir(parents=True, exist_ok=True)
    for page in range(1, service.page_count(document) + 1):
        (folder / f"{document}-{page}.png").write_bytes(service.page_png(document, page))


def _write(path: Path, content: object) -> None:
    _write_text(path, json.dumps(content, default=_plain, separators=(",", ":")))


def _write_text(path: Path, content: str) -> None:
    path.parent.mkdir(parents=True, exist_ok=True)
    path.write_text(content, encoding="utf-8")


def _plain(value: object) -> str:
    if isinstance(value, date):
        return value.isoformat()
    raise TypeError(f"{type(value).__name__} cannot be written as JSON")


def _sitemap(site: str) -> str:
    return (
        '<?xml version="1.0" encoding="UTF-8"?>\n'
        '<urlset xmlns="http://www.sitemaps.org/schemas/sitemap/0.9">\n'
        f"  <url><loc>{site}/</loc></url>\n"
        "</urlset>\n"
    )


def _llms(meta: Mapping[str, Any], docs: str) -> str:
    models = ", ".join(m["model"] for m in meta["machines"])
    return f"""# Revlens

A Python library that answers maintenance questions from machine manuals and service bulletins using
only the revision valid for a given machine and date, and says why. When validity cannot be decided or
sources conflict with no rule, it gives no value.

## Install

pip install {PACKAGE}          # library and `revlens` command
pip install "{PACKAGE}[local]" # adds the local embedding and reranking models

## Minimal setup

```python
from datetime import date
from pathlib import Path

from revlens.index import build_index
from revlens.local import FastEmbedder, local_matcher
from revlens.model import Machine

embedder = FastEmbedder()
index = build_index(Path("manuals"), embedder)
answer = index.ask(
    "What is the torque of the cylinder head bolts?",
    Machine("VH-200", 1000),
    date(2026, 1, 10),
    local_matcher(embedder),
)
print(answer.status, answer.quantity, [s.document for s in answer.sources])
```

## Main API

- `build_index(folder, embedder)` reads PDF files into an `Index`.
- `Index.ask(question, machine, on, finder)` returns status, value, sources and excluded values.
- `revlens.features`: `timeline`, `impact`, `run_checks`.
- `revlens.review`: `findings`, `compare`.
- `revlens.verify.verify(answer, folder)` checks every citation against its page.
- Statuses: answered, conflict, undetermined, not_found. Only answered carries a value.

The PDFs must state their applicability in the header wording the parser knows. See the docs.

This demo contains invented machines only: {models}.

## Docs

- {docs}
- {docs}/llms-full.txt
"""


def main() -> None:  # pragma: no cover - command line entry
    import os  # noqa: PLC0415

    parser = argparse.ArgumentParser(description=__doc__)
    parser.add_argument("target", type=Path)
    parser.add_argument("--site", required=True, help="public URL of the demo")
    parser.add_argument("--docs", required=True, help="public URL of the docs")
    arguments = parser.parse_args()
    export(os.environ, arguments.target, arguments.site, arguments.docs)


if __name__ == "__main__":  # pragma: no cover
    main()
