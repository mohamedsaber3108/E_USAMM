"""Adaptive daily drill selection (ADR-P14-004)."""

from django.test import SimpleTestCase

from services.practice_selector import BAND_HIGH, BAND_LOW, TARGET, predict, reason_for, select


def cand(code, family="numeric_calc", concepts=(), last_seen=None):
    return {"code": code, "family": family, "concepts": set(concepts), "last_seen": last_seen}


def codes(picks):
    return [p["code"] for p in picks]


class PredictTests(SimpleTestCase):
    def test_no_history_is_the_target(self):
        self.assertEqual(predict([], []), (TARGET, False))

    def test_wins_raise_and_misses_lower(self):
        up, known = predict([1, 1, 1], [])
        down, _ = predict([0, 0, 0], [])
        self.assertTrue(known)
        self.assertGreater(up, TARGET)
        self.assertLess(down, TARGET)

    def test_template_history_is_pulled_toward_family_history(self):
        self.assertGreater(predict([0], [1, 1, 1, 1])[0], predict([0], [])[0])

    def test_reason_labels(self):
        self.assertEqual(reason_for(0.5, False), "new")
        self.assertEqual(reason_for(BAND_LOW - 0.01, True), "needs_practice")
        self.assertEqual(reason_for(BAND_HIGH + 0.01, True), "stretch")
        self.assertEqual(reason_for(0.78, True), "in_band")


class SelectTests(SimpleTestCase):
    def test_prefers_the_item_nearest_the_target(self):
        cs = [cand("easy"), cand("mid"), cand("hard")]
        res = {"easy": [1] * 5, "mid": [1, 1, 1, 0], "hard": [0] * 5}
        picks = select(cs, res, {}, [], 1, "u|d")
        self.assertEqual(codes(picks), ["mid"])

    def test_a_struggling_learner_gets_the_easier_item_first(self):
        cs = [cand("a"), cand("b")]
        res = {"a": [0, 0, 0, 0, 0], "b": [1, 0, 1, 1]}
        self.assertEqual(codes(select(cs, res, {}, [], 2, "k"))[0], "b")

    def test_skips_recent_templates_and_never_repeats_in_one_list(self):
        cs = [cand("a"), cand("b"), cand("c")]
        picks = select(cs, {}, {}, ["a"], 3, "k")
        self.assertNotEqual(codes(picks)[0], "a")
        self.assertEqual(sorted(codes(picks)), ["a", "b", "c"])

    def test_falls_back_when_everything_is_recent(self):
        picks = select([cand("a"), cand("b")], {}, {}, ["a", "b"], 2, "k")
        self.assertEqual(sorted(codes(picks)), ["a", "b"])

    def test_returns_fewer_when_few_templates(self):
        self.assertEqual(len(select([cand("a")], {}, {}, [], 5, "k")), 1)
        self.assertEqual(select([], {}, {}, [], 5, "k"), [])

    def test_interleaves_families_when_equal(self):
        cs = [cand("n1", "numeric_calc"), cand("n2", "numeric_calc"), cand("m1", "mcq_param")]
        fams = {c["code"]: c["family"] for c in cs}
        picks = codes(select(cs, {}, {}, [], 3, "k"))
        self.assertNotEqual(fams[picks[0]], fams[picks[1]])

    def test_least_recently_seen_wins_a_tie(self):
        cs = [cand("old", last_seen=100.0), cand("new", last_seen=900.0), cand("never")]
        res = {"old": [1, 0], "new": [1, 0]}
        picks = codes(select(cs, res, {}, [], 3, "k"))
        self.assertEqual(picks, ["never", "old", "new"][:1] + picks[1:])
        self.assertLess(picks.index("old"), picks.index("new"))

    def test_rating_prediction_wins_over_history_for_the_codes_it_covers(self):
        cs = [cand("a"), cand("b")]
        res = {"a": [1] * 5, "b": [1] * 5}  # history says both are easy
        self.assertEqual(codes(select(cs, res, {}, [], 1, "k", predicted={"b": 0.78}))[0], "b")
        self.assertEqual(codes(select(cs, res, {}, [], 1, "k", predicted={"a": 0.78}))[0], "a")

    def test_codes_without_a_rating_use_the_fallback_next_to_rated_ones(self):
        cs = [cand("rated"), cand("plain")]
        res = {"plain": [0] * 5}  # fallback says plain is far too hard
        picks = select(cs, res, {}, [], 2, "k", predicted={"rated": 0.5})
        self.assertEqual(codes(picks), ["rated", "plain"])
        self.assertEqual({p["code"]: p["reason"] for p in picks}["plain"], "needs_practice")

    def test_empty_or_missing_ratings_change_nothing(self):
        cs = [cand("t%d" % i) for i in range(6)]
        res = {"t0": [1, 0, 1], "t3": [0, 0]}
        base = select(cs, res, {}, [], 4, "k")
        self.assertEqual(select(cs, res, {}, [], 4, "k", predicted=None), base)
        self.assertEqual(select(cs, res, {}, [], 4, "k", predicted={}), base)

    def test_same_input_same_list(self):
        cs = [cand("t%d" % i, family=("mcq_param" if i % 2 else "numeric_calc")) for i in range(8)]
        self.assertEqual(select(cs, {}, {}, [], 5, "u|d"), select(cs, {}, {}, [], 5, "u|d"))

    def test_simulated_learner_stays_near_the_band(self):
        """A learner with a fixed skill: picks must keep predicted success in a sane range."""
        import random

        rng = random.Random(7)
        levels = {"t%d" % i: 0.3 + 0.07 * i for i in range(10)}  # true success rate per template
        cs = [cand(c) for c in levels]
        res, fam = {}, {}
        recent = []
        outcomes = []
        for _ in range(40):
            pick = select(cs, res, fam, recent[:3], 1, "k%d" % len(recent))[0]
            hit = 1 if rng.random() < levels[pick["code"]] else 0
            outcomes.append(hit)
            res.setdefault(pick["code"], []).insert(0, hit)
            fam.setdefault("numeric_calc", []).insert(0, hit)
            recent.insert(0, pick["code"])
        rate = sum(outcomes[10:]) / len(outcomes[10:])
        self.assertTrue(0.5 <= rate <= 0.95, rate)
