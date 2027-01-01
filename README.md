<p align="center">
  <img src=".github/assets/banner.svg" alt="Revlens: answers from the valid manual revision" width="460">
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

Revlens is a Python library and web app that answers maintenance questions from machine manuals and
service bulletins using only the revision valid for a given machine and date, and shows why. When
that cannot be decided, or sources conflict with no rule, it says so and gives no value.

<picture>
  <source media="(prefers-color-scheme: dark)" srcset=".github/assets/ask-dark.png">
  <img alt="Ask page: machine, serial number and date, the value that is valid, and its source" src=".github/assets/ask-light.png">
</picture>

## Install

```sh
pip install "revlens[local]"
```

## Use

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
print(answer.status, answer.quantity, [s.document for s in answer.sources])
```

The PDFs have to state their applicability in wording Revlens knows. See
[what the documents must contain](https://revlens-docs.vercel.app/documents).

## Run the demo

```sh
docker compose up --build
```

Open <http://127.0.0.1:8000>. It needs no API key: model matches are replayed from recordings and the
page says "Recorded results". To type your own questions, run it with the local models:

```sh
uv sync --all-extras
(cd apps/web && bun install && bun run build)
REVLENS_MODE=live REVLENS_WEB=apps/web/dist uv run python -m revlens_api.serve
```

<picture>
  <source media="(prefers-color-scheme: dark)" srcset=".github/assets/compare-dark.png">
  <img alt="Compare page: two revisions of a manual with changed values marked, and both pages" src=".github/assets/compare-light.png">
</picture>

## How it works

1. `extract.py` reads the header, clauses, table rows and sentences of each PDF, with positions.
2. `linking.py` groups the statements that speak about the same item of a model.
3. `matching.py` finds the item a question asks about with a local embedding model and a reranker.
4. `validity.py` decides which statements count for the machine and date. Plain code, no model.
5. `verify.py` looks up every citation on its page. The web app, the LangGraph node and
   `revlens ask --pdfs FOLDER` withdraw a value whose citation is not there. In your own code,
   call `verify()`. The other commands work from the index alone.

The files are in `packages/revlens/src/revlens/`.

## Benchmark

On synthetic manuals with planted traps, compared with plain vector RAG and vector RAG with a date
and serial filter, Revlens gave no out-of-date and no wrong-machine value. It does not win
everything: on the held-out machine of the harder suite the filtered RAG returned 51 correct values
and Revlens 49. Tables, method and failures are in [benchmark/README.md](benchmark/README.md).

## Limitations

- Tested on synthetic documents only, written by the author of the code. Real manuals are messier.
- Reads one header wording and a few supersession phrases. An override or a withdrawal worded
  without a clause, section or paragraph number is not detected.
- A question about something the documents do not cover can get the value of a similar item. Asked
  for the torque of the wheel nuts, the sample documents answer with the motor mount bolts. A
  gearbox oil change interval gets the general oil change interval. Read the item named with the
  answer.
- Plain numbers only, with `.` for decimals and `,` for thousands. Ranges, tolerances, fractions
  and decimal commas give `undetermined`.
- In a table with several value columns, a row with more than one value is not read.
- Text PDFs in English. No OCR.
- Items are linked by wording and embedding similarity, so an unmarked synonym can stay a separate
  item.
- The web app has no login and no document upload. Use the command line for your own documents.
- The GitHub Action has been run locally through its script, not yet on GitHub.
- Do not use an answer for real work without reading the cited page.

## Similar projects

| Project | What it does | License |
| --- | --- | --- |
| [OddClause](https://github.com/giridhar1103/OddClause) | finds disagreements across documents and highlights the evidence | none stated |
| [Graphiti](https://github.com/getzep/graphiti) | temporal knowledge graph with validity times on facts | Apache-2.0 |
| [temporal-rag](https://github.com/Emmimal/temporal-rag) | validity filtering and time decay after retrieval | MIT |
| [rag-sentinel](https://github.com/nati2126/rag-sentinel) | refuses stale or unsupported answers, flags conflicts | MIT |
| [versionwise-ai](https://github.com/saiganesh-09/versionwise-ai) | answers with the document version in force on a date | none stated |
| [version-aware-rag](https://github.com/shreenathacc22/version-aware-rag) | metadata filter that drops superseded chunks | none stated |
| [promptfoo](https://github.com/promptfoo/promptfoo) | assertions on model output, cache, GitHub Action | MIT |

Date-aware retrieval is not new. A limited search in December 2026 found no open-source tool that
combines validity by date and serial range, abstention on unresolved conflicts and verified
citations. The S1000D standard already models applicability by serial number.

## License

MIT
