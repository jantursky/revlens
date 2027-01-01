---
title: Getting started
description: Install Revlens, read a folder of PDF manuals and bulletins, and ask a maintenance question for one machine and one date.
sidebar:
  order: 2
---

Revlens needs Python 3.12 or newer.

```sh
pip install "revlens[local]"
```

The `local` extra brings the embedding and reranking models, which are downloaded on first use.

```python
from datetime import date
from pathlib import Path

from revlens.index import build_index
from revlens.local import FastEmbedder, local_matcher
from revlens.model import Machine
from revlens.verify import verify

folder = Path("manuals")
embedder = FastEmbedder()
index = build_index(folder, embedder)

answer = index.ask(
    "What is the tightening torque of the cylinder head bolts?",
    Machine("VH-200", 1000),
    date(2026, 1, 10),
    local_matcher(embedder),
)
answer = verify(answer, folder)  # every citation is looked up on its page

print(answer.status, answer.quantity)
for source in answer.sources:
    print(source.document, source.page, source.quote)
for exclusion in answer.excluded:
    print("not used", exclusion.statement.document, exclusion.reason)
```

Your PDFs have to state their applicability in a way Revlens reads. See
[what the documents must contain](/documents).
