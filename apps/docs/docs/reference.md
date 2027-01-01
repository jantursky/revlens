---
title: Reference
description: The Python functions, types, protocols and command line commands of Revlens, the revision-aware RAG library for maintenance manuals.
sidebar:
  order: 5
---

## Python

| Name | What it does |
| --- | --- |
| `revlens.index.build_index(folder, embedder=None)` | reads the PDFs of a folder into an `Index` |
| `Index.ask(question, machine, on, finder)` | `Answer` with `status`, `quantity`, `sources`, `excluded`, `item` |
| `Index.save(path)`, `Index.load(path)` | JSON on disk |
| `Index.without(*ids)` | the index as if those documents did not exist |
| `revlens.verify.verify(answer, folder)` | withdraws a value whose citation is not on its page |
| `revlens.features.timeline`, `impact`, `run_checks` | see [timeline, impact and guard](/changes-over-time) |
| `revlens.review.findings(index, on)` | conflicts, undetermined and outdated values |
| `revlens.review.compare(index, old_id, new_id)` | two documents item by item |
| `revlens.matching.Matcher(embedder, reranker, min_score=...)` | finds the item a question is about |
| `revlens.matching.RecordedMatcher(path, live=None)` | replays recorded matches |
| `revlens.llm.Model`, `OllamaModel`, `RecordedModel` | provider-neutral model interface |
| `revlens.langgraph_adapter.answer_node(index, folder, finder)` | a LangGraph node |

`Embedder`, `Reranker`, `ItemFinder` and `Model` are protocols, so any provider can be plugged in.

## Commands

| Command | What it does |
| --- | --- |
| `revlens index FOLDER -o index.json` | reads the documents |
| `revlens ask "question" --index index.json --model M --serial N [--date D] [--pdfs FOLDER]` | one answer; with `--pdfs`, citations are checked |
| `revlens timeline "question" --index index.json --model M --serial N` | how the answer changed |
| `revlens impact checks.yaml --old a.json --new b.json` | what the new set changes |
| `revlens guard checks.yaml --index index.json` | checks expected answers |
