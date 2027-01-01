from pathlib import Path

import pytest


@pytest.fixture(scope="session")
def corpus() -> Path:
    """The committed synthetic documents."""
    return Path(__file__).parents[3] / "corpus"
