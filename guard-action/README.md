# Revlens answer guard

A step that fails when a critical question gets a different answer than the one you wrote down. It
replays recorded matches, so it calls no model and needs no key.

```yaml
- uses: actions/checkout@v7
- uses: jantursky/revlens/guard-action@v1.0.1
  with:
    checks: guard.yaml
    index: index.json
    recordings: matches.json
```

Make the three files on your machine:

```sh
revlens index manuals/ -o index.json
revlens guard guard.yaml --index index.json --recordings matches.json --record
```

After the documents change, run both commands again and commit the result. The step then shows which
answers differ, with the sources of the new ones.

The action has been run locally through its script, not yet on GitHub. For testing prompts in
general, [promptfoo](https://github.com/promptfoo/promptfoo) is the better tool.
