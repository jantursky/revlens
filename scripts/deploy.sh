#!/bin/sh
# Builds demo and docs here and uploads the results to Vercel. A git push deploys nothing.
set -eu
cd "$(dirname "$0")/.."

export SITE_URL="${SITE_URL:-https://revlens.vercel.app}"
export DOCS_URL="${DOCS_URL:-https://revlens-docs.vercel.app}"

./scripts/check.sh
./scripts/build-site.sh
(cd apps/docs && bun install --frozen-lockfile && bun run build)

# The build folders are recreated each time, so each is linked to its project before the upload.
# Without this Vercel would name the projects after the folders.
vercel link --yes --project revlens --cwd apps/web/dist-site
vercel deploy --prod --yes --cwd apps/web/dist-site
vercel link --yes --project revlens-docs --cwd apps/docs/dist
vercel deploy --prod --yes --cwd apps/docs/dist

for url in "$SITE_URL/" "$SITE_URL/llms.txt" "$SITE_URL/robots.txt" "$SITE_URL/sitemap.xml" \
    "$SITE_URL/data/meta.json" "$DOCS_URL/" "$DOCS_URL/llms.txt" "$DOCS_URL/sitemap.xml"; do
    curl -sfo /dev/null "$url" || { echo "not reachable: $url" >&2; exit 1; }
    echo "ok $url"
done
