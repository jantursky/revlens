"""Revlens as a system under test."""

import time
from pathlib import Path

from revlens.index import Index
from revlens.matching import ItemFinder
from revlens.model import Machine
from revlens.verify import verify
from revlens_bench.rag import Question, Reply, Result


class RevlensSystem:
    def __init__(self, index: Index, folder: Path, finder: ItemFinder) -> None:
        self._index = index
        self._folder = folder
        self._finder = finder

    def answer(self, question: Question) -> Result:
        started = time.perf_counter()
        machine = Machine(question.model, question.serial)
        answer = verify(self._index.ask(question.text, machine, question.on, self._finder), self._folder)
        return Result(Reply(answer.status, answer.quantity), 0, 0, time.perf_counter() - started)
