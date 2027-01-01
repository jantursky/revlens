"""Every Python block in the READMEs and the docs must run."""

import re
import shutil
import sys
import types
from pathlib import Path

import pytest
from fakes import CoverageReranker, WordEmbedder

from revlens.matching import Embedder, Matcher

ROOT = Path(__file__).parents[3]
PAGES = [ROOT / "README.md", ROOT / "packages/revlens/README.md", *(ROOT / "apps/docs/docs").glob("*.md")]
SAMPLES = [
    (f"{page.relative_to(ROOT)}#{number}", code)
    for page in PAGES
    for number, code in enumerate(re.findall(r"```python\n(.*?)```", page.read_text(encoding="utf-8"), re.S))
]


def stand_in_models() -> types.ModuleType:
    """The samples use the local models. The tests must not download them."""
    module = types.ModuleType("revlens.local")
    module.FastEmbedder = WordEmbedder  # type: ignore[attr-defined]

    def local_matcher(embedder: Embedder) -> Matcher:
        return Matcher(embedder, CoverageReranker(), min_score=0.5)

    module.local_matcher = local_matcher  # type: ignore[attr-defined]
    return module


def test_there_are_samples_to_check() -> None:
    assert len(SAMPLES) >= 4


@pytest.mark.parametrize(("name", "code"), SAMPLES, ids=[name for name, _ in SAMPLES])
def test_sample_runs(name: str, code: str, tmp_path: Path, monkeypatch: pytest.MonkeyPatch) -> None:
    shutil.copytree(ROOT / "corpus/easy/pdf", tmp_path / "manuals")
    monkeypatch.chdir(tmp_path)
    monkeypatch.setitem(sys.modules, "revlens.local", stand_in_models())

    exec(compile(code, name, "exec"), {"__name__": "sample"})  # noqa: S102 - our own documentation
