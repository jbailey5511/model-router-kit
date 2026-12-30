"""CLI.

Route one prompt:
    python -m router "your prompt" [--prefer balanced|best|cheap|fast] [--json]

Route a batch (one prompt per line) with a cost summary:
    python -m router --batch examples/prompts.txt --prefer cheap --json
"""
import argparse
import json
import sys

from .core import Router, batch_summary


def main(argv: list[str] | None = None) -> int:
    parser = argparse.ArgumentParser(
        prog="router", description="Classify a prompt and pick a model for it."
    )
    parser.add_argument("prompt", nargs="*", help="the prompt to route")
    parser.add_argument(
        "--batch", metavar="FILE",
        help="route every non-empty line of FILE (one prompt per line)",
    )
    parser.add_argument(
        "--prefer", default="balanced",
        choices=["balanced", "best", "cheap", "fast"],
        help="routing tradeoff (default: balanced)",
    )
    parser.add_argument(
        "--output-tokens", type=int, default=500,
        help="assumed output tokens per prompt for cost estimates (default: 500)",
    )
    parser.add_argument("--json", action="store_true", help="emit JSON")
    args = parser.parse_args(argv)
    if args.output_tokens < 0:
        parser.error("output tokens must not be negative")

    router = Router()
    if args.batch:
        with open(args.batch) as fh:
            prompts = [line.strip() for line in fh if line.strip()]
        decisions = router.route_many(prompts, preference=args.prefer,
                                      output_tokens=args.output_tokens)
        summary = batch_summary(decisions, prompts, args.output_tokens)
        if args.json:
            print(json.dumps({
                "decisions": [d.to_dict(p, args.output_tokens)
                              for d, p in zip(decisions, prompts)],
                "summary": summary,
            }, indent=2))
        else:
            for prompt, decision in zip(prompts, decisions):
                print(f"{decision.classification.category.value:9s} -> "
                      f"{decision.model.name:20s} "
                      f"~${decision.estimated_cost_usd(prompt, args.output_tokens):.4f}  "
                      f"{prompt[:60]}")
            print(f"\n{summary['prompts']} prompts, "
                  f"by model {summary['by_model']}, "
                  f"estimated total ${summary['estimated_total_cost_usd']:.4f} "
                  f"(at {args.output_tokens} output tokens/prompt)")
        return 0

    if not args.prompt:
        parser.error("give a prompt, or --batch FILE")
    prompt = " ".join(args.prompt)
    decision = router.route(prompt, preference=args.prefer,
                            output_tokens=args.output_tokens)
    if args.json:
        print(json.dumps(decision.to_dict(prompt, args.output_tokens), indent=2))
    else:
        print(decision.explain())
        print(f"estimated cost: "
              f"${decision.estimated_cost_usd(prompt, args.output_tokens):.4f}")
    return 0


if __name__ == "__main__":
    sys.exit(main())
