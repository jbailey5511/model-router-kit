"""model-router-kit: classify a prompt, pick the right model."""
from .core import (
    DEFAULT_REGISTRY,
    Category,
    Classification,
    Decision,
    Model,
    Router,
    batch_summary,
    classify,
    estimate_tokens,
)

__all__ = [
    "Category",
    "Classification",
    "Decision",
    "Model",
    "Router",
    "batch_summary",
    "classify",
    "estimate_tokens",
    "DEFAULT_REGISTRY",
]
__version__ = "0.2.0"
