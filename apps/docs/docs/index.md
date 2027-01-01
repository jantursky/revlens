---
title: Revlens
description: A Python library that answers maintenance questions from machine manuals using only the revision valid for a given machine and date.
seo:
  title: "Revision-aware RAG for maintenance manuals"
sidebar:
  order: 1
---

Revlens is a Python library that answers maintenance questions from machine manuals and service
bulletins using only the revision valid for a given machine and date, and shows why.

The same question can have different correct answers. A press built before serial 4000 may keep the
old torque while a newer one needs the new value, and both change again when a bulletin takes effect.

A question is its text, a machine (model and serial number) and a date. The reply has one of four
statuses:

| Status | Meaning | Value given |
| --- | --- | --- |
| `answered` | one value is valid | yes |
| `conflict` | sources disagree and none says it wins | no |
| `undetermined` | a document may apply, but that cannot be decided | no |
| `not_found` | no document states it | no |

A newer date or a narrower serial range never wins on its own. Only what a document states about
another one does.

Extraction and validity are ordinary code. A local embedding model and a reranker match a question to
the item it asks about. No language model is called.

Start with [getting started](/getting-started) or the [reference](/reference). Changes are
listed in the [changelog](/changelog).

Revlens is an early project tested on synthetic documents only. Read [the benchmark](/benchmark)
before you rely on it.
