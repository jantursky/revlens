"""A LangGraph node that answers with Revlens. Needs the `langgraph` extra."""

from collections.abc import Callable
from datetime import date
from pathlib import Path
from typing import NotRequired, TypedDict

from revlens.index import Answer, Index
from revlens.matching import ItemFinder
from revlens.model import Machine
from revlens.verify import verify


class RevlensState(TypedDict):
    question: str
    model: str
    serial: int
    date: date
    answer: NotRequired[Answer]


def answer_node(
    index: Index, folder: Path, finder: ItemFinder
) -> Callable[[RevlensState], dict[str, Answer]]:
    def node(state: RevlensState) -> dict[str, Answer]:
        machine = Machine(state["model"], state["serial"])
        answer = index.ask(state["question"], machine, state["date"], finder)
        return {"answer": verify(answer, folder)}

    return node
