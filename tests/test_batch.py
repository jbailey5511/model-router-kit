import io
import json
import os
import tempfile
import unittest
from contextlib import redirect_stdout

from router import Router, batch_summary, estimate_tokens
from router.__main__ import main

PROMPTS = [
    "Debug this Python function that throws a KeyError",
    "Solve the equation 3x + 7 = 22",
    "Draft a cover letter for a marketing role",
    "What is the latest research on batteries? Cite sources",
    "Hello there",
]


class TestBatch(unittest.TestCase):
    def test_route_many_matches_individual(self):
        router = Router()
        batch = router.route_many(PROMPTS, "balanced")
        single = [router.route(p, "balanced") for p in PROMPTS]
        self.assertEqual([d.model.name for d in batch],
                         [d.model.name for d in single])

    def test_summary_counts_and_cost(self):
        decisions = Router().route_many(PROMPTS)
        summary = batch_summary(decisions, PROMPTS)
        self.assertEqual(summary["prompts"], len(PROMPTS))
        self.assertEqual(sum(summary["by_category"].values()), len(PROMPTS))
        self.assertEqual(sum(summary["by_model"].values()), len(PROMPTS))
        self.assertGreater(summary["estimated_total_cost_usd"], 0)

    def test_summary_rejects_mismatched_lengths(self):
        decisions = Router().route_many(PROMPTS)
        with self.assertRaises(ValueError):
            batch_summary(decisions, PROMPTS[:-1])

    def test_cheap_batch_costs_less_than_best(self):
        router = Router()
        cheap = batch_summary(router.route_many(PROMPTS, "cheap"), PROMPTS)
        best = batch_summary(router.route_many(PROMPTS, "best"), PROMPTS)
        self.assertLess(cheap["estimated_total_cost_usd"],
                        best["estimated_total_cost_usd"])

    def test_estimate_tokens(self):
        self.assertEqual(estimate_tokens(""), 1)
        self.assertEqual(estimate_tokens("a" * 40), 10)

    def test_decision_to_dict(self):
        decision = Router().route(PROMPTS[0])
        d = decision.to_dict(PROMPTS[0])
        self.assertEqual(d["category"], "coding")
        self.assertIn("estimated_cost_usd", d)
        json.dumps(d)  # must be JSON-serializable

    def test_cli_batch_json(self):
        with tempfile.NamedTemporaryFile(
                "w", suffix=".txt", delete=False) as fh:
            fh.write("\n".join(PROMPTS) + "\n\n")  # blank line is skipped
            path = fh.name
        try:
            out = io.StringIO()
            with redirect_stdout(out):
                self.assertEqual(main(["--batch", path, "--json"]), 0)
            payload = json.loads(out.getvalue())
            self.assertEqual(len(payload["decisions"]), len(PROMPTS))
            self.assertEqual(payload["summary"]["prompts"], len(PROMPTS))
        finally:
            os.unlink(path)


if __name__ == "__main__":
    unittest.main()
