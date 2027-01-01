# Benchmark results: easy suite

A and B: model qwen3.5:9b, embeddings BAAI/bge-small-en-v1.5, chunks of 600 characters with 100 overlap, top 20. C: reranker Xenova/ms-marco-MiniLM-L-6-v2, no language model. Measured on arm64 Darwin; A and B use the recorded model time.

## dev

| metric | A | B | C |
|---|---|---|---|
| questions | 132 | 132 | 132 |
| correct_answer | 60 | 108 | 108 |
| correct_abstention | 12 | 12 | 24 |
| stale | 44 | 12 | 0 |
| wrong_machine | 12 | 0 | 0 |
| wrong_value | 0 | 0 | 0 |
| false_alarm | 4 | 0 | 0 |
| invalid | 0 | 0 | 0 |
| expected_abstentions | 24 | 24 | 24 |
| exact_status | 116 | 120 | 132 |
| input_tokens | 540116 | 147677 | 0 |
| output_tokens | 2753 | 2898 | 0 |
| latency_median_s | 10.99 | 3.9 | 0.04 |
| latency_p95_s | 13.29 | 7.13 | 0.08 |

## held_out

| metric | A | B | C |
|---|---|---|---|
| questions | 66 | 66 | 66 |
| correct_answer | 34 | 53 | 54 |
| correct_abstention | 6 | 6 | 12 |
| stale | 20 | 7 | 0 |
| wrong_machine | 2 | 0 | 0 |
| wrong_value | 0 | 0 | 0 |
| false_alarm | 4 | 0 | 0 |
| invalid | 0 | 0 | 0 |
| expected_abstentions | 12 | 12 | 12 |
| exact_status | 56 | 60 | 66 |
| input_tokens | 266205 | 71922 | 0 |
| output_tokens | 1354 | 1437 | 0 |
| latency_median_s | 11.06 | 3.73 | 0.04 |
| latency_p95_s | 12.31 | 7.66 | 0.07 |

## Revlens features

```json
{
 "timeline": {
  "timelines": 72,
  "correct": 72,
  "correct_with_causing_documents": 72
 },
 "impact": {
  "expected": 60,
  "reported": 60,
  "precision": 1.0,
  "recall": 1.0
 },
 "guard": {
  "checks": 12,
  "failed_on_unchanged": 0,
  "planted_changes": 9,
  "planted_caught": 9
 }
}
```

Money cost: none, everything runs locally.

A: Plain vector RAG
B: Vector RAG with date and serial filter
C: Revlens

Every failure is listed in `easy.json`.
