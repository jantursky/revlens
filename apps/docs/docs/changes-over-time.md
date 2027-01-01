---
title: Timeline, change impact and guard
description: Show how an answer changed, list what a new document invalidates, and fail a build when the answer to a critical question changes.
sidebar:
  order: 4
---

All three run the same resolution in different ways.

## How an answer changed

```python
from pathlib import Path

from revlens.features import timeline
from revlens.index import build_index
from revlens.local import FastEmbedder, local_matcher
from revlens.model import Machine

embedder = FastEmbedder()
index = build_index(Path("manuals"), embedder)
question = "What is the tightening torque of the cylinder head bolts?"

for period in timeline(index, question, Machine("VH-200", 1000), local_matcher(embedder)):
    print(period.start, period.answer.status, period.answer.quantity, period.caused_by)
```

## What a new document invalidates

Keep your saved answers, procedure steps and tests in one YAML file:

```yaml
questions:
  - id: head-bolts
    kind: procedure
    question: What is the tightening torque of the cylinder head bolts?
    model: VH-200
    serial: 1000
    date: 2026-01-10
    expect: {status: answered, value: 52, unit: Nm}
```

```sh
revlens index manuals-before/ -o before.json
revlens index manuals-after/ -o after.json
revlens impact checks.yaml --old before.json --new after.json
```

Every entry is resolved again, not only those that cited a changed passage.

## Answer guard

```sh
revlens index manuals/ -o index.json
revlens guard checks.yaml --index index.json --recordings matches.json --record
revlens guard checks.yaml --index index.json --recordings matches.json
```

The last command exits with 1 when an answer differs from the expected one, and 2 when it cannot run,
for example when a recording is missing. It calls no model.

The repository also holds a GitHub Action, `guard-action`, that runs the same command. It has been run
locally through its script, not yet on GitHub. For testing prompts in general,
[promptfoo](https://github.com/promptfoo/promptfoo) is the better tool.
