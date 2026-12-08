#!/usr/bin/env python3
"""honest-backtest: catch the common ways a backtest lies.

A strategy is a Python file with one function:

    def signals(bars):  # bars: list of dicts with date, open, high, low, close (oldest first)
        return [...]    # one position per bar: 1 long, 0 flat, -1 short (may be fractional)

The position decided at bar t is held from the close of bar t to the close of bar t+1.

Checks:
  1. Lookahead: re-runs the strategy on data cut at each bar. The signal for bar t must not change
     when future bars are removed. If it does, the strategy uses data it could not have had.
  2. Costs: compares returns with zero costs vs. your fee + slippage per unit of position change.
  3. Out-of-sample: splits the data (default 70/30) and reports both parts separately.
  4. Baseline: buy-and-hold over the same period.

Not investment advice. This checks the honesty of a test, not whether a strategy is good.
Usage: backtest_checks.py strategy.py prices.csv [--fee-bps 5] [--slippage-bps 5] [--split 0.7] [--json]
"""
import argparse
import csv
import importlib.util
import json
import math
import sys

DISCLAIMER = "Not investment advice. Past results, even honest ones, do not predict future results."


def load_csv(path):
    with open(path, newline="", encoding="utf-8-sig") as f:
        rows = list(csv.DictReader(f))
    bars = []
    for r in rows:
        k = {key.strip().lower(): v for key, v in r.items() if key}
        try:
            bars.append({"date": k.get("date") or k.get("datetime") or k.get("time"),
                         "open": float(k.get("open") or k["close"]), "high": float(k.get("high") or k["close"]),
                         "low": float(k.get("low") or k["close"]), "close": float(k.get("adj close") or k["close"])})
        except (KeyError, ValueError, TypeError):
            continue
    if len(bars) < 3:
        raise ValueError("Need at least 3 rows with a date and close column.")
    if bars[0]["date"] and bars[-1]["date"] and bars[0]["date"] > bars[-1]["date"]:
        bars.reverse()  # many sources are newest-first
    return bars


def load_strategy(path):
    spec = importlib.util.spec_from_file_location("strategy", path)
    mod = importlib.util.module_from_spec(spec)
    spec.loader.exec_module(mod)
    if not hasattr(mod, "signals"):
        raise ValueError(f"{path} must define signals(bars)")
    return mod.signals


def get_signals(fn, bars):
    s = list(fn([dict(b) for b in bars]))
    if len(s) != len(bars):
        raise ValueError(f"signals() returned {len(s)} values for {len(bars)} bars")
    return [float(x or 0) for x in s]


def lookahead_check(fn, bars, samples=60, min_history=2):
    """Returns the list of bar indexes where the signal changed once future data was removed."""
    full = get_signals(fn, bars)
    n = len(bars)
    step = max(1, (n - min_history) // samples)
    bad = []
    for t in range(min_history, n - 1, step):
        cut = get_signals(fn, bars[: t + 1])
        if not math.isclose(cut[t], full[t], abs_tol=1e-12):
            bad.append(t)
    return bad


def simulate(bars, pos, fee_bps=0.0, slippage_bps=0.0):
    """Equity curve and stats. Cost is charged on every change in position size."""
    cost_rate = (fee_bps + slippage_bps) / 10000.0
    equity, peak, max_dd, trades, prev = 1.0, 1.0, 0.0, 0, 0.0
    curve = [1.0]
    for t in range(len(bars) - 1):
        p = pos[t]
        change = abs(p - prev)
        if change:
            trades += 1
            equity *= 1 - cost_rate * change
        r = bars[t + 1]["close"] / bars[t]["close"] - 1
        equity *= 1 + p * r
        prev = p
        peak = max(peak, equity)
        max_dd = max(max_dd, 1 - equity / peak)
        curve.append(equity)
    return {"return_pct": round((equity - 1) * 100, 2), "max_drawdown_pct": round(max_dd * 100, 2),
            "position_changes": trades, "curve": curve}


def buy_and_hold(bars):
    return round((bars[-1]["close"] / bars[0]["close"] - 1) * 100, 2)


def run_checks(fn, bars, fee_bps=5.0, slippage_bps=5.0, split=0.7):
    pos = get_signals(fn, bars)
    leaks = lookahead_check(fn, bars)
    gross = simulate(bars, pos)
    net = simulate(bars, pos, fee_bps, slippage_bps)
    k = max(2, int(len(bars) * split))
    ins = simulate(bars[:k], pos[:k], fee_bps, slippage_bps)
    oos = simulate(bars[k - 1:], pos[k - 1:], fee_bps, slippage_bps)
    warnings = []
    if leaks:
        warnings.append(f"LOOKAHEAD: the signal changed at {len(leaks)} sampled bar(s) when future data was removed "
                        f"(first at {bars[leaks[0]]['date']}). Results are not valid.")
    if gross["return_pct"] > 0 and net["return_pct"] <= 0:
        warnings.append("COSTS: profitable before costs, losing after costs.")
    elif gross["return_pct"] > 0 and net["return_pct"] < gross["return_pct"] * 0.5:
        warnings.append("COSTS: costs eat more than half of the gross return.")
    if ins["return_pct"] > 0 and oos["return_pct"] <= 0:
        warnings.append("OUT-OF-SAMPLE: profitable in the first part, not in the part it was not tuned on. Possible overfitting.")
    if net["position_changes"] < 10:
        warnings.append(f"FEW TRADES: only {net['position_changes']} position changes. Too few to trust.")
    for d in (gross, net, ins, oos):
        d.pop("curve")
    return {"bars": len(bars), "from": bars[0]["date"], "to": bars[-1]["date"],
            "fee_bps": fee_bps, "slippage_bps": slippage_bps,
            "lookahead_bars": [bars[i]["date"] for i in leaks],
            "gross": gross, "net": net, "in_sample": ins, "out_of_sample": oos,
            "buy_and_hold_pct": buy_and_hold(bars), "warnings": warnings,
            "verdict": "FAIL" if leaks else ("WARN" if warnings else "PASS"), "disclaimer": DISCLAIMER}


def format_report(r):
    lines = [f"honest-backtest: {r['verdict']}", f"{r['bars']} bars, {r['from']} to {r['to']}, "
             f"costs {r['fee_bps']}+{r['slippage_bps']} bps per position change", "",
             f"  before costs     {r['gross']['return_pct']:>8}%",
             f"  after costs      {r['net']['return_pct']:>8}%   max drawdown {r['net']['max_drawdown_pct']}%   changes {r['net']['position_changes']}",
             f"  in-sample        {r['in_sample']['return_pct']:>8}%",
             f"  out-of-sample    {r['out_of_sample']['return_pct']:>8}%",
             f"  buy and hold     {r['buy_and_hold_pct']:>8}%", ""]
    lines += [f"! {w}" for w in r["warnings"]] or ["No warnings."]
    lines += ["", r["disclaimer"]]
    return "\n".join(lines)


def main(argv=None):
    ap = argparse.ArgumentParser(description=__doc__, formatter_class=argparse.RawDescriptionHelpFormatter)
    ap.add_argument("strategy")
    ap.add_argument("prices")
    ap.add_argument("--fee-bps", type=float, default=5.0)
    ap.add_argument("--slippage-bps", type=float, default=5.0)
    ap.add_argument("--split", type=float, default=0.7)
    ap.add_argument("--json", action="store_true")
    a = ap.parse_args(argv)
    r = run_checks(load_strategy(a.strategy), load_csv(a.prices), a.fee_bps, a.slippage_bps, a.split)
    print(json.dumps(r, indent=2) if a.json else format_report(r))
    return 2 if r["verdict"] == "FAIL" else 0


if __name__ == "__main__":
    sys.exit(main())
