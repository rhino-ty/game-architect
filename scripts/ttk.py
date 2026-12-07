#!/usr/bin/env python3
"""Time-to-kill across levels when damage and HP grow at different rates.

Standard library only. Prints TTK per level for each target and the attack
growth that would keep (or reach) a target TTK.

Examples
  # DPS 120 vs mob 600 / boss 24000, +8%/lv attack, +12%/lv HP, compound
  python3 ttk.py --dps 120 --target mob=600 --target boss=24000 \
      --atk-growth 0.08 --hp-growth 0.12 --levels 20
  # same, but growth adds a flat % of the level-1 value each level
  python3 ttk.py ... --growth linear
  # what attack growth puts the mob at 6 s on level 21?
  python3 ttk.py ... --goal mob=6
  # effective HP with a damage-reduction rate (0..1)
  python3 ttk.py ... --def-rate 0.3

"--levels 20" means 20 level-ups: level 1 to level 21.
"""
import argparse
import json
import math
import sys


def mult(rate, n, growth):
    return (1 + rate) ** n if growth == "compound" else 1 + rate * n


def atk_rate_for(ratio_needed, n, growth):
    """Attack growth rate whose multiplier after n level-ups equals ratio_needed."""
    if n == 0:
        return 0.0
    if growth == "compound":
        return ratio_needed ** (1 / n) - 1
    return (ratio_needed - 1) / n


def parse_pairs(items, what):
    out = {}
    for it in items or []:
        name, _, val = it.partition("=")
        try:
            out[name] = float(val)
        except ValueError:
            raise SystemExit(f"bad {what} '{it}', expected name=number")
    return out


def main(argv=None):
    ap = argparse.ArgumentParser(description=__doc__.split("\n")[0])
    ap.add_argument("--dps", type=float, required=True, help="level-1 damage per second")
    ap.add_argument("--target", action="append", required=True, help="name=level-1 HP (repeat)")
    ap.add_argument("--atk-growth", type=float, default=0.0, help="per level, 0.08 = 8%%")
    ap.add_argument("--hp-growth", type=float, default=0.0)
    ap.add_argument("--growth", choices=["compound", "linear"], default="compound")
    ap.add_argument("--levels", type=int, default=20, help="number of level-ups")
    ap.add_argument("--step", type=int, default=5, help="table row every N levels")
    ap.add_argument("--def-rate", type=float, default=0.0, help="damage reduction 0..1")
    ap.add_argument("--goal", action="append", help="name=TTK seconds wanted at the last level")
    ap.add_argument("--json", action="store_true")
    a = ap.parse_args(argv)
    if not 0 <= a.def_rate < 1:
        ap.error("--def-rate must be in [0, 1)")

    targets = parse_pairs(a.target, "target")
    goals = parse_pairs(a.goal, "goal")
    ehp = 1 / (1 - a.def_rate)
    rows = []
    levels = sorted(set(list(range(0, a.levels + 1, max(a.step, 1))) + [a.levels]))
    for n in levels:
        am, hm = mult(a.atk_growth, n, a.growth), mult(a.hp_growth, n, a.growth)
        rows.append({
            "level": n + 1,
            "atk_x": round(am, 3),
            "hp_x": round(hm, 3),
            **{f"ttk_{k}": round(hp * hm * ehp / (a.dps * am), 2) for k, hp in targets.items()},
        })
    n = a.levels
    am, hm = mult(a.atk_growth, n, a.growth), mult(a.hp_growth, n, a.growth)
    res = {
        "growth": a.growth,
        "rows": rows,
        "ttk_ratio_last_vs_first": round(hm / am, 3),
        "atk_growth_to_keep_ttk_flat": round(atk_rate_for(hm, n, a.growth), 4),
    }
    for name, secs in goals.items():
        if name not in targets:
            raise SystemExit(f"--goal {name} has no matching --target")
        need = targets[name] * hm * ehp / (a.dps * secs)
        res[f"atk_growth_for_{name}_{secs:g}s"] = round(atk_rate_for(need, n, a.growth), 4)

    if a.json:
        json.dump(res, sys.stdout, indent=2)
        print()
        return res
    cols = list(rows[0].keys())
    print("  ".join(f"{c:>10}" for c in cols))
    for r in rows:
        print("  ".join(f"{r[c]:>10}" for c in cols))
    for k, v in res.items():
        if k not in ("rows",):
            print(f"{k}: {v}")
    return res


if __name__ == "__main__":
    main()
