"""The hosted demo has no backend, so what it serves must equal what the API would say."""

import json
from datetime import date, timedelta
from pathlib import Path

import pytest
from fastapi.testclient import TestClient

from revlens_api.export import export
from revlens_api.serve import build_app

ROOT = Path(__file__).parents[3]
ENVIRONMENT = {"REVLENS_DEMO": str(ROOT / "demo"), "REVLENS_PDFS": str(ROOT / "corpus/easy/pdf")}
SITE = "https://demo.example"


@pytest.fixture(scope="module")
def site(tmp_path_factory: pytest.TempPathFactory) -> Path:
    target = tmp_path_factory.mktemp("site")
    export(ENVIRONMENT, target, SITE, "https://docs.example")
    return target


def load(site: Path, name: str) -> object:
    return json.loads((site / "data" / name).read_text(encoding="utf-8"))


def latest(entries: list[int] | list[str], value: int | str) -> int | str:
    return max((e for e in entries if e <= value), default=entries[0])


def without_timings(answer: dict[str, object]) -> dict[str, object]:
    return {k: v for k, v in answer.items() if k != "stages"}


def test_the_stored_answer_for_an_interval_is_the_live_answer(site: Path) -> None:
    client = TestClient(build_app(ENVIRONMENT))
    meta = client.get("/api/meta").json()
    for machine in meta["machines"]:
        stored = load(site, f"answers/{machine['model']}.json")
        question = machine["questions"][0]
        first = date.fromisoformat(meta["first_date"]) - timedelta(days=30)
        for offset in range(0, 900, 61):
            day = (first + timedelta(days=offset)).isoformat()
            for serial in (1, 1500, 4321, 7000):
                params = {"question": question, "model": machine["model"], "serial": serial, "date": day}
                live = client.get("/api/ask", params=params).json()
                segment = latest([start for start, _ in machine["serials"]], serial)
                change_day = latest(stored["days"], day)
                kept = stored["answers"][f"{question}|{segment}|{change_day}"]
                assert without_timings(kept) == without_timings(live), (question, serial, day)


def test_every_file_the_web_app_asks_for_exists(site: Path) -> None:
    meta = load(site, "meta.json")
    for machine in meta["machines"]:
        model = machine["model"]
        for document in load(site, f"documents-{model}.json"):
            assert load(site, f"impact/{document['id']}.json")
            assert (site / f"data/pages/{document['id']}-1.png").read_bytes().startswith(b"\x89PNG")
        for pair in load(site, f"pairs-{model}.json"):
            assert load(site, f"compare/{pair['old']}__{pair['new']}.json")
        assert load(site, f"timelines/{model}.json")
    assert all((site / f"data/findings/{day}.json").exists() for day in meta["finding_days"])
    assert load(site, "pipeline.json")


def test_search_engines_and_agents_get_plain_files(site: Path) -> None:
    assert f"Sitemap: {SITE}/sitemap.xml" in (site / "robots.txt").read_text()
    assert f"<loc>{SITE}/</loc>" in (site / "sitemap.xml").read_text()
    llms = (site / "llms.txt").read_text()
    assert "pip install revlens" in llms
    assert "https://docs.example/llms-full.txt" in llms
    assert "VH-200" in llms
