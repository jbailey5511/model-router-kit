# model-router-kit

[![CI](https://github.com/jbailey5511/model-router-kit/actions/workflows/ci.yml/badge.svg)](https://github.com/jbailey5511/model-router-kit/actions/workflows/ci.yml)

Small Python prompt router. No dependencies.

It classifies a prompt (coding, math, writing, research, or general),
then picks a model from a registry you define. The pick weighs quality
against cost and latency, depending on the preference you pass in.

Why bother? The best model is overkill for "say hello", and the cheap
model is the wrong call for a hard debugging question. Routing gets you
both without thinking about it per message.

## Quickstart

```bash
git clone https://github.com/jbailey5511/model-router-kit
cd model-router-kit

python -m router "Debug this Python function that throws a KeyError"
# category=coding confidence=0.83 preference=balanced
# picked: code-specialist (example)
# fallbacks: frontier-general, fast-general, research-with-search
# scores: ...

python -m router "What is the latest research on batteries? Cite sources" --prefer best
python -m router "Say hello" --prefer cheap --json
python examples/example.py
```

## Using it as a library

```python
from router import Router, Model, Category

router = Router()  # example registry
decision = router.route("Solve the equation 3x + 7 = 22", preference="balanced")
print(decision.model.name, decision.classification.category)
print(decision.explain())  # shows the score breakdown

# Your own registry, with the models you actually have access to:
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

Models whose context window cannot hold the prompt plus the expected
answer (500 output tokens by default, set with `output_tokens`) are
skipped, no matter how well they score. A window that fits the prompt
exactly leaves no room to reply. If the prompt and answer are longer
than every window in the registry, the router still picks the best scoring
model and `fits_context` in the JSON output says false, so you can
decide what to do about it.

Preferences are `balanced` (the default), `best`, `cheap`, and `fast`.
`best` only cares about quality. The others trade some of it away.

## Batch routing and cost estimates

Point it at a file with one prompt per line:

```bash
python -m router --batch examples/prompts.txt --prefer cheap
python -m router --batch examples/prompts.txt --prefer best --json
```

Every decision includes a rough cost estimate. Prompt tokens are guessed
at about 4 characters per token, output length is assumed
(`--output-tokens`, default 500), and the total uses the picked model's
rate. The summary at the end counts prompts by category and by model, so
you can compare what `cheap` and `best` would actually cost on your own
traffic before choosing.

In code that's `Router.route_many(prompts)` plus
`batch_summary(decisions, prompts)`.

## How it works

Classification is weighted keyword scoring. Not an ML model. A code fence
or an equation counts for a lot, a lone "write" counts for a little. The
weights are in `router/core.py` and they're easy to tune. If a prompt
lands in the wrong category you can read the scores and see why.

Model scoring is `w_quality * strength - w_cost * log(cost) - w_latency *
latency`. Cost is log-scaled on purpose. A model that costs 10x more
should have to justify it, but price alone shouldn't win every time.

The per-category strengths (0 to 1) are inputs, not something the router
invents. Ideally they come from your own evals. The registry that ships
with it is just an example.

Python 3.10+, standard library only.

## Tests

```bash
python -m unittest discover -s tests -v
```

## License

MIT
