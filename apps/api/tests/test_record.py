from pathlib import Path

from fakes import CoverageReranker, WordEmbedder
from fastapi.testclient import TestClient

from revlens.matching import Matcher
from revlens_api.record import record
from revlens_api.serve import build_app


def test_what_is_recorded_is_enough_to_serve(corpus: Path, tmp_path: Path) -> None:
    demo = tmp_path / "demo"
    embedder = WordEmbedder()

    record(corpus / "easy", demo, embedder, Matcher(embedder, CoverageReranker(), min_score=0.5))
    client = TestClient(build_app({"REVLENS_DEMO": str(demo), "REVLENS_PDFS": str(corpus / "easy/pdf")}))

    meta = client.get("/api/meta").json()
    machine = meta["machines"][0]
    params = {"question": machine["questions"][0], "model": machine["model"], "serial": 1}
    assert client.get("/api/ask", params=params | {"date": meta["default_date"]}).status_code == 200
    document = client.get("/api/documents", params={"model": machine["model"]}).json()[0]["id"]
    assert client.get("/api/impact", params={"document": document}).status_code == 200
