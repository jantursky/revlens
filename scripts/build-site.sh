#!/bin/sh
# Builds the hosted demo: the web app plus every answer as a file. No backend, database or key.
set -eu
cd "$(dirname "$0")/.."

SITE_URL="${SITE_URL:-https://revlens-two.vercel.app}"
DOCS_URL="${DOCS_URL:-https://revlens-docs.vercel.app}"

(cd apps/web && bun install --frozen-lockfile && VITE_STATIC=1 SITE_URL="$SITE_URL" bunx vite build --outDir dist-site)
uv run python -m revlens_api.export apps/web/dist-site --site "$SITE_URL" --docs "$DOCS_URL"
