#!/bin/sh
# Builds demo and docs here and uploads the results to Vercel. A git push deploys nothing.
set -eu
cd "$(dirname "$0")/.."

export SITE_URL="${SITE_URL:-https://revlens-two.vercel.app}"
export DOCS_URL="${DOCS_URL:-https://revlens-docs.vercel.app}"

./scripts/check.sh
./scripts/build-site.sh
(cd apps/docs && bun install --frozen-lockfile && bun run build)

# The project is named on the command line: linking a folder would connect the GitHub repository and
# make every push build on Vercel.
vercel deploy apps/web/dist-site --project revlens --prod --yes
vercel deploy apps/docs/dist --project revlens-docs --create-if-missing --prod --yes

for url in "$SITE_URL/" "$SITE_URL/llms.txt" "$SITE_URL/robots.txt" "$SITE_URL/sitemap.xml" \
    "$SITE_URL/data/meta.json" "$DOCS_URL/" "$DOCS_URL/llms.txt" "$DOCS_URL/sitemap.xml"; do
    curl -sfo /dev/null "$url" || { echo "not reachable: $url" >&2; exit 1; }
    echo "ok $url"
done
