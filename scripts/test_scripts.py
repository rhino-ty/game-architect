#!/usr/bin/env python3
"""Checks the balancing scripts against hand-derived values and seeded Monte Carlo.

Run: python3 -m unittest discover -s scripts   (or python3 scripts/test_scripts.py)
"""
import io
import math
import os
import random
import sys
import unittest
from contextlib import redirect_stdout

sys.path.insert(0, os.path.dirname(os.path.abspath(__file__)))
import enhance  # noqa: E402
import gacha  # noqa: E402
import retention  # noqa: E402
import ttk  # noqa: E402


def quiet(fn, argv):
    with redirect_stdout(io.StringIO()):
        return fn(argv)


class Gacha(unittest.TestCase):
    def test_hard_pity_mean_is_closed_form(self):
        r = quiet(gacha.main, ["--rate", "0.006", "--hard", "90"])["per_hit"]
        self.assertAlmostEqual(r["mean_pulls"], (1 - 0.994 ** 90) / 0.006, places=2)
        self.assertAlmostEqual(r["share_reaching_hard_pity"], 0.994 ** 89, places=4)

    def test_no_pity_mean_is_one_over_p(self):
        r = quiet(gacha.main, ["--rate", "0.5", "--hard", "200"])["per_hit"]
        self.assertAlmostEqual(r["mean_pulls"], 2.0, places=2)

    def test_soft_pity_matches_simulation(self):
        rates = gacha.per_pull_rates(0.006, 90, 73, 0.06)
        exact = sum((k + 1) * p for k, p in enumerate(gacha.hit_distribution(rates)))
        rng, total, n = random.Random(7), 0, 100_000
        for _ in range(n):
            k = 0
            while True:
                k += 1
                if rng.random() < rates[k - 1]:
                    break
            total += k
        self.assertLess(abs(total / n - exact), 0.3)

    def test_guaranteed_5050_is_one_and_a_half_hits(self):
        r = quiet(gacha.main, ["--rate", "0.006", "--hard", "90", "--featured", "0.5", "--guarantee"])
        self.assertAlmostEqual(r["per_featured"]["mean_pulls"], 1.5 * r["per_hit"]["mean_pulls"], delta=0.02)

    def test_featured_without_guarantee_is_geometric(self):
        r = quiet(gacha.main, ["--rate", "0.006", "--hard", "90", "--featured", "0.5"])
        self.assertAlmostEqual(r["per_featured"]["mean_pulls"], 2 * r["per_hit"]["mean_pulls"], delta=0.05)


class TTK(unittest.TestCase):
    ARGS = ["--dps", "120", "--target", "mob=600", "--target", "boss=24000",
            "--atk-growth", "0.08", "--hp-growth", "0.12", "--levels", "20"]

    def test_compound(self):
        r = quiet(ttk.main, self.ARGS)
        last = r["rows"][-1]
        self.assertEqual(last["level"], 21)
        self.assertAlmostEqual(last["ttk_mob"], 5 * 1.12 ** 20 / 1.08 ** 20, places=1)
        self.assertAlmostEqual(r["atk_growth_to_keep_ttk_flat"], 0.12, places=4)

    def test_linear(self):
        r = quiet(ttk.main, self.ARGS + ["--growth", "linear"])
        self.assertAlmostEqual(r["rows"][-1]["ttk_boss"], 200 * 3.4 / 2.6, places=1)

    def test_goal_rate_hits_goal(self):
        r = quiet(ttk.main, self.ARGS + ["--goal", "mob=6"])
        g = r["atk_growth_for_mob_6s"]
        self.assertAlmostEqual(5 * 1.12 ** 20 / (1 + g) ** 20, 6, places=2)


class Enhance(unittest.TestCase):
    def test_stay_on_fail_is_sum_of_inverse_rates(self):
        rates = [0.8, 0.6, 0.4, 0.2]
        rows = quiet(enhance.main, ["--rates", ",".join(map(str, rates)), "--cost", "100"])
        self.assertAlmostEqual(rows[-1]["expected_cost_from_0"], 100 * sum(1 / p for p in rates), places=0)

    def _simulate(self, p, down, destroy, item_cost, trials=60_000):
        rng, total, tries_total = random.Random(3), 0.0, 0
        for _ in range(trials):
            lvl, cost, tries = 0, 0.0, 0
            while lvl < len(p):
                tries += 1
                cost += 100
                if rng.random() < p[lvl]:
                    lvl += 1
                elif rng.random() < destroy[lvl]:
                    lvl, cost = 0, cost + item_cost
                elif rng.random() < down[lvl]:
                    lvl = max(lvl - 1, 0)
            total += cost
            tries_total += tries
        return total / trials, tries_total / trials

    def test_down_and_destroy_match_simulation(self):
        p, down, destroy = [0.8, 0.6, 0.4, 0.3], [0, 0, 0.5, 0.5], [0, 0, 0, 0.1]
        rows = quiet(enhance.main, ["--rates", "0.8,0.6,0.4,0.3", "--cost", "100",
                                    "--down", "0,0,0.5,0.5", "--destroy", "0,0,0,0.1", "--item-cost", "1000"])
        sim_cost, sim_tries = self._simulate(p, down, destroy, 1000)
        self.assertLess(abs(rows[-1]["expected_cost_from_0"] - sim_cost) / sim_cost, 0.02)
        self.assertLess(abs(rows[-1]["expected_tries_from_0"] - sim_tries) / sim_tries, 0.02)


class Retention(unittest.TestCase):
    def test_power_law_passes_through_points(self):
        r = quiet(retention.main, ["--d1", "0.40", "--dn", "7=0.15", "--arpdau", "100"])
        self.assertAlmostEqual(r["curve_pct"]["D7"], 15.0, places=1)
        self.assertAlmostEqual(r["b"], math.log(0.40 / 0.15) / math.log(7), places=4)
        self.assertGreater(r["ltv"], 100)


if __name__ == "__main__":
    unittest.main()
