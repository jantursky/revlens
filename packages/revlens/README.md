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

[Documentation](https://revlens-docs.vercel.app) · [Source](https://github.com/jantursky/revlens) ·
[Demo](https://revlens-two.vercel.app)

Tested on synthetic documents only. Read the limitations before you rely on it.

MIT
