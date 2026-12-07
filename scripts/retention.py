#!/usr/bin/env python3
"""Retention curve from two measured points, and LTV from it. Standard library only.

Fits a power law D(n) = D1 * n^(-b) through D1 and one later day. Real
retention curves flatten like a power law; an exponential fit through the same
points underestimates late days badly.

Examples
  python3 retention.py --d1 0.40 --dn 7=0.15
  python3 retention.py --d1 0.40 --dn 30=0.06 --arpdau 120 --horizon 180

LTV = ARPDAU * expected active days over the horizon (day 0 counts as 1).
Treat the output as a planning estimate: it assumes the fitted curve holds out
to the horizon.
"""
import argparse
import json
import math
import sys


def fit_b(d1, day, dn):
    if not (0 < dn < d1 <= 1) or day <= 1:
        raise SystemExit("need 0 < D(n) < D1 <= 1 and n > 1")
    return math.log(d1 / dn) / math.log(day)


def curve(d1, b, n):
    return d1 * n ** (-b)


def main(argv=None):
    ap = argparse.ArgumentParser(description=__doc__.split("\n")[0])
    ap.add_argument("--d1", type=float, required=True, help="day-1 retention, 0.40 = 40%%")
    ap.add_argument("--dn", required=True, help="a later point as day=retention, e.g. 7=0.15")
    ap.add_argument("--arpdau", type=float, help="average revenue per daily active user")
    ap.add_argument("--horizon", type=int, default=180, help="days counted for LTV")
    ap.add_argument("--json", action="store_true")
    a = ap.parse_args(argv)
    day_s, _, val_s = a.dn.partition("=")
    b = fit_b(a.d1, int(day_s), float(val_s))
    res = {
        "b": round(b, 4),
        "curve_pct": {f"D{d}": round(curve(a.d1, b, d) * 100, 2) for d in (1, 3, 7, 14, 30, 60, 90, 180)},
    }
    active_days = 1 + sum(curve(a.d1, b, d) for d in range(1, a.horizon + 1))
    res["expected_active_days"] = round(active_days, 2)
    if a.arpdau is not None:
        res["ltv"] = round(active_days * a.arpdau, 1)
    if a.json:
        json.dump(res, sys.stdout, indent=2)
        print()
        return res
    for k, v in res.items():
        print(f"{k}: {v}")
    return res


if __name__ == "__main__":
    main()
