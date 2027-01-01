"""Runs against a real PostgreSQL with pgvector. scripts/check.sh starts one."""

import os
from concurrent.futures import ThreadPoolExecutor
from pathlib import Path

import numpy as np
import psycopg
import pytest
from fakes import CoverageReranker, words

from revlens.index import Index, build_index
from revlens.matching import Matcher
from revlens.model import Machine
from revlens_api.decisions import Decision
from revlens_api.postgres import PostgresDecisions, PostgresShortlist, connect

URL = os.environ.get("REVLENS_TEST_DATABASE_URL", "")
pytestmark = pytest.mark.skipif(not URL, reason="REVLENS_TEST_DATABASE_URL is not set")
DIMENSIONS = 256


class HashEmbedder:
    """Word overlap with a fixed vector length, as a real model has."""

    def embed(self, texts: list[str]) -> np.ndarray:
        matrix = np.full((len(texts), DIMENSIONS), 0.001)
        for row, text in enumerate(texts):
            for word in words(text):
                matrix[row, sum(map(ord, word)) % DIMENSIONS] += 1
        return matrix


@pytest.fixture(autouse=True)
def empty_database() -> None:
    with psycopg.connect(URL) as connection:
        connection.execute("DROP TABLE IF EXISTS decisions, labels")


@pytest.fixture(scope="module")
def index(corpus: Path) -> Index:
    return build_index(corpus / "easy/pdf")


def test_decisions_persist_and_undo_step_by_step() -> None:
    store = PostgresDecisions(URL)
    store.add("abc", Decision("confirmed", "checked"))
    store.add("abc", Decision("dismissed"))

    assert PostgresDecisions(URL).current() == {"abc": Decision("dismissed")}
    assert store.undo("abc") == Decision("confirmed", "checked")
    assert store.undo("abc") is None
    assert store.current() == {}


def test_the_first_connections_can_arrive_together() -> None:
    for _ in range(5):
        with psycopg.connect(URL) as connection:
            connection.execute("DROP TABLE IF EXISTS decisions, labels")
        with ThreadPoolExecutor(4) as pool:
            for connection in pool.map(connect, [URL] * 4):
                connection.close()


def test_candidates_come_from_pgvector_and_only_from_the_asked_labels() -> None:
    shortlist = PostgresShortlist(URL, HashEmbedder(), limit=1)
    labels = ["filter replacement interval", "cylinder head bolt torque"]

    assert shortlist("torque of the head bolts", labels) == [1]
    assert shortlist("torque of the head bolts", labels[:1]) == [0]


def test_the_matcher_works_on_the_database_shortlist(index: Index) -> None:
    embedder = HashEmbedder()
    finder = Matcher(embedder, CoverageReranker(), min_score=0.7, shortlist=PostgresShortlist(URL, embedder))

    item = index.item_for("What is the filter replacement interval?", Machine("VH-200", 1000), finder)

    assert item is not None
    assert "filter" in item.label.lower()
