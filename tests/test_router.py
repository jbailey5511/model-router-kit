import unittest

from router import Category, Model, Router, classify


class TestClassify(unittest.TestCase):
    def test_coding(self):
        c = classify("Debug this Python function, it throws a runtime error")
        self.assertEqual(c.category, Category.CODING)

    def test_code_fence_is_strong_signal(self):
        c = classify("What is wrong here?\n```\nprint(x)\n```")
        self.assertEqual(c.category, Category.CODING)

    def test_math(self):
        c = classify("Solve the equation 3x + 7 = 22 and show the proof")
        self.assertEqual(c.category, Category.MATH)

    def test_writing(self):
        c = classify("Draft a cover letter and make it sound more professional")
        self.assertEqual(c.category, Category.WRITING)

    def test_research(self):
        c = classify("What is the latest research on battery recycling? Cite sources")
        self.assertEqual(c.category, Category.RESEARCH)

    def test_general_fallback(self):
        c = classify("Hello there")
        self.assertEqual(c.category, Category.GENERAL)
        # No signal fired, so there is no evidence behind the pick.
        # The general prior alone must not read as full confidence.
        self.assertEqual(c.confidence, 0.0)

    def test_weak_signal_confidence_stays_below_one(self):
        c = classify("Explain gravity")
        self.assertEqual(c.category, Category.RESEARCH)
        self.assertGreater(c.confidence, 0.0)
        self.assertLess(c.confidence, 1.0)

    def test_empty(self):
        self.assertEqual(classify("").category, Category.GENERAL)
        self.assertEqual(classify("   ").confidence, 0.0)

    def test_confidence_in_range(self):
        c = classify("Write a Python script to calculate prime numbers")
        self.assertGreaterEqual(c.confidence, 0.0)
        self.assertLessEqual(c.confidence, 1.0)


class TestRouter(unittest.TestCase):
    def setUp(self):
        self.router = Router()

    def test_best_picks_strongest_for_category(self):
        d = self.router.route("Refactor this Rust code and fix the bug", "best")
        self.assertEqual(d.model.name, "code-specialist")

    def test_cheap_avoids_frontier(self):
        d = self.router.route("Say hello", "cheap")
        self.assertEqual(d.model.name, "fast-general")

    def test_fast_prefers_low_latency(self):
        d = self.router.route("Say hello", "fast")
        self.assertEqual(d.model.name, "fast-general")

    def test_research_routes_to_search_model_when_best(self):
        d = self.router.route("Latest news and research, cite sources", "best")
        self.assertEqual(d.model.name, "research-with-search")

    def test_unknown_preference_raises(self):
        with self.assertRaises(ValueError):
            self.router.route("hi", "whatever")

    def test_custom_registry(self):
        only = Model("only-model", "me", {Category.GENERAL: 0.9}, 0.001, 100)
        d = Router([only]).route("anything at all")
        self.assertEqual(d.model.name, "only-model")

    def test_duplicate_model_names_raise(self):
        a = Model("same", "me", {Category.GENERAL: 0.9}, 0.001, 100)
        b = Model("same", "me", {Category.GENERAL: 0.8}, 0.001, 100)
        with self.assertRaises(ValueError):
            Router([a, b])

    def test_invalid_model_values_raise(self):
        with self.assertRaises(ValueError):
            Model("m", "me", {Category.GENERAL: 1.5}, 0.001, 100)
        with self.assertRaises(ValueError):
            Model("m", "me", {Category.GENERAL: 0.5}, -0.001, 100)
        with self.assertRaises(ValueError):
            Model("m", "me", {Category.GENERAL: 0.5}, 0.001, 100,
                  context_tokens=0)

    def test_fallbacks_are_ranked_behind_the_pick(self):
        d = self.router.route("Refactor this Rust code and fix the bug", "best")
        self.assertNotIn(d.model.name, d.fallbacks)
        self.assertEqual(len(d.fallbacks), 3)
        fallback_scores = [d.scores[name] for name in d.fallbacks]
        self.assertEqual(fallback_scores, sorted(fallback_scores, reverse=True))
        self.assertEqual(d.to_dict("x")["fallbacks"], d.fallbacks)

    def test_empty_registry_raises(self):
        with self.assertRaises(ValueError):
            Router([])

    def test_explain_mentions_pick(self):
        d = self.router.route("Solve 12 * 9")
        self.assertIn(d.model.name, d.explain())

    def test_long_prompt_skips_models_that_cannot_hold_it(self):
        small = Model("small-window", "me", {Category.GENERAL: 0.99},
                      0.001, 100, context_tokens=100)
        big = Model("big-window", "me", {Category.GENERAL: 0.80},
                    0.001, 100, context_tokens=100_000)
        prompt = "word " * 400  # about 500 estimated tokens
        d = Router([small, big]).route(prompt, "best")
        self.assertEqual(d.model.name, "big-window")
        self.assertTrue(d.to_dict(prompt)["fits_context"])

    def test_window_must_leave_room_for_the_answer(self):
        # The prompt alone fits the small window (about 500 estimated
        # tokens in a 600 token window), but prompt plus the default
        # 500 output tokens does not, so it must not be picked.
        small = Model("small-window", "me", {Category.GENERAL: 0.99},
                      0.001, 100, context_tokens=600)
        big = Model("big-window", "me", {Category.GENERAL: 0.80},
                    0.001, 100, context_tokens=100_000)
        prompt = "word " * 400
        router = Router([small, big])
        self.assertEqual(router.route(prompt, "best").model.name,
                         "big-window")
        # Ask for a short answer and the small window fits again.
        short = router.route(prompt, "best", output_tokens=100)
        self.assertEqual(short.model.name, "small-window")
        self.assertTrue(short.to_dict(prompt, output_tokens=100)
                        ["fits_context"])
        self.assertFalse(short.to_dict(prompt)["fits_context"])

    def test_negative_output_tokens_raise(self):
        with self.assertRaises(ValueError):
            self.router.route("hi", output_tokens=-1)
        decision = self.router.route("hi")
        with self.assertRaises(ValueError):
            decision.estimated_cost_usd("hi", output_tokens=-1)

    def test_prompt_longer_than_every_window_still_routes(self):
        only = Model("only-model", "me", {Category.GENERAL: 0.9},
                     0.001, 100, context_tokens=10)
        prompt = "word " * 400
        d = Router([only]).route(prompt, "best")
        self.assertEqual(d.model.name, "only-model")
        self.assertFalse(d.to_dict(prompt)["fits_context"])


if __name__ == "__main__":
    unittest.main()
