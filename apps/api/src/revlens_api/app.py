"""HTTP routes. All input is validated here; the work is done by the service."""

from datetime import date
from pathlib import Path
from typing import Annotated, Any

from fastapi import APIRouter, FastAPI, HTTPException, Query, Request, Response
from fastapi.responses import JSONResponse
from fastapi.staticfiles import StaticFiles
from pydantic import BaseModel, Field

from revlens.llm import RecordingMissing
from revlens.model import Machine
from revlens_api.decisions import Action, Decision, DecisionStore
from revlens_api.service import NotFound, Service

MAX_TEXT = 500
MAX_SERIAL = 10_000_000

Question = Annotated[str, Query(min_length=1, max_length=MAX_TEXT)]
Name = Annotated[str, Query(min_length=1, max_length=64)]
Serial = Annotated[int, Query(ge=1, le=MAX_SERIAL)]
Day = Annotated[date, Query(alias="date")]


class DecisionBody(BaseModel):
    action: Action
    note: str = Field(default="", max_length=MAX_TEXT)


def create_app(service: Service, decisions: DecisionStore, web: Path | None = None) -> FastAPI:
    app = FastAPI(title="Revlens", docs_url="/api/docs", openapi_url="/api/openapi.json")
    _report_errors(app)
    app.include_router(_question_routes(service))
    app.include_router(_document_routes(service))
    app.include_router(_finding_routes(service, decisions))

    @app.get("/api/{unknown:path}")
    def unknown(unknown: str) -> None:
        raise HTTPException(status_code=404)

    if web:
        app.mount("/", StaticFiles(directory=web, html=True), name="web")
    return app


def _report_errors(app: FastAPI) -> None:
    @app.exception_handler(NotFound)
    def not_found(_: Request, error: NotFound) -> JSONResponse:
        return JSONResponse({"detail": {"code": "not_found", "message": str(error)}}, status_code=404)

    @app.exception_handler(RecordingMissing)
    def no_recording(_: Request, error: RecordingMissing) -> JSONResponse:
        message = "This question has no recorded result. Pick a sample question or run in live mode."
        return JSONResponse({"detail": {"code": "no_recording", "message": message}}, status_code=409)


def _question_routes(service: Service) -> APIRouter:
    router = APIRouter(prefix="/api")

    @router.get("/meta")
    def meta() -> dict[str, Any]:
        return service.meta()

    @router.get("/pipeline")
    def pipeline() -> dict[str, Any]:
        return service.pipeline()

    @router.get("/ask")
    def ask(question: Question, model: Name, serial: Serial, on: Day) -> dict[str, Any]:
        return service.ask(question, Machine(model, serial), on)

    @router.get("/timeline")
    def timeline(question: Question, model: Name, serial: Serial) -> list[dict[str, Any]]:
        return service.timeline(question, Machine(model, serial))

    return router


def _document_routes(service: Service) -> APIRouter:
    router = APIRouter(prefix="/api")

    @router.get("/documents")
    def documents(model: Name) -> list[dict[str, Any]]:
        return service.documents(model)

    @router.get("/documents/{document}/pages/{page}.png")
    def page(document: str, page: int) -> Response:
        return Response(service.page_png(document, page), media_type="image/png")

    @router.get("/compare/pairs")
    def pairs(model: Name) -> list[dict[str, str]]:
        return service.pairs(model)

    @router.get("/compare")
    def compare(old: Name, new: Name) -> list[dict[str, Any]]:
        return service.compare(old, new)

    @router.get("/impact")
    def impact(document: Name) -> dict[str, Any]:
        return service.impact(document)

    return router


def _finding_routes(service: Service, decisions: DecisionStore) -> APIRouter:
    router = APIRouter(prefix="/api/findings")

    @router.get("")
    def findings(on: Day) -> list[dict[str, Any]]:
        decided = decisions.current()
        return [{**f, "decision": decided.get(f["id"])} for f in service.findings(on)]

    def require_finding(finding: str, on: date) -> None:
        if all(f["id"] != finding for f in service.findings(on)):
            raise NotFound(f"No finding {finding}")

    @router.put("/{finding}/decision")
    def decide(finding: str, on: Day, body: DecisionBody) -> dict[str, Any]:
        require_finding(finding, on)
        decision = Decision(body.action, body.note)
        decisions.add(finding, decision)
        return {"decision": decision}

    @router.delete("/{finding}/decision")
    def undo(finding: str, on: Day) -> dict[str, Any]:
        require_finding(finding, on)
        return {"decision": decisions.undo(finding)}

    return router
