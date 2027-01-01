"""PostgreSQL storage: review decisions, and label vectors searched with pgvector."""

from collections.abc import Sequence

import psycopg
from pgvector.psycopg import register_vector

from revlens.matching import CANDIDATES, Embedder
from revlens_api.decisions import Action, Decision

_SCHEMA = (
    "CREATE EXTENSION IF NOT EXISTS vector",
    "CREATE TABLE IF NOT EXISTS decisions ("
    "id bigserial PRIMARY KEY, finding text NOT NULL, action text NOT NULL, note text NOT NULL)",
    "CREATE TABLE IF NOT EXISTS labels (label text PRIMARY KEY, embedding vector NOT NULL)",
)


def connect(url: str) -> psycopg.Connection:
    """A connection with the schema in place. Closing its context commits."""
    connection = psycopg.connect(url)
    # Concurrent "IF NOT EXISTS" can still collide, so one connection creates at a time.
    connection.execute("SELECT pg_advisory_xact_lock(hashtext('revlens_schema'))")
    for statement in _SCHEMA:
        connection.execute(statement)
    # Without this the new tables stay locked until the caller's transaction ends.
    connection.commit()
    register_vector(connection)
    return connection


class PostgresDecisions:
    def __init__(self, url: str) -> None:
        self._url = url

    def current(self) -> dict[str, Decision]:
        with connect(self._url) as connection:
            rows = connection.execute(
                "SELECT DISTINCT ON (finding) finding, action, note FROM decisions ORDER BY finding, id DESC"
            ).fetchall()
        return {finding: Decision(action, note) for finding, action, note in rows}

    def add(self, finding: str, decision: Decision) -> None:
        with connect(self._url) as connection:
            connection.execute(
                "INSERT INTO decisions (finding, action, note) VALUES (%s, %s, %s)",
                (finding, decision.action, decision.note),
            )

    def undo(self, finding: str) -> Decision | None:
        with connect(self._url) as connection:
            connection.execute(
                "DELETE FROM decisions WHERE id = (SELECT max(id) FROM decisions WHERE finding = %s)",
                (finding,),
            )
            row: tuple[Action, str] | None = connection.execute(
                "SELECT action, note FROM decisions WHERE finding = %s ORDER BY id DESC LIMIT 1", (finding,)
            ).fetchone()
        return Decision(*row) if row else None


class PostgresShortlist:
    """The labels nearest to a question, found by pgvector. Label vectors are stored once."""

    def __init__(self, url: str, embedder: Embedder, limit: int = CANDIDATES) -> None:
        self._url = url
        self._embedder = embedder
        self._limit = limit

    def __call__(self, question: str, labels: Sequence[str]) -> list[int]:
        with connect(self._url) as connection:
            self._store_missing(connection, labels)
            rows = connection.execute(
                "SELECT label FROM labels WHERE label = ANY(%s) ORDER BY embedding <=> %s LIMIT %s",
                (list(labels), self._embedder.embed([question])[0], self._limit),
            ).fetchall()
        positions = {label: position for position, label in enumerate(labels)}
        return [positions[label] for (label,) in rows]

    def _store_missing(self, connection: psycopg.Connection, labels: Sequence[str]) -> None:
        stored = connection.execute("SELECT label FROM labels WHERE label = ANY(%s)", (list(labels),))
        known = {label for (label,) in stored.fetchall()}
        missing = [label for label in dict.fromkeys(labels) if label not in known]
        if missing:
            with connection.cursor() as cursor:
                cursor.executemany(
                    "INSERT INTO labels (label, embedding) VALUES (%s, %s) ON CONFLICT (label) DO NOTHING",
                    list(zip(missing, self._embedder.embed(missing), strict=True)),
                )
