"""The committed recordings must be enough to run the demo without any model."""

import sys
from datetime import date
from pathlib import Path

import pytest
from fastapi.testclient import TestClient

from revlens_api.serve import build_app

ROOT = Path(__file__).parents[3]


@pytest.fixture(scope="module")
def client() -> TestClient:
    return TestClient(
        build_app({"REVLENS_DEMO": str(ROOT / "demo"), "REVLENS_PDFS": str(ROOT / "corpus/easy/pdf")})
    )


def test_the_demo_runs_on_recordings_without_loading_a_model(monkeypatch: pytest.MonkeyPatch) -> None:
    # Importing the local models would fail the test.
    monkeypatch.setitem(sys.modules, "revlens.local", None)

    app = build_app({"REVLENS_DEMO": str(ROOT / "demo"), "REVLENS_PDFS": str(ROOT / "corpus/easy/pdf")})

    assert TestClient(app).get("/api/meta").json()["mode"] == "recorded"


def test_every_sample_question_has_a_recording(client: TestClient) -> None:
    meta = client.get("/api/meta").json()
    for machine in meta["machines"]:
        assert machine["questions"]
        for question in machine["questions"]:
            params = {"question": question, "model": machine["model"], "serial": 1000}
            response = client.get("/api/ask", params=params | {"date": meta["default_date"]})
            assert response.status_code == 200, question
            assert client.get("/api/timeline", params=params).status_code == 200


def test_every_document_has_a_recorded_impact(client: TestClient) -> None:
    for machine in client.get("/api/meta").json()["machines"]:
        for document in client.get("/api/documents", params={"model": machine["model"]}).json():
            assert client.get("/api/impact", params={"document": document["id"]}).status_code == 200


def test_recorded_timings_are_labelled(client: TestClient) -> None:
    meta = client.get("/api/meta").json()
    machine = meta["machines"][0]
    params = {"question": machine["questions"][0], "model": machine["model"], "serial": 1}

    body = client.get("/api/ask", params=params | {"date": date(2026, 3, 1).isoformat()}).json()
    pipeline = client.get("/api/pipeline").json()

    assert body["stages"][0]["recorded"] is True
    assert body["stages"][0]["seconds"] > 0
    assert [s["name"] for s in pipeline["build"]] == ["read PDFs", "link statements"]
    assert {r["system"] for r in pipeline["benchmark"]} == {"A", "B", "C"}
