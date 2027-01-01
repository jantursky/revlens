"""Builds the app from the environment and runs it.

REVLENS_MODE is `recorded` (default, no model needed) or `live`. REVLENS_DEMO holds the index, the
checks and the recordings; REVLENS_PDFS the documents; REVLENS_WEB the built web app; DATABASE_URL
switches decisions and candidate search to PostgreSQL.
"""

import json
import os
from collections.abc import Mapping
from pathlib import Path
from typing import Any

import uvicorn
from fastapi import FastAPI

from revlens.guard_file import load_checks
from revlens.index import Index
from revlens.matching import ItemFinder, RecordedMatcher
from revlens_api.app import create_app
from revlens_api.decisions import DecisionStore, MemoryDecisions
from revlens_api.service import Mode, Service

DEFAULT_PORT = 8000


def build_app(environment: Mapping[str, str]) -> FastAPI:
    web = environment.get("REVLENS_WEB")
    decisions = _decisions(environment.get("DATABASE_URL", ""))
    return create_app(build_service(environment), decisions, Path(web) if web else None)


def build_service(environment: Mapping[str, str]) -> Service:
    demo = Path(environment.get("REVLENS_DEMO", "demo"))
    folder = Path(environment.get("REVLENS_PDFS", demo.parent / "corpus/easy/pdf"))
    database = environment.get("DATABASE_URL", "")
    mode = _mode(environment.get("REVLENS_MODE", "recorded"))
    recording = json.loads((demo / "recording.json").read_text(encoding="utf-8"))
    return Service(
        index=Index.load(demo / "index.json"),
        finder=_finder(mode, demo, database),
        folder=folder,
        checks=load_checks(demo / "checks.yaml"),
        mode=mode,
        questions=recording["questions"],
        build_stages=recording["build"],
        recorded_find=recording["find_seconds"],
        benchmark=_benchmark(Path(environment.get("REVLENS_BENCHMARK", demo.parent / "benchmark/results"))),
    )


def _mode(value: str) -> Mode:
    if value == "recorded":
        return "recorded"
    if value == "live":
        return "live"
    raise ValueError(f"REVLENS_MODE must be recorded or live, not {value!r}")


def _finder(mode: Mode, demo: Path, database: str) -> ItemFinder:
    if mode == "recorded":
        return RecordedMatcher(demo / "matches.json")
    from revlens.local import MIN_SCORE, CrossEncoderReranker, FastEmbedder  # noqa: PLC0415
    from revlens.matching import Matcher  # noqa: PLC0415

    embedder = FastEmbedder()
    shortlist = None
    if database:
        from revlens_api.postgres import PostgresShortlist  # noqa: PLC0415

        shortlist = PostgresShortlist(database, embedder)
    return Matcher(embedder, CrossEncoderReranker(), min_score=MIN_SCORE, shortlist=shortlist)


def _decisions(database: str) -> DecisionStore:
    if not database:
        return MemoryDecisions()
    from revlens_api.postgres import PostgresDecisions  # noqa: PLC0415

    return PostgresDecisions(database)


def _benchmark(results: Path) -> list[dict[str, Any]]:
    rows = []
    for path in sorted(results.glob("*.json")):
        for system, splits in json.loads(path.read_text(encoding="utf-8"))["systems"].items():
            rows += [
                {"suite": path.stem, "system": system, "split": split, **metrics}
                for split, metrics in splits.items()
            ]
    return rows


def main() -> None:  # pragma: no cover - starts a server
    host = os.environ.get("REVLENS_HOST", "127.0.0.1")
    port = int(os.environ.get("PORT", DEFAULT_PORT))
    uvicorn.run(build_app(os.environ), host=host, port=port)


if __name__ == "__main__":  # pragma: no cover
    main()
