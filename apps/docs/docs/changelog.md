---
title: Changelog
description: What changed in each version of Revlens, the Python library for revision-aware answers from machine manuals and service bulletins.
sidebar:
  order: 7
---

## 1.0.1

- Fixed confident wrong values on documents worded differently from the samples. Ranges, tolerances
  and decimal commas are no longer read as their last digits, a bulletin that withdraws a value or
  uses an unsupported unit blocks the old one, each section of a bulletin keeps its own clause, and
  extra header lines and table columns are no longer dropped. Such cases give `undetermined`.
- A bulletin that names one manual revision no longer overrides a newer one.
- Values in the same unit must now be equal.
- Questions that name another model or serial number get `not_found`.
- `revlens ask` shows the matched item and checks citations with `--pdfs`.
- PDF files with an upper case extension are read. PDFs in subfolders are reported.
- The web app follows a link opened in the same tab.
- Guard files and index files are validated more strictly.
- Index files from 1.0.0 must be built again.

## 1.0.0

- Reads manuals and bulletins from PDF, with positions, clauses and table rows.
- Answers for a machine and date, or reports a conflict, that it cannot decide, or that nothing states it.
- Verified citations, timeline, change impact, answer guard, findings and comparison.
- Command line, LangGraph node, web app and GitHub Action.
