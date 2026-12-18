"""Route a handful of prompts and print the decisions.

Run from the repo root:  python examples/example.py
"""
import os
import sys

sys.path.insert(0, os.path.join(os.path.dirname(__file__), ".."))

from router import Router  # noqa: E402

PROMPTS = [
    "Debug this Python function that throws a KeyError",
    "Solve the integral of x^2 from 0 to 3",
    "Draft a cover letter for a product role",
    "What is the latest research on solid-state batteries? Cite sources.",
    "Hey, how's it going?",
]

if __name__ == "__main__":
    router = Router()
    for prompt in PROMPTS:
        decision = router.route(prompt)
        print(f"{prompt!r}\n  -> {decision.model.name} "
              f"[{decision.classification.category.value}, "
              f"confidence {decision.classification.confidence:.2f}]\n")
