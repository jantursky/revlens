# Benchmark

The documents, machines and maker are invented. None of it describes real equipment.

```sh
uv run python -m revlens_bench.generate    # writes corpus/
uv run python -m revlens_bench.run easy   # A and B replay benchmark/recordings/
uv run python -m revlens_bench.run easy --record   # asks a local Ollama model for unrecorded prompts
```

The embedding model is downloaded on first use. Results go to `results/`.

Ground truth comes from the specification in `src/revlens_bench/`, not from the rendered PDFs.

## Read the numbers with these limits

- One author wrote the documents, the traps and the systems.
- Both suites are small and their wording is regular, so reading them is far easier than reading real manuals.
- The held-out machine uses the same document structure as the other two.
- One local model, one run.
- Baseline B filters on metadata taken from the specification, which is better than metadata a
  real system would have to extract.
- A and B read the top 20 chunks. With the top 5, B found the needed value for only 57 of 108
  answerable development questions on `hard`, against 108 with the top 20. The setting was chosen
  on those development questions.

## Suites

- `easy`: 27 short documents.
- `hard`: 51 documents with long manuals, sibling models, bulletin chains and synonym wording. It was
  fixed before the Revlens retrieval code was written.

Run one with `uv run python -m revlens_bench.run hard --systems C`.

## Results

A is plain vector RAG, B adds a date and serial filter, C is Revlens. "Abstained" counts the
questions where the right reply was a conflict or "cannot determine".

| suite, machines | system | correct values | abstained | stale | wrong machine | false alarms |
|---|---|---|---|---|---|---|
| easy, development | A | 60 of 108 | 12 of 24 | 44 | 12 | 4 |
| easy, development | B | 108 of 108 | 12 of 24 | 12 | 0 | 0 |
| easy, development | C | 108 of 108 | 24 of 24 | 0 | 0 | 0 |
| easy, held out | A | 34 of 54 | 6 of 12 | 20 | 2 | 4 |
| easy, held out | B | 53 of 54 | 6 of 12 | 7 | 0 | 0 |
| easy, held out | C | 54 of 54 | 12 of 12 | 0 | 0 | 0 |
| hard, development | A | 38 of 108 | 12 of 24 | 40 | 4 | 38 |
| hard, development | B | 106 of 108 | 12 of 24 | 14 | 0 | 0 |
| hard, development | C | 108 of 108 | 24 of 24 | 0 | 0 | 0 |
| hard, held out | A | 19 of 54 | 6 of 12 | 26 | 0 | 15 |
| hard, held out | B | 51 of 54 | 6 of 12 | 9 | 0 | 0 |
| hard, held out | C | 49 of 54 | 12 of 12 | 0 | 0 | 5 |

On the held-out machine of `hard`, B returns more correct values than Revlens (51 against 49) and
raises no false alarms. Revlens gives no out-of-date value there and B gives 9.

Median time per question was 0.04 to 0.07 s for C, which uses no language model, and 3.6 to 14 s
for A and B on a local model. No system costs money to run.

## Where Revlens falls short

Some held-out bulletins say they "take precedence over" a manual clause, which the parser does not
read. In an earlier version Revlens then answered with the old value. On `hard` held out:

| | correct values | abstained | stale | false alarms |
|---|---|---|---|---|
| before | 49 of 54 | 6 of 12 | 11 | 0 |
| after | 49 of 54 | 12 of 12 | 0 | 5 |

Revlens now replies "cannot determine" when a bulletin refers to a clause in wording it does not
recognise. The 5 false alarms are that reply on questions that have an answer. The change was made
after seeing these failures, so the held-out numbers for `hard` are no longer a fresh test. A
bulletin that overrides a value without naming a clause, section or paragraph number would still be
missed.

The same unread wording hurts the other features on `hard`:

| feature | easy | hard |
|---|---|---|
| timelines correct | 72 of 72 | 64 of 72 |
| change impact, precision and recall | 1.0 and 1.0 | 1.0 and 0.95 |
| guard entries failing with no change | 0 of 12 | 2 of 12 |
| planted document removals caught | 9 of 9 | 0 of 9 |

A removal counts as caught only when the failing entries are exactly the expected ones. The two
entries that already fail on `hard` make that impossible, hence 0 of 9.

The parser was written against the development machines' wording, by the same author as the
documents, so none of this is a blind test.
