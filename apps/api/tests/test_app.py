from pathlib import Path

import pytest
from fakes import CoverageReranker, WordEmbedder
from fastapi.testclient import TestClient

from revlens.guard_file import load_checks
from revlens.index import Index, build_index
from revlens.matching import Matcher, RecordedMatcher
from revlens_api.app import create_app
from revlens_api.decisions import MemoryDecisions
from revlens_api.service import Service

HEAD = "What is the tightening torque of the cylinder head bolts?"
ASK = {"question": HEAD, "model": "VH-200", "serial": 1000, "date": "2026-03-01"}


@pytest.fixture(scope="module")
def index(corpus: Path) -> Index:
    return build_index(corpus / "easy/pdf")


def client_for(index: Index, corpus: Path, finder: object = None) -> TestClient:
    service = Service(
        index=index,
        finder=finder or Matcher(WordEmbedder(), CoverageReranker(), min_score=0.7),
        folder=corpus / "easy/pdf",
        checks=load_checks(corpus / "easy/guard.yaml"),
        mode="live",
        questions={"VH-200": (HEAD,)},
    )
    return TestClient(create_app(service, MemoryDecisions()))


@pytest.fixture
def client(index: Index, corpus: Path) -> TestClient:
    return client_for(index, corpus)


def test_meta_lists_machines_questions_and_the_default_date(client: TestClient) -> None:
    meta = client.get("/api/meta").json()

    machine = next(m for m in meta["machines"] if m["model"] == "VH-200")
    assert machine["questions"] == [HEAD]
    assert machine["serials"][0] == [1, machine["serials"][1][0] - 1]
    assert meta["mode"] == "live"
    assert meta["first_date"] < meta["default_date"]


def test_ask_returns_the_value_with_citations_that_can_be_shown(client: TestClient) -> None:
    body = client.get("/api/ask", params=ASK).json()

    assert (body["status"], body["quantity"]) == ("answered", {"value": 52, "unit": "Nm"})
    source = body["sources"][0]
    assert source["document"] == "MM-VH200-B"
    assert source["page_size"][0] > source["box"][2]
    assert any(e["reason"] == "superseded by MM-VH200-B" for e in body["excluded"])
    assert [s["name"] for s in body["stages"]] == ["find item", "resolve", "verify citations"]
    assert all(s["seconds"] >= 0 and s["tokens"] == 0 for s in body["stages"])


@pytest.mark.parametrize(
    "change",
    [{"question": ""}, {"question": "x" * 501}, {"serial": 0}, {"date": "yesterday"}],
)
def test_ask_rejects_bad_input(client: TestClient, change: dict[str, object]) -> None:
    assert client.get("/api/ask", params=ASK | change).status_code == 422


def test_an_unknown_model_is_reported(client: TestClient) -> None:
    assert client.get("/api/ask", params=ASK | {"model": "ZZ"}).status_code == 404


def test_a_question_without_a_recording_says_so(index: Index, corpus: Path, tmp_path: Path) -> None:
    client = client_for(index, corpus, RecordedMatcher(tmp_path / "none.json"))

    response = client.get("/api/ask", params=ASK)

    assert (response.status_code, response.json()["detail"]["code"]) == (409, "no_recording")


def test_timeline_names_the_document_behind_each_change(client: TestClient) -> None:
    periods = client.get("/api/timeline", params={k: v for k, v in ASK.items() if k != "date"}).json()

    assert periods[0]["quantity"]["value"] == 45
    assert "MM-VH200-B" in periods[-1]["caused_by"] or periods[-1]["quantity"]["value"] == 52
    assert all(p["start"] for p in periods)


def test_documents_of_a_model_are_listed_with_their_applicability(client: TestClient) -> None:
    documents = client.get("/api/documents", params={"model": "VH-200"}).json()

    manual = next(d for d in documents if d["id"] == "MM-VH200-B")
    assert manual["is_manual"]
    assert "MM-VH200-A" in manual["supersedes"]
    assert manual["items"]


def test_a_cited_page_is_served_as_an_image(client: TestClient) -> None:
    response = client.get("/api/documents/MM-VH200-B/pages/1.png")

    assert response.headers["content-type"] == "image/png"
    assert response.content.startswith(b"\x89PNG")


@pytest.mark.parametrize("path", ["nope/pages/1.png", "MM-VH200-B/pages/99.png", "MM-VH200-B/pages/0.png"])
def test_a_page_that_does_not_exist_is_404(client: TestClient, path: str) -> None:
    assert client.get(f"/api/documents/{path}").status_code == 404


def test_two_revisions_can_be_compared(client: TestClient) -> None:
    pairs = client.get("/api/compare/pairs", params={"model": "VH-200"}).json()
    rows = client.get("/api/compare", params={"old": "MM-VH200-A", "new": "MM-VH200-B"}).json()

    assert {"old": "MM-VH200-A", "new": "MM-VH200-B"} in pairs
    assert any(r["changed"] and r["old"]["quantity"]["value"] == 45 for r in rows)
    assert client.get("/api/compare", params={"old": "nope", "new": "MM-VH200-B"}).status_code == 404


def test_a_finding_can_be_decided_and_the_decision_undone(client: TestClient) -> None:
    finding = client.get("/api/findings", params={"date": "2026-03-01"}).json()[0]
    url = f"/api/findings/{finding['id']}/decision?date=2026-03-01"
    assert finding["decision"] is None

    client.put(url, json={"action": "confirmed", "note": "checked"})
    client.put(url, json={"action": "dismissed"})
    after = client.get("/api/findings", params={"date": "2026-03-01"}).json()[0]
    undone = client.delete(url).json()
    emptied = client.delete(url).json()

    assert after["decision"]["action"] == "dismissed"
    assert undone["decision"] == {"action": "confirmed", "note": "checked"}
    assert emptied["decision"] is None


def test_a_decision_is_validated(client: TestClient) -> None:
    assert (
        client.put("/api/findings/nope/decision?date=2026-03-01", json={"action": "confirmed"}).status_code
        == 404
    )
    assert (
        client.put("/api/findings/abc/decision?date=2026-03-01", json={"action": "delete"}).status_code == 422
    )


def test_impact_lists_saved_checks_the_document_changed_with_evidence(
    client: TestClient, index: Index
) -> None:
    changed = []
    for document in index.documents:
        changed += client.get("/api/impact", params={"document": document}).json()["changes"]

    assert changed
    assert any(c["evidence"] for c in changed)
    assert {"id", "kind", "question", "model", "serial", "date"} <= changed[0]["check"].keys()
    assert client.get("/api/impact", params={"document": "nope"}).status_code == 404


def test_a_finding_seen_on_an_earlier_date_can_be_decided(client: TestClient) -> None:
    def found(day: str) -> set[str]:
        return {f["id"] for f in client.get("/api/findings", params={"date": day}).json()}

    latest = client.get("/api/meta").json()["default_date"]
    days = ["2024-07-01", "2024-12-01", "2025-03-01", "2025-06-01", "2025-09-01"]
    day, only_then = next((d, found(d) - found(latest)) for d in days if found(d) - found(latest))
    url = f"/api/findings/{min(only_then)}/decision"

    assert client.put(url, params={"date": day}, json={"action": "confirmed"}).status_code == 200
    assert client.delete(url, params={"date": day}).status_code == 200
