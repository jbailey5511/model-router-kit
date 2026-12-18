# Contributing

Thanks for looking. This is a small, deliberately boring router — the goal
is decisions you can explain, not a clever black box.

## Good first contributions

- New classification signals (with a test prompt that proves them) in
  `router/core.py` — especially non-English prompts.
- Example registries for real provider lineups in `examples/`.
- A `--registry` CLI flag to load models from a JSON file.

## Ground rules

- **Zero dependencies.** Standard library only — a PR that adds a package
  needs a very good reason.
- **Tests with every change.** The suite is fully offline/mocked; keep it
  that way. Run it before pushing:

  ```bash
  python -m unittest discover -s tests -v
  ```

- **No real API keys** in code, tests, or examples — env var names only.
- Small, focused PRs with a clear description beat big rewrites.
