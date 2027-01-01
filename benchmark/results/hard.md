# Benchmark results: hard suite

A and B: model qwen3.5:9b, embeddings BAAI/bge-small-en-v1.5, chunks of 600 characters with 100 overlap, top 20. C: reranker Xenova/ms-marco-MiniLM-L-6-v2, no language model. Measured on arm64 Darwin; A and B use the recorded model time.

## dev

| metric | A | B | C |
|---|---|---|---|
| questions | 132 | 132 | 132 |
| correct_answer | 38 | 106 | 108 |
| correct_abstention | 12 | 12 | 24 |
| stale | 40 | 14 | 0 |
| wrong_machine | 4 | 0 | 0 |
| wrong_value | 0 | 0 | 0 |
| false_alarm | 38 | 0 | 0 |
| invalid | 0 | 0 | 0 |
| expected_abstentions | 24 | 24 | 24 |
| exact_status | 82 | 120 | 132 |
| input_tokens | 564801 | 587308 | 0 |
| output_tokens | 2619 | 2743 | 0 |
| latency_median_s | 14.09 | 13.21 | 0.26 |
| latency_p95_s | 15.26 | 15.19 | 0.63 |

## held_out

| metric | A | B | C |
|---|---|---|---|
| questions | 66 | 66 | 66 |
| correct_answer | 19 | 51 | 49 |
| correct_abstention | 6 | 6 | 12 |
| stale | 26 | 9 | 0 |
| wrong_machine | 0 | 0 | 0 |
| wrong_value | 0 | 0 | 0 |
| false_alarm | 15 | 0 | 5 |
| invalid | 0 | 0 | 0 |
| expected_abstentions | 12 | 12 | 12 |
| exact_status | 45 | 60 | 58 |
| input_tokens | 269958 | 285020 | 0 |
| output_tokens | 1309 | 1351 | 0 |
| latency_median_s | 11.36 | 13.6 | 0.31 |
| latency_p95_s | 12.9 | 16.28 | 0.64 |

## Revlens features

```json
{
 "timeline": {
  "timelines": 72,
  "correct": 64,
  "correct_with_causing_documents": 64
 },
 "impact": {
  "expected": 60,
  "reported": 57,
  "precision": 1.0,
  "recall": 0.95
 },
 "guard": {
  "checks": 12,
  "failed_on_unchanged": 2,
  "planted_changes": 9,
  "planted_caught": 0
 }
}
```

Money cost: none, everything runs locally.

A: Plain vector RAG
B: Vector RAG with date and serial filter
C: Revlens

Every failure is listed in `hard.json`.
