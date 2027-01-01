# Contributing

You need Python 3.12, [uv](https://docs.astral.sh/uv/), [bun](https://bun.sh) and Docker.

```sh
uv sync --all-extras
./scripts/check.sh
```

`check.sh` runs every check: format, lint, types, tests with a coverage gate, the web tests and the
browser tests. There is no hosted pipeline, so run it before you open a pull request.

- Write the test first and see it fail.
- Synthetic documents only. No real manufacturer names or manuals.
- Never publish a number you did not measure.
- After changing the corpus or the models, run `uv run python -m revlens_api.record`.
