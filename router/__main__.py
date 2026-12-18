"""CLI: python -m router "your prompt" [--prefer balanced|best|cheap|fast] [--json]"""
import argparse
import json
import sys

from .core import Router


def main(argv: list[str] | None = None) -> int:
    parser = argparse.ArgumentParser(
        prog="router", description="Classify a prompt and pick a model for it."
    )
    parser.add_argument("prompt", nargs="+", help="the prompt to route")
    parser.add_argument(
        "--prefer", default="balanced",
        choices=["balanced", "best", "cheap", "fast"],
        help="routing tradeoff (default: balanced)",
    )
    parser.add_argument("--json", action="store_true", help="emit JSON")
    args = parser.parse_args(argv)

    decision = Router().route(" ".join(args.prompt), preference=args.prefer)
    if args.json:
        print(json.dumps({
            "model": decision.model.name,
            "provider": decision.model.provider,
            "category": decision.classification.category.value,
            "confidence": decision.classification.confidence,
            "preference": decision.preference,
            "scores": {k: round(v, 4) for k, v in decision.scores.items()},
        }, indent=2))
    else:
        print(decision.explain())
    return 0


if __name__ == "__main__":
    sys.exit(main())
