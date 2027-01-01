"""What a reviewer decided about a finding. A decision never changes an answer."""

from dataclasses import dataclass
from typing import Literal, Protocol

Action = Literal["confirmed", "dismissed"]


@dataclass(frozen=True)
class Decision:
    action: Action
    note: str = ""


class DecisionStore(Protocol):
    def current(self) -> dict[str, Decision]:
        """The latest decision of every decided finding."""

    def add(self, finding: str, decision: Decision) -> None: ...

    def undo(self, finding: str) -> Decision | None:
        """Takes back the latest decision and returns the one that is current again."""


class MemoryDecisions:
    def __init__(self) -> None:
        self._history: dict[str, list[Decision]] = {}

    def current(self) -> dict[str, Decision]:
        return {finding: history[-1] for finding, history in self._history.items() if history}

    def add(self, finding: str, decision: Decision) -> None:
        self._history.setdefault(finding, []).append(decision)

    def undo(self, finding: str) -> Decision | None:
        history = self._history.get(finding, [])
        if history:
            history.pop()
        return history[-1] if history else None
