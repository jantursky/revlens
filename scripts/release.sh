#!/bin/sh
# Publishes the library to PyPI, tags and creates the GitHub release. Asks nothing: run it on purpose.
set -eu
cd "$(dirname "$0")/.."

VERSION=$(uv version --package revlens --short)
[ "$(git branch --show-current)" = main ] || { echo "release from main only" >&2; exit 1; }
[ -z "$(git status --porcelain)" ] || { echo "the working tree is not clean" >&2; exit 1; }
grep -q "^## \[$VERSION\]" CHANGELOG.md || { echo "CHANGELOG has no section for $VERSION" >&2; exit 1; }
[ -n "${UV_PUBLISH_TOKEN:-}" ] || { echo "set UV_PUBLISH_TOKEN to a PyPI token" >&2; exit 1; }

./scripts/check.sh

rm -rf dist
uv build --package revlens
# The built package must work on its own, outside the workspace.
uv run --isolated --no-project --with dist/*.whl revlens --help >/dev/null

if ! curl -sfo /dev/null "https://pypi.org/pypi/revlens/$VERSION/json"; then
    uv publish dist/*
fi

[ "$(git tag --points-at HEAD "v$VERSION")" ] || git tag "v$VERSION"
git push origin main "v$VERSION"
awk "/^## \[$VERSION\]/{found=1;next} /^## \[/{found=0} found" CHANGELOG.md |
    gh release create "v$VERSION" --title "v$VERSION" --notes-file -
