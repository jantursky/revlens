#!/bin/sh
# Every check this repository has, run locally. There is no hosted pipeline. Needs uv, bun and Docker.
set -eu
cd "$(dirname "$0")/.."

DB_NAME=revlens-check-db
DB_PORT=55432

uv sync --frozen --all-extras
uv run ruff format --check .
uv run ruff check .
uv run mypy

# A throwaway database for the storage tests, removed however the script ends.
docker run -d --rm --name "$DB_NAME" -e POSTGRES_HOST_AUTH_METHOD=trust -p "127.0.0.1:$DB_PORT:5432" \
    pgvector/pgvector:pg18 >/dev/null
trap 'docker stop "$DB_NAME" >/dev/null' EXIT
until docker exec "$DB_NAME" pg_isready -q -h 127.0.0.1 -U postgres; do sleep 1; done

REVLENS_TEST_DATABASE_URL="postgresql://postgres@127.0.0.1:$DB_PORT/postgres" \
    uv run pytest --cov --cov-report=term-missing

# The built package must install and run on its own, outside the workspace.
PACKED=$(mktemp -d)
uv build --quiet --package revlens --out-dir "$PACKED"
uv run --isolated --no-project --with "$PACKED"/*.whl revlens --help >/dev/null

(cd apps/docs && bun install --frozen-lockfile && bun run build >/dev/null && bunx blume validate)

cd apps/web
bun install --frozen-lockfile
bunx vitest run
bunx playwright test
# The hosted demo, which serves files instead of the API.
E2E_STATIC=1 bunx playwright test --project=chromium
