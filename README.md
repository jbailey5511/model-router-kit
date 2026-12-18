# model-router-kit

[![CI](https://github.com/jbailey5511/model-router-kit/actions/workflows/ci.yml/badge.svg)](https://github.com/jbailey5511/model-router-kit/actions/workflows/ci.yml)
A zero-dependency Python prompt router: classify a prompt (coding / math /
writing / research / general), then pick a model from a registry you control,
balancing quality, cost, and latency.

No single model is best at everything, and the best model is rarely the right
choice for a trivial prompt. Routing is how you get frontier quality where it
matters without paying frontier prices (or latency) everywhere.

## Quickstart

```bash
git clone https://github.com/jbailey5511/model-router-kit
cd model-router-kit

python -m router "Debug this Python function that throws a KeyError"
# category=coding confidence=0.83 preference=balanced
# picked: code-specialist (example)
# scores: ...

python -m router "What is the latest research on batteries? Cite sources" --prefer best
python -m router "Say hello" --prefer cheap --json
python examples/example.py
```

## Library use

```python
from router import Router, Model, Category

router = Router()  # example registry
decision = router.route("Solve the equation 3x + 7 = 22", preference="balanced")
print(decision.model.name, decision.classification.category)
print(decision.explain())  # full score breakdown — every decision is auditable

# Bring your own registry: the models you actually have access to.
my_models = [
    Model("my-fast-model", "provider-a",
          {Category.GENERAL: 0.85, Category.CODING: 0.80},
          cost_per_1k_tokens=0.0005, latency_ms=300),
    Model("my-frontier-model", "provider-b",
          {Category.GENERAL: 0.95, Category.CODING: 0.96, Category.MATH: 0.95},
          cost_per_1k_tokens=0.012, latency_ms=900),
]
decision = Router(my_models).route("Refactor this Rust module", preference="best")
```

Preferences: `balanced` (default), `best` (quality only), `cheap`, `fast`.

## Batch routing + cost estimates

Route a file of prompts (one per line) and see what each preference would
cost before you commit to it:

```bash
python -m router --batch examples/prompts.txt --prefer cheap
python -m router --batch examples/prompts.txt --prefer best --json
```

Each decision carries an estimated cost (prompt tokens at ~4 chars/token
plus an assumed output length, `--output-tokens`, at the picked model's
blended rate), and the summary aggregates counts by category/model with the
batch total — so `cheap` vs `best` is a number, not a vibe. In code:
`Router.route_many(prompts)` + `batch_summary(decisions, prompts)`.

## Design notes

- **Transparent classification.** Weighted keyword/signal scoring, not a
  black-box classifier. A code fence or an equation is a strong signal; a
  lone "write" is a weak one. You can read exactly why a prompt landed in a
  category, and tune the weights in `router/core.py`.
- **Explicit tradeoffs.** Model score =
  `w_quality · strength − w_cost · log-cost − w_latency · latency`.
  Cost is log-scaled: a 10× price gap should matter, not dominate.
- **Strengths are inputs, not magic.** Per-category strengths (0–1) come from
  *your* measurements — pair this with an eval harness and feed real scores
  in. The shipped registry is illustrative.
- **Zero dependencies.** Standard library only, Python 3.10+.

## Tests

```bash
python -m unittest discover -s tests -v
```

## License

MIT
