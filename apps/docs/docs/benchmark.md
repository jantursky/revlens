---
title: Benchmark and limits
description: How Revlens compares with plain and filtered vector RAG on synthetic manuals and bulletins, including the cases where it does worse.
sidebar:
  order: 6
---

The documents, machines and maker are invented, and one author wrote them and the systems. A is plain
vector RAG, B adds a date and serial filter, C is Revlens. A and B use the local model qwen3.5:9b and
read 20 chunks.

| suite, machines | system | correct values | abstained | stale | false alarms |
|---|---|---|---|---|---|
| easy, development | A / B / C | 60 / 108 / 108 of 108 | 12 / 12 / 24 of 24 | 44 / 12 / 0 | 4 / 0 / 0 |
| easy, held out | A / B / C | 34 / 53 / 54 of 54 | 6 / 6 / 12 of 12 | 20 / 7 / 0 | 4 / 0 / 0 |
| hard, development | A / B / C | 38 / 106 / 108 of 108 | 12 / 12 / 24 of 24 | 40 / 14 / 0 | 38 / 0 / 0 |
| hard, held out | A / B / C | 19 / 51 / 49 of 54 | 6 / 6 / 12 of 12 | 26 / 9 / 0 | 15 / 0 / 5 |

On the held-out machine of the hard suite, the filtered RAG returns more correct values than Revlens
and raises no false alarm. Revlens gives no out-of-date value there and the filtered RAG gives 9.
The held-out numbers are not a fresh test: a parsing gap was fixed after seeing them.

The method, the other failures and how to run it are in
[`benchmark/README.md`](https://github.com/jantursky/revlens/blob/main/benchmark/README.md).

## Not supported

Scanned PDFs and OCR, languages other than English, login and several users, free-text fact checking
and report export.
