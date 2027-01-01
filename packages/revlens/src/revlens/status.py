"""Outcome of answering a question."""

from enum import StrEnum


class Status(StrEnum):
    ANSWERED = "answered"
    CONFLICT = "conflict"
    UNDETERMINED = "undetermined"
    NOT_FOUND = "not_found"
