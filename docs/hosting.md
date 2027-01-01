# Hosted demo plan

Two Vercel projects, both static. Nothing runs on a server and there is no database or key online.

| Project | Source | Address (to confirm) |
| --- | --- | --- |
| revlens | `apps/web/dist-site`, made by `scripts/build-site.sh` | https://revlens-two.vercel.app |
| revlens-docs | `apps/docs/dist` | https://revlens-docs.vercel.app |

The demo answers only the sample questions. Every answer is computed beforehand, one per serial range
and per day on which a document is issued or takes effect, and a test compares them with the API.
Review decisions stay in the visitor's browser.

Order of the first release, each step after a yes:

1. Create the GitHub repository `jantursky/revlens` and push.
2. Publish `revlens` 1.0.0 to PyPI (`scripts/release.sh`).
3. Create the two Vercel projects without git deploys, then `scripts/deploy.sh`.
4. If an address differs from the table, set `SITE_URL` and `DOCS_URL`, and update the READMEs.
5. Search Console and Bing Webmaster Tools, GitHub description and topics.

Cost: the free Vercel tier is expected to be enough for static files of a few megabytes. Its terms
limit it to non-commercial use.
