# Revlens: plan

RAG Revision Check. Revlens answers maintenance questions from machine manuals and service bulletins
using only the revision valid for a given machine and date, and shows why.

The plan written before any code. The name and similar projects were checked on 2026-12-31.
Later changes: the suites ended up at 27 and 51 documents with 198 questions each, and the index is
stored as a JSON file, with PostgreSQL holding review decisions and label vectors.

## 1. Name

| Where | `revlens` |
| --- | --- |
| PyPI | free (404), also `rev-lens` |
| npm | free (404), also `rev-lens` |
| GitHub `jantursky/revlens` | free |
| GitHub search | many small repos with the name, none found about document revisions for RAG |
| Domains | `revlens.com`, `.io`, `.ai`, `.dev` all resolve, so assume taken |

A free name is not reserved until published. Other products use "Revlens" (a car scanner app, a car
game, a video review tool). No trademark search was done.

## 2. Similar projects

Licenses and stars from the GitHub API. "none" means GitHub reports no license, so the code may not
be reused.

| Project | What it does | License | Stars |
| --- | --- | --- | --- |
| [OddClause](https://github.com/giridhar1103/OddClause) | Finds disagreements across documents, highlights evidence on PDF pages, decide and undo | none | 0 |
| [Graphiti](https://github.com/getzep/graphiti) | Temporal knowledge graph with `valid_at` / `invalid_at` on facts | Apache-2.0 | 34k |
| [temporal-rag](https://github.com/Emmimal/temporal-rag) | Validity filtering and time decay after retrieval | MIT | 53 |
| [rag-sentinel](https://github.com/nati2126/rag-sentinel) | Refuses stale or unsupported answers, flags conflicts | MIT | 1 |
| [versionwise-ai](https://github.com/saiganesh-09/versionwise-ai) | Answers with the document version in force on a date | none | 0 |
| [version-aware-rag](https://github.com/shreenathacc22/version-aware-rag) | Metadata filter that drops superseded chunks | none | 0 |
| [promptfoo](https://github.com/promptfoo/promptfoo) | Assertions on LLM output, cache, GitHub Action | MIT | 29k |
| [DeepEval](https://github.com/confident-ai/deepeval) | pytest-style LLM evaluation | Apache-2.0 | 21k |
| [Ragas](https://github.com/vibrantlabsai/ragas) | RAG metrics | Apache-2.0 | 17k |

Research: [VersionRAG](https://arxiv.org/pdf/2510.08109) (version-aware retrieval). The S1000D
standard already models applicability by serial number for technical publications.

Date-aware retrieval is not new, and Revlens must not claim it is. In this search I did not find one
open-source tool that combines date and serial-range validity, abstention on unresolved conflicts and
verified citations. The search was limited, so the README will word it that way. OddClause's product
page renders in the browser and was not readable; only its repository was reviewed. We take ideas
only, no code, design, text or sample data.

### Do existing tools already do the three features?

| Feature | What exists | Verdict |
| --- | --- | --- |
| Time travel | As-of-date queries (Graphiti, versionwise-ai) | The query exists. A date slider that names the document behind each change was not found |
| Change impact | Cache invalidation by source hash, as a pattern | No tool found that lists invalidated answers, procedures and tests with evidence |
| Answer guard | promptfoo: assertions, cache, GitHub Action, CI exit code | Largely covered. Ours adds the machine and date matrix, the validity explanation in the failure, and a replay that never calls a model |

Answer guard stays small for this reason: a YAML file, one command, a thin Action. The README will
say that promptfoo is the better choice for general prompt testing.

## 3. Core design

One pure function carries the product:

```
resolve(question, machine, date, corpus) -> Answer
```

`machine` is model plus serial number. `corpus` is a named snapshot of the documents.

- A **statement** has: parameter it speaks about, value with unit, model and serial range,
  effective from/to, explicit supersedes links, document, revision, page and position.
- An **answer** is `answered`, `conflict`, `undetermined` or `not_found`. Only `answered` gives a value.
- Precedence comes only from what a document states. A newer date or a narrower serial range does not
  win by itself. Without a rule the result is `conflict`.
- Missing effectivity data gives `undetermined`, never a guess.
- Extraction and resolution are deterministic code. A model is used for retrieval, reranking and
  wording, and for extraction only where rules fail (each such statement is marked).
- Every citation is checked against the parsed page text before an answer is returned.

The three features are this function run in different ways:

| Feature | How |
| --- | --- |
| Time travel | resolve at each date where some statement starts or ends; show the intervals |
| Change impact | resolve every saved item on the old and new snapshot; diff |
| Answer guard | resolve each entry; compare with the expected value |

Change impact re-resolves all saved items and does not only follow their old citations. A new
bulletin can change an answer without touching any statement that answer cited.

## 4. Scope

Library (`packages/revlens`): PDF parsing with positions (pdfplumber, MIT), clause and table-row
splitting, unit handling (Pint), revision linking, filtered retrieval, rerank, cited answers, citation
check, provider-neutral model interface, LangGraph adapter. Storage has two implementations:
in memory (tests, Answer guard) and PostgreSQL with pgvector (app).

PyMuPDF is excluded because it is AGPL or commercial.

Web (`apps/web`): Ask, Compare, Findings, Timeline, Pipeline, as described in the brief. Plus
`apps/docs`.

Not in the first version: scanned PDFs and OCR, languages other than English, login and multiple
users, free-text fact checking, report export.

## 5. Benchmark

Synthetic only, generated from a seeded specification with invented makers and machines. Ground truth
comes from that specification, never from Revlens output. Target size: 3 machine models, about 20
documents, about 150 questions, split into a development set and a held-out set.

Traps: superseded torque, interval and pressure; serial-range exceptions; unit changes; values in
tables; unresolved conflicts; missing effectivity; questions with no answer.

| System | Purpose |
| --- | --- |
| A. Plain vector RAG | the requested baseline |
| B. Vector RAG + date and serial metadata filter | added: without it the comparison is too easy |
| C. Revlens | |

| Metric | Meaning |
| --- | --- |
| Stale answer | value from a revision not in force on that date |
| Wrong-machine answer | value that applies to another model or serial |
| Correct abstention | said conflict, undetermined or not found when that is the truth |
| False alarm | abstained or reported a conflict when a single answer exists |
| Cost | tokens, and money only if a paid model was really run |
| Latency | median and p95 on named hardware |

Failures are published with the question, expected and actual answer. Main limit: the same author
writes the corpus, the traps and the system. The held-out set reduces this and does not remove it.

## 6. Phases

Each phase stops for review. All code is written test-first.

| Phase | Content | New features here | Shown at the end |
| --- | --- | --- | --- |
| 1 | Repo scaffold, corpus generator, benchmark runner, baselines A and B | Ground truth includes the change dates, before/after document pairs and a guard file, so all three features are measurable | Baseline numbers and failures |
| 2 | Parsing, validity model, retrieval, `resolve`, citations | **Time travel**, **Change impact** and **Answer guard** in the library and CLI | A, B, C table; feature tests |
| 3 | API, web, Docker Compose, recorded mode | Date slider on Ask; impact list after adding a document; guard GitHub Action | Running demo, Playwright results, screenshots |
| 4 | Docs site, README, hosted demo plan, demo script, logo and banner | Docs pages for the three features | Local build; deploy only after approval |

### Proof for each added feature

| Feature | Test or benchmark that must pass |
| --- | --- |
| Time travel | For every corpus question, the intervals and the causing documents equal the ground truth |
| Change impact | For each before/after pair, the invalidated list equals the ground truth; report precision and recall |
| Answer guard | Exit code 0 on unchanged corpus; non-zero with the right entry and evidence on a planted change; a missing recording fails; runs with network blocked |

## 7. Demo, hosting and recorded mode

- Local: `docker compose up` starts database, API and web with sample data. No API key needed.
- Recorded mode replays stored model results, keyed by a hash of model and prompt, and is labelled
  "Recorded" on screen. A question without a recording says so.
- Hosted (Vercel, two projects: demo and docs): the demo is static and serves results computed
  beforehand. Visitors pick from the sample questions, machines and dates; they cannot type new
  questions. No backend, database or key online. Nothing is deployed without approval, and Git
  pushes will not trigger deploys.

## 8. Design

Based on the chosen reference style: warm near-black on off-white, pill buttons, 16 px cards, 1 px inset
ring and no drop shadows, weights 400 and 500.

- The source font (GT America) is commercial; use Inter (OFL).
- The source has no dark mode and no status colors. Both will be derived. Findings need severity, so
  muted status colors are added, always with an icon and text.
- Logo colors come from Python (`#3776ab`, `#ffd43b`); the mark is picked from several options.

## 9. Decisions

Blume for the docs. No hosted pipeline in this repository; the guard Action ships as a product file and
all checks run locally. A local model for the baselines. MIT, version 1.0.0.
