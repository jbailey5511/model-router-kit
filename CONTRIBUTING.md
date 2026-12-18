# Contributing

This router is deliberately simple. The whole point is that you can read
why it made a decision, so changes that make it more of a black box
probably won't land.

Things that would help:

- More classification signals in `router/core.py`, with a test prompt
  that shows the signal working. Non-English prompts especially, those
  are weak right now.
- Example registries for real provider lineups, under `examples/`.
- A `--registry` flag so you can load models from a JSON file instead of
  editing code.

## Ground rules

No dependencies. Standard library only. If a PR adds a package it needs a
really good reason.

Tests with every change, and keep them offline. The suite mocks the
network, so there's no excuse for a test that needs a key:

```bash
python -m unittest discover -s tests -v
```

No real API keys anywhere in code, tests, or examples. Env var names only.

Small PRs, please. One thing at a time, with a description that says what
changed and why.
