<p align="center">
  <img src="https://raw.githubusercontent.com/jantursky/revlens/main/.github/assets/banner.svg" alt="Revlens: answers from the valid manual revision" width="460">
</p>

<p align="center">
  <a href="https://pypi.org/project/revlens/"><img src="https://img.shields.io/pypi/v/revlens" alt="PyPI version"></a>
  <a href="https://pypi.org/project/revlens/"><img src="https://img.shields.io/badge/python-3.12%2B-3457ad" alt="Python 3.12 or newer"></a>
  <a href="https://github.com/jantursky/revlens/tree/main/packages/revlens/src/revlens"><img src="https://img.shields.io/badge/types-mypy%20strict-3457ad" alt="Types checked with mypy strict"></a>
  <a href="https://github.com/jantursky/revlens/blob/main/LICENSE"><img src="https://img.shields.io/pypi/l/revlens" alt="MIT license"></a>
</p>

<p align="center">
  <a href="https://revlens-docs.vercel.app">Docs</a> ·
  <a href="https://revlens-two.vercel.app">Demo</a> ·
  <a href="https://pypi.org/project/revlens/">PyPI</a> ·
  <a href="https://github.com/jantursky/revlens/blob/main/CHANGELOG.md">Changelog</a>
</p>

# Revlens

Revlens is a Python library that answers maintenance questions from machine manuals and service
bulletins using only the revision valid for a given machine and date, and shows why. When that cannot
be decided, or sources conflict with no rule, it gives no value.

```sh
pip install "revlens[local]"
```

```python
from datetime import date
from pathlib import Path

from revlens.index import build_index
from revlens.local import FastEmbedder, local_matcher
from revlens.model import Machine

embedder = FastEmbedder()
index = build_index(Path("manuals"), embedder)

answer = index.ask(
    "What is the tightening torque of the cylinder head bolts?",
    Machine("VH-200", 1000),
    date(2026, 1, 10),
    local_matcher(embedder),
)
print(answer.status, answer.quantity)
```

Tested on synthetic documents only. Read the limitations before you rely on it.

MIT
