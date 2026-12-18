"""model-router-kit: classify a prompt, pick the right model."""
from .core import (
    DEFAULT_REGISTRY,
    Category,
    Classification,
    Decision,
    Model,
    Router,
    classify,
)

__all__ = [
    "Category",
    "Classification",
    "Decision",
    "Model",
    "Router",
    "classify",
    "DEFAULT_REGISTRY",
]
__version__ = "0.1.0"
