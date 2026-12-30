"""Prompt classification and model selection.

The router is deliberately boring: transparent keyword/signal scoring for
classification, then an explicit quality/cost/latency tradeoff for picking a
model from a registry you control. No ML model, no dependencies, and every
decision can be explained with ``Router.explain``.
"""
from __future__ import annotations

import math
import re
from dataclasses import dataclass, field
from enum import Enum


class Category(str, Enum):
    CODING = "coding"
    MATH = "math"
    WRITING = "writing"
    RESEARCH = "research"
    GENERAL = "general"


# Signal patterns per category: (regex, weight). Weights are hand-tuned so a
# single strong signal (a code fence, an equation) beats several weak ones.
_SIGNALS: dict[Category, list[tuple[str, float]]] = {
    Category.CODING: [
        (r"```", 3.0),
        (r"\b(debug|refactor|stack ?trace|compile|runtime error|syntax error)\b", 2.5),
        (r"\b(function|class|variable|loop|array|dictionary|api endpoint|regex)\b", 1.5),
        (r"\b(python|javascript|typescript|rust|golang|java|c\+\+|sql|html|css)\b", 1.5),
        (r"\b(write|fix|implement|build) (a |an |the )?(script|program|app|function|code)\b", 2.5),
        (r"\b(bug|error|exception|traceback)\b", 1.0),
    ],
    Category.MATH: [
        (r"\d+\s*[+\-*/^=]\s*\d+", 2.5),
        (r"\b(solve|equation|integral|derivative|probability|theorem|proof)\b", 2.5),
        (r"\b(calculate|compute|how many|how much|percent|ratio|average)\b", 1.0),
        (r"\b(algebra|geometry|calculus|statistics|trigonometry)\b", 2.0),
        (r"[∑∫√π≤≥≠]", 2.0),
    ],
    Category.WRITING: [
        (r"\b(essay|poem|story|letter|email|blog post|cover letter|resume)\b", 2.5),
        (r"\b(write|draft|rewrite|proofread|edit|rephrase)\b", 1.0),
        (r"\b(tone|voice|paragraph|headline|tagline|slogan)\b", 1.5),
        (r"\b(make (it|this) (sound|more)|sound more (formal|casual|professional))\b", 2.0),
    ],
    Category.RESEARCH: [
        (r"\b(latest|recent|news|today|current(ly)?|this (week|month|year))\b", 2.0),
        (r"\b(research|sources?|citations?|evidence|studies|paper)\b", 2.0),
        (r"\b(compare|versus|vs\.?|pros and cons|which is better)\b", 1.5),
        (r"\b(who|when|where) (is|was|did|does)\b", 0.75),
        (r"\b(explain|why does|how does|what causes)\b", 0.75),
    ],
}

_COMPILED = {
    cat: [(re.compile(pat, re.IGNORECASE), w) for pat, w in pats]
    for cat, pats in _SIGNALS.items()
}


@dataclass(frozen=True)
class Classification:
    category: Category
    confidence: float  # 0..1, share of total signal mass
    scores: dict[Category, float]


def classify(prompt: str) -> Classification:
    """Classify a prompt into a task category using weighted signals."""
    if not prompt or not prompt.strip():
        return Classification(Category.GENERAL, 0.0, {c: 0.0 for c in Category})
    scores: dict[Category, float] = {}
    for cat, patterns in _COMPILED.items():
        scores[cat] = sum(w for pat, w in patterns if pat.search(prompt))
    scores[Category.GENERAL] = 0.5  # prior: general is the fallback
    best = max(scores, key=lambda c: scores[c])
    total = sum(scores.values())
    signal_total = total - scores[Category.GENERAL]
    # The general prior is a fallback, not evidence. A prompt with no
    # signal at all ("hello there") used to report confidence 1.0
    # because the prior was the only score, while an empty prompt
    # reported 0.0. Both mean the same thing: nothing fired.
    confidence = scores[best] / total if signal_total else 0.0
    return Classification(best, round(confidence, 3), scores)


@dataclass(frozen=True)
class Model:
    """A routable model. Strengths are 0..1 per category."""

    name: str
    provider: str
    strengths: dict[Category, float]
    cost_per_1k_tokens: float  # blended, USD
    latency_ms: float  # typical time to first token
    context_tokens: int = 128_000

    def __post_init__(self) -> None:
        if not self.name.strip() or not self.provider.strip():
            raise ValueError("model name and provider must not be empty")
        for category, value in self.strengths.items():
            if not 0.0 <= value <= 1.0:
                raise ValueError(
                    f"strength for {category.value} must be between 0 and 1, "
                    f"got {value}")
        if self.cost_per_1k_tokens < 0:
            raise ValueError("cost_per_1k_tokens must not be negative")
        if self.latency_ms < 0:
            raise ValueError("latency_ms must not be negative")
        if self.context_tokens <= 0:
            raise ValueError("context_tokens must be positive")

    def strength(self, category: Category) -> float:
        return self.strengths.get(category, self.strengths.get(Category.GENERAL, 0.5))


# Example registry. Replace with the models you actually have access to.
# names here are illustrative, the numbers are what drive routing.
DEFAULT_REGISTRY: list[Model] = [
    Model(
        "frontier-general", "example",
        {Category.CODING: 0.95, Category.MATH: 0.95, Category.WRITING: 0.93,
         Category.RESEARCH: 0.92, Category.GENERAL: 0.94},
        cost_per_1k_tokens=0.015, latency_ms=900,
    ),
    Model(
        "fast-general", "example",
        {Category.CODING: 0.78, Category.MATH: 0.75, Category.WRITING: 0.82,
         Category.RESEARCH: 0.80, Category.GENERAL: 0.84},
        cost_per_1k_tokens=0.0006, latency_ms=250,
    ),
    Model(
        "code-specialist", "example",
        {Category.CODING: 0.97, Category.MATH: 0.80, Category.WRITING: 0.70,
         Category.RESEARCH: 0.72, Category.GENERAL: 0.75},
        cost_per_1k_tokens=0.004, latency_ms=600,
    ),
    Model(
        "research-with-search", "example",
        {Category.CODING: 0.65, Category.MATH: 0.68, Category.WRITING: 0.75,
         Category.RESEARCH: 0.96, Category.GENERAL: 0.80},
        cost_per_1k_tokens=0.002, latency_ms=1400,
    ),
]

_PREFERENCES = {
    # preference -> (quality weight, cost weight, latency weight)
    "balanced": (1.0, 0.25, 0.15),
    "best": (1.0, 0.0, 0.0),
    "cheap": (0.7, 0.6, 0.1),
    "fast": (0.7, 0.1, 0.6),
}


def _check_output_tokens(output_tokens: int) -> int:
    if isinstance(output_tokens, bool) or not isinstance(output_tokens, int):
        raise ValueError("output_tokens must be a whole number")
    if output_tokens < 0:
        raise ValueError("output_tokens must not be negative")
    return output_tokens


@dataclass
class Decision:
    model: Model
    classification: Classification
    preference: str
    scores: dict[str, float] = field(default_factory=dict)
    fallbacks: list[str] = field(default_factory=list)

    def estimated_cost_usd(self, prompt: str, output_tokens: int = 500) -> float:
        """Rough cost of one routed call: estimated prompt tokens plus an
        assumed output length, at the picked model's blended rate."""
        tokens = estimate_tokens(prompt) + _check_output_tokens(output_tokens)
        return round(tokens / 1000 * self.model.cost_per_1k_tokens, 6)

    def to_dict(self, prompt: str, output_tokens: int = 500) -> dict:
        _check_output_tokens(output_tokens)
        return {
            "prompt": prompt,
            "model": self.model.name,
            "provider": self.model.provider,
            "category": self.classification.category.value,
            "confidence": self.classification.confidence,
            "preference": self.preference,
            "estimated_tokens": estimate_tokens(prompt) + output_tokens,
            # The window has to hold the answer too, not just the prompt.
            "fits_context": estimate_tokens(prompt) + output_tokens
            <= self.model.context_tokens,
            "estimated_cost_usd": self.estimated_cost_usd(prompt, output_tokens),
            "scores": {k: round(v, 4) for k, v in self.scores.items()},
            "fallbacks": list(self.fallbacks),
        }

    def explain(self) -> str:
        c = self.classification
        lines = [
            f"category={c.category.value} confidence={c.confidence:.2f} "
            f"preference={self.preference}",
            f"picked: {self.model.name} ({self.model.provider})",
            "fallbacks: " + (", ".join(self.fallbacks) or "none"),
            "scores: " + ", ".join(
                f"{name}={score:.3f}"
                for name, score in sorted(self.scores.items(), key=lambda kv: -kv[1])
            ),
        ]
        return "\n".join(lines)


class Router:
    def __init__(self, registry: list[Model] | None = None):
        self.registry = list(DEFAULT_REGISTRY) if registry is None else list(registry)
        if not self.registry:
            raise ValueError("registry must contain at least one model")
        names = [m.name for m in self.registry]
        duplicates = sorted({n for n in names if names.count(n) > 1})
        if duplicates:
            # Scores are keyed by name, so duplicates would silently
            # overwrite each other and route to the wrong model.
            raise ValueError(f"duplicate model names in registry: {duplicates}")

    def route(self, prompt: str, preference: str = "balanced",
              output_tokens: int = 500) -> Decision:
        if preference not in _PREFERENCES:
            raise ValueError(
                f"unknown preference {preference!r}; choose from {sorted(_PREFERENCES)}"
            )
        wq, wc, wl = _PREFERENCES[preference]
        cls = classify(prompt)
        # A model that cannot hold the prompt plus the expected answer
        # is not a candidate, however good its score looks. A window
        # that fits the prompt exactly leaves no room to reply. If
        # nothing fits, keep the whole registry and let the caller see
        # the overflow in the decision.
        needed = estimate_tokens(prompt) + _check_output_tokens(output_tokens)
        fits = [m for m in self.registry if m.context_tokens >= needed]
        candidates = fits if fits else self.registry
        max_cost = max(m.cost_per_1k_tokens for m in self.registry) or 1.0
        max_lat = max(m.latency_ms for m in self.registry) or 1.0
        scores: dict[str, float] = {}
        for m in candidates:
            # log-scale cost: a 10x price gap should matter, not dominate.
            cost_norm = math.log1p(m.cost_per_1k_tokens / max_cost * 9) / math.log(10)
            lat_norm = m.latency_ms / max_lat
            scores[m.name] = (
                wq * m.strength(cls.category) - wc * cost_norm - wl * lat_norm
            )
        ranked = sorted(candidates, key=lambda m: scores[m.name], reverse=True)
        return Decision(ranked[0], cls, preference, scores,
                        fallbacks=[m.name for m in ranked[1:]])

    def route_many(self, prompts: list[str],
                   preference: str = "balanced",
                   output_tokens: int = 500) -> list[Decision]:
        """Route a batch of prompts with one preference. Pair with
        batch_summary() to compare what each preference would cost."""
        return [self.route(p, preference, output_tokens) for p in prompts]


def estimate_tokens(text: str) -> int:
    """Cheap token estimate (~4 chars/token for English). Good enough for
    routing cost comparisons; not a tokenizer."""
    return max(1, math.ceil(len(text) / 4))


def batch_summary(decisions: list[Decision], prompts: list[str],
                  output_tokens: int = 500) -> dict:
    """Aggregate a batch of routing decisions: counts by category/model and
    total estimated cost, which is the number you compare preferences with."""
    _check_output_tokens(output_tokens)
    if len(decisions) != len(prompts):
        raise ValueError(
            f"decisions ({len(decisions)}) and prompts ({len(prompts)}) "
            "must be the same length")
    by_category: dict[str, int] = {}
    by_model: dict[str, int] = {}
    total_cost = 0.0
    for decision, prompt in zip(decisions, prompts):
        by_category[decision.classification.category.value] = \
            by_category.get(decision.classification.category.value, 0) + 1
        by_model[decision.model.name] = by_model.get(decision.model.name, 0) + 1
        total_cost += decision.estimated_cost_usd(prompt, output_tokens)
    return {
        "prompts": len(prompts),
        "by_category": dict(sorted(by_category.items())),
        "by_model": dict(sorted(by_model.items())),
        "estimated_total_cost_usd": round(total_cost, 6),
        "assumed_output_tokens_per_prompt": output_tokens,
    }
