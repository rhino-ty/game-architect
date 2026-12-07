#!/usr/bin/env python3
"""Exact pull-count distribution for a gacha with pity. Standard library only.

Computes the distribution exactly (no Monte Carlo), so the numbers are
reproducible and the mean is not "1/p" once a pity exists.

Examples
  # 0.6% rate, hard pity at 90, no soft pity
  python3 gacha.py --rate 0.006 --hard 90
  # soft pity from pull 74, +6% per pull after that (Genshin-like ramp)
  python3 gacha.py --rate 0.006 --hard 90 --soft-start 73 --soft-step 0.06
  # featured unit: 50/50 on each top-rarity hit, guaranteed after one loss
  python3 gacha.py --rate 0.006 --hard 90 --featured 0.5 --guarantee
  # cost and "chance within my budget"
  python3 gacha.py --rate 0.006 --hard 90 --cost 160 --budget 50

Rate model: pull k (1-based) succeeds with
  base rate              for k <= soft_start (or no soft pity)
  rate + step*(k-soft)   after soft_start when --soft-step is given
  linear ramp to 100%    at --hard when --soft-start is given without --soft-step
  100%                   at k == hard
"""
import argparse
import json
import sys


def per_pull_rates(rate, hard, soft_start=None, soft_step=None):
    rates = []
    for k in range(1, hard + 1):
        r = rate
        if soft_start is not None and k > soft_start:
            if soft_step is not None:
                r = rate + soft_step * (k - soft_start)
            else:
                r = rate + (1 - rate) * (k - soft_start) / (hard - soft_start)
        if k == hard:
            r = 1.0
        rates.append(min(max(r, 0.0), 1.0))
    return rates


def hit_distribution(rates):
    """P(first top-rarity hit on pull k), k = 1..len(rates)."""
    dist, survive = [], 1.0
    for r in rates:
        dist.append(survive * r)
        survive *= 1 - r
    return dist


def convolve(a, b):
    out = [0.0] * (len(a) + len(b))
    for i, pa in enumerate(a):
        if pa:
            for j, pb in enumerate(b):
                out[i + j + 1] += pa * pb  # pulls i+1 then j+1 -> index (i+j+2)-1
    return out


def featured_distribution(single, featured, guarantee, max_hits=60):
    """Pulls until the featured unit, where each hit is featured with p=featured."""
    if guarantee:
        miss_then_hit = convolve(single, single)
        out = [0.0] * len(miss_then_hit)
        for i, p in enumerate(single):
            out[i] += featured * p
        for i, p in enumerate(miss_then_hit):
            out[i] += (1 - featured) * p
        return out
    # no guarantee: geometric number of hits, truncated once the tail is negligible
    out = [0.0] * len(single)
    acc = list(single)
    weight = featured
    for _ in range(max_hits):
        if len(out) < len(acc):
            out += [0.0] * (len(acc) - len(out))
        for i, p in enumerate(acc):
            out[i] += weight * p
        weight *= 1 - featured
        if weight < 1e-12:
            break
        acc = convolve(acc, single)
    return out


def summarize(dist):
    mean = sum((k + 1) * p for k, p in enumerate(dist))
    cdf, pct = 0.0, {}
    targets = {"median": 0.5, "p90": 0.9, "p99": 0.99}
    for k, p in enumerate(dist):
        cdf += p
        for name, t in targets.items():
            if name not in pct and cdf >= t - 1e-12:
                pct[name] = k + 1
    return mean, pct


def main(argv=None):
    ap = argparse.ArgumentParser(description=__doc__.split("\n")[0])
    ap.add_argument("--rate", type=float, required=True, help="base top-rarity rate, e.g. 0.006")
    ap.add_argument("--hard", type=int, required=True, help="pull number that guarantees a hit")
    ap.add_argument("--soft-start", type=int, help="last pull at the base rate")
    ap.add_argument("--soft-step", type=float, help="rate added per pull after soft-start")
    ap.add_argument("--featured", type=float, help="chance a hit is the featured unit (e.g. 0.5)")
    ap.add_argument("--guarantee", action="store_true", help="a lost 50/50 guarantees the next hit")
    ap.add_argument("--cost", type=float, help="currency per pull")
    ap.add_argument("--budget", type=int, help="report P(goal within this many pulls)")
    ap.add_argument("--json", action="store_true")
    a = ap.parse_args(argv)
    if not 0 < a.rate <= 1 or a.hard < 1:
        ap.error("--rate must be in (0, 1] and --hard >= 1")
    if a.soft_start is not None and not 0 <= a.soft_start < a.hard:
        ap.error("--soft-start must be below --hard")

    rates = per_pull_rates(a.rate, a.hard, a.soft_start, a.soft_step)
    single = hit_distribution(rates)
    s_mean, s_pct = summarize(single)
    res = {
        "per_hit": {
            "mean_pulls": round(s_mean, 2),
            **s_pct,
            "share_reaching_hard_pity": round(single[-1], 4),
            "naive_1_over_rate": round(1 / a.rate, 1),
        }
    }
    goal = single
    if a.featured is not None:
        goal = featured_distribution(single, a.featured, a.guarantee)
        f_mean, f_pct = summarize(goal)
        res["per_featured"] = {"mean_pulls": round(f_mean, 2), **f_pct}
    if a.cost is not None:
        for key in res:
            res[key]["mean_cost"] = round(res[key]["mean_pulls"] * a.cost, 1)
    if a.budget is not None:
        res["p_goal_within_budget"] = round(sum(goal[: a.budget]), 4)

    if a.json:
        json.dump(res, sys.stdout, indent=2)
        print()
        return res
    for key, vals in res.items():
        if isinstance(vals, dict):
            print(key)
            for k, v in vals.items():
                print(f"  {k:26} {v}")
        else:
            print(f"{key:28} {vals}")
    return res


if __name__ == "__main__":
    main()
