import json
import random
import unittest
from pathlib import Path

from services import bkt
from services.bkt import BktParams

GOLDEN = Path(__file__).parent / "fixtures" / "bkt_pybkt_golden.json"
TEXTBOOK = BktParams(p_init=0.4, p_learn=0.1, p_guess=0.2, p_slip=0.1)


def synth(params, n_seq, length, seed):
    rng = random.Random(seed)
    out = []
    for _ in range(n_seq):
        known = rng.random() < params.p_init
        seq = []
        for _ in range(length):
            p_ok = 1 - params.p_slip if known else params.p_guess
            seq.append(rng.random() < p_ok)
            if not known and rng.random() < params.p_learn:
                known = True
        out.append(seq)
    return out


class UpdateTests(unittest.TestCase):
    def test_textbook_correct(self):
        # posterior 0.4*0.9 / (0.4*0.9 + 0.6*0.2) = 0.75, then 0.75 + 0.25*0.1
        self.assertAlmostEqual(bkt.update(0.4, True, TEXTBOOK), 0.775, places=9)

    def test_textbook_wrong(self):
        # posterior 0.04 / 0.52, then learning step
        post = 0.04 / 0.52
        self.assertAlmostEqual(bkt.update(0.4, False, TEXTBOOK), post + (1 - post) * 0.1, places=9)

    def test_monotone_with_correct_answers(self):
        values = bkt.trace([True] * 10, TEXTBOOK)
        self.assertEqual(values, sorted(values))
        self.assertTrue(all(b > a for a, b in zip(values, values[1:])))
        self.assertTrue(all(0 <= v <= 1 for v in values))

    def test_wrong_answer_lowers_belief(self):
        self.assertLess(bkt.update(0.8, False, TEXTBOOK), 0.8)

    def test_weight_one_is_no_change(self):
        for ok in (True, False):
            self.assertEqual(bkt.update(0.4, ok, TEXTBOOK), bkt.update(0.4, ok, TEXTBOOK, 1.0))
        self.assertEqual(bkt.trace([True, False, True], TEXTBOOK), bkt.trace([True, False, True], TEXTBOOK, [1.0, 1.0, 1.0]))

    def test_weaker_weight_gives_smaller_gain(self):
        full = bkt.update(0.4, True, TEXTBOOK, 1.0)
        weak = bkt.update(0.4, True, TEXTBOOK, 0.5)
        none = bkt.update(0.4, True, TEXTBOOK, 0.0)
        self.assertLess(none, weak)
        self.assertLess(weak, full)
        self.assertAlmostEqual(none, 0.4 + 0.6 * 0.1, places=9)

    def test_bad_weight_rejected(self):
        for w in (-0.1, 1.1):
            with self.assertRaises(ValueError):
                bkt.update(0.4, True, TEXTBOOK, w)
        with self.assertRaises(ValueError):
            bkt.trace([True], TEXTBOOK, [1.0, 1.0])


class BoundsTests(unittest.TestCase):
    def test_valid(self):
        self.assertEqual(bkt.validate_params(TEXTBOOK), TEXTBOOK)
        self.assertEqual(bkt.validate_params(bkt.DEFAULT_PARAMS), bkt.DEFAULT_PARAMS)

    def test_out_of_bounds(self):
        for bad in (
            BktParams(0.0, 0.1, 0.2, 0.1),
            BktParams(0.4, 0.9, 0.2, 0.1),
            BktParams(0.4, 0.1, 0.5, 0.1),
            BktParams(0.4, 0.1, 0.2, -0.1),
        ):
            with self.assertRaises(ValueError):
                bkt.validate_params(bad)

    def test_guess_plus_slip_below_one(self):
        # Each is inside its own bound, so only the sum rule can reject it.
        old = dict(bkt.BOUNDS)
        try:
            bkt.BOUNDS["p_guess"] = (0.0, 0.9)
            bkt.BOUNDS["p_slip"] = (0.0, 0.9)
            with self.assertRaises(ValueError):
                bkt.validate_params(BktParams(0.4, 0.1, 0.6, 0.5))
        finally:
            bkt.BOUNDS.update(old)

    def test_fit_result_inside_bounds(self):
        res = bkt.fit(synth(TEXTBOOK, 50, 6, 1))
        bkt.validate_params(res.params)


class FitTests(unittest.TestCase):
    def test_recovers_synthetic_params(self):
        true = BktParams(0.3, 0.2, 0.2, 0.1)
        res = bkt.fit(synth(true, 600, 8, 7))
        for name in BktParams._fields:
            self.assertAlmostEqual(getattr(res.params, name), getattr(true, name), delta=0.12, msg=name)

    def test_fit_beats_wrong_params(self):
        true = BktParams(0.3, 0.2, 0.2, 0.1)
        data = synth(true, 200, 8, 3)
        res = bkt.fit(data)
        self.assertGreater(res.log_likelihood, bkt.log_likelihood(data, BktParams(0.9, 0.05, 0.3, 0.3)))

    def test_deterministic(self):
        data = synth(TEXTBOOK, 60, 6, 5)
        self.assertEqual(bkt.fit(data), bkt.fit(data))

    def test_grid_cap_respected(self):
        data = synth(TEXTBOOK, 5, 5, 2)
        with self.assertRaises(ValueError):
            bkt.fit(data, max_evaluations=100)
        res = bkt.fit(data, grid_init=(0.3, 0.5), grid_learn=(0.1,), grid_guess=(0.1, 0.2), grid_slip=(0.1,), max_evaluations=4)
        self.assertEqual(res.evaluations, 4)

    def test_observation_cap_respected(self):
        data = synth(TEXTBOOK, 20, 20, 4)
        res = bkt.fit(data, max_observations=50)
        self.assertEqual(res.n_obs, 50)

    def test_default_grid_within_cap(self):
        size = len(bkt.GRID_INIT) * len(bkt.GRID_LEARN) * len(bkt.GRID_GUESS) * len(bkt.GRID_SLIP)
        self.assertLessEqual(size, bkt.MAX_EVALUATIONS)

    def test_empty_rejected(self):
        with self.assertRaises(ValueError):
            bkt.fit([])
        with self.assertRaises(ValueError):
            bkt.fit([[]])


class GoldenTests(unittest.TestCase):
    """Compares with numbers made offline by pyBKT (never run in CI or the web image).

    File format: {"cases": [{"params": {"p_init":..,"p_learn":..,"p_guess":..,"p_slip":..},
    "answers": [0 or 1, ...], "p_known": [value after each answer, ...]}]}
    """

    @unittest.skipUnless(GOLDEN.exists(), "golden file services/tests/fixtures/bkt_pybkt_golden.json missing (the Lead supplies it; made offline with pyBKT)")
    def test_matches_pybkt(self):
        cases = json.loads(GOLDEN.read_text())["cases"]
        self.assertTrue(cases)
        for case in cases:
            got = bkt.trace([bool(a) for a in case["answers"]], BktParams(**case["params"]))
            self.assertEqual(len(got), len(case["p_known"]))
            for g, want in zip(got, case["p_known"]):
                self.assertAlmostEqual(g, want, delta=1e-3)


if __name__ == "__main__":
    unittest.main()
