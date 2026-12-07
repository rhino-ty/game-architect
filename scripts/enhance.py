#!/usr/bin/env python3
"""Expected tries and cost to reach each enhancement level. Standard library only.

Solves the Markov chain exactly, so failure rules that drop a level or destroy
the item are counted correctly ("1/p per stage" is only right when a failure
keeps the level).

Examples
  # +1..+6 success rates, failure keeps the level, 100 gold per try
  python3 enhance.py --rates 0.8,0.6,0.4,0.2,0.1,0.05 --cost 100
  # from +3 a failure drops one level half the time
  python3 enhance.py --rates 0.8,0.6,0.4,0.2,0.1 --down 0,0,0,0.5,0.5 --cost 100
  # from +4 a failure destroys the item 10% of the time (item worth 5000)
  python3 enhance.py --rates 0.8,0.6,0.4,0.2,0.1 --destroy 0,0,0,0,0.1 --item-cost 5000
  # per-level try cost
  python3 enhance.py --rates 0.8,0.6,0.4 --cost 100,200,400

Per stage i (attempting +i -> +i+1): success p_i. On failure: destroyed with
prob destroy_i (item restarts at +0 and item-cost is paid), else drops one level
with prob down_i, else stays. down/destroy are fractions of the failures.
"""
import argparse
import json
import sys


def floats(s, n, name, default=0.0):
    if s is None:
        return [default] * n
    vals = [float(x) for x in s.split(",")]
    if len(vals) == 1:
        vals *= n
    if len(vals) != n:
        raise SystemExit(f"--{name} needs 1 or {n} values, got {len(vals)}")
    return vals


def solve(matrix, rhs):
    """Gaussian elimination with partial pivoting."""
    n = len(rhs)
    m = [row[:] + [rhs[i]] for i, row in enumerate(matrix)]
    for c in range(n):
        piv = max(range(c, n), key=lambda r: abs(m[r][c]))
        if abs(m[piv][c]) < 1e-15:
            raise SystemExit("unsolvable: some level can never be passed (rate 0?)")
        m[c], m[piv] = m[piv], m[c]
        for r in range(n):
            if r != c and m[r][c]:
                f = m[r][c] / m[c][c]
                for k in range(c, n + 1):
                    m[r][k] -= f * m[c][k]
    return [m[i][n] / m[i][i] for i in range(n)]


def expected_to(target, p, cost, down, destroy, item_cost):
    """Expected (cost, tries, destroys) from +0 to +target."""
    out = []
    for per_try, extra_destroy, count_destroy in ((True, True, False), (False, False, False), (False, False, True)):
        a = [[0.0] * target for _ in range(target)]
        b = [0.0] * target
        for i in range(target):
            fail = 1 - p[i]
            a[i][i] += 1
            if per_try:
                b[i] = cost[i] + (fail * destroy[i] * item_cost if extra_destroy else 0)
            elif count_destroy:
                b[i] = fail * destroy[i]
            else:
                b[i] = 1.0
            if i + 1 < target:
                a[i][i + 1] -= p[i]
            a[i][0] -= fail * destroy[i]
            if i > 0:
                a[i][i - 1] -= fail * (1 - destroy[i]) * down[i]
                a[i][i] -= fail * (1 - destroy[i]) * (1 - down[i])
            else:
                a[i][i] -= fail * (1 - destroy[i])
        out.append(solve(a, b)[0])
    return out


def main(argv=None):
    ap = argparse.ArgumentParser(description=__doc__.split("\n")[0])
    ap.add_argument("--rates", required=True, help="success rate per stage, comma-separated")
    ap.add_argument("--cost", default="1", help="cost per try (one value or one per stage)")
    ap.add_argument("--down", help="share of failures that drop one level, per stage")
    ap.add_argument("--destroy", help="share of failures that destroy the item, per stage")
    ap.add_argument("--item-cost", type=float, default=0.0, help="cost to replace a destroyed item")
    ap.add_argument("--json", action="store_true")
    a = ap.parse_args(argv)
    p = [float(x) for x in a.rates.split(",")]
    n = len(p)
    cost = floats(a.cost, n, "cost")
    down = floats(a.down, n, "down")
    destroy = floats(a.destroy, n, "destroy")
    for name, vals in (("rates", p), ("down", down), ("destroy", destroy)):
        if any(not 0 <= v <= 1 for v in vals):
            ap.error(f"--{name} values must be in [0, 1]")

    rows = []
    for t in range(1, n + 1):
        c, tries, destroys = expected_to(t, p, cost, down, destroy, a.item_cost)
        rows.append({
            "level": f"+{t}",
            "rate": p[t - 1],
            "expected_tries_from_0": round(tries, 1),
            "expected_cost_from_0": round(c, 1),
            "expected_destroys": round(destroys, 3),
        })
    if a.json:
        json.dump(rows, sys.stdout, indent=2)
        print()
        return rows
    cols = list(rows[0].keys())
    print("  ".join(f"{c:>22}" for c in cols))
    for r in rows:
        print("  ".join(f"{r[c]:>22}" for c in cols))
    return rows


if __name__ == "__main__":
    main()
