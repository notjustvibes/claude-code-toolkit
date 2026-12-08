import math
import os
import subprocess
import sys
import tempfile
import unittest

HERE = os.path.dirname(os.path.abspath(__file__))
sys.path.insert(0, HERE)
import backtest_checks as bc  # noqa: E402


def make_bars(n=300):
    # deterministic wavy price series
    return [{"date": f"2024-{1 + i // 28:02d}-{1 + i % 28:02d}" if i < 336 else str(i),
             "open": 0, "high": 0, "low": 0, "close": 100 + 10 * math.sin(i / 9) + i * 0.05} for i in range(n)]


def cheater(bars):  # peeks at tomorrow's close
    return [1 if t + 1 < len(bars) and bars[t + 1]["close"] > bars[t]["close"] else 0 for t in range(len(bars))]


def sma_cross(bars, fast=5, slow=20):
    closes = [b["close"] for b in bars]
    out = []
    for t in range(len(bars)):
        if t + 1 < slow:
            out.append(0)
            continue
        f = sum(closes[t + 1 - fast:t + 1]) / fast
        s = sum(closes[t + 1 - slow:t + 1]) / slow
        out.append(1 if f > s else 0)
    return out


class BacktestTest(unittest.TestCase):
    def test_cheater_is_caught(self):
        r = bc.run_checks(cheater, make_bars())
        self.assertEqual(r["verdict"], "FAIL")
        self.assertTrue(r["lookahead_bars"])
        self.assertGreater(r["gross"]["return_pct"], 100)  # the lie looks amazing

    def test_honest_strategy_has_no_lookahead(self):
        r = bc.run_checks(sma_cross, make_bars())
        self.assertEqual(r["lookahead_bars"], [])
        self.assertNotEqual(r["verdict"], "FAIL")

    def test_costs_reduce_return(self):
        bars = make_bars()
        pos = sma_cross(bars)
        self.assertLess(bc.simulate(bars, pos, 20, 20)["return_pct"], bc.simulate(bars, pos)["return_pct"])

    def test_simulate_known_values(self):
        bars = [{"close": c, "date": str(i)} for i, c in enumerate([100, 110, 99])]
        r = bc.simulate(bars, [1, 1, 0])
        self.assertAlmostEqual(r["return_pct"], -1.0)
        self.assertAlmostEqual(r["max_drawdown_pct"], 10.0)
        self.assertEqual(r["position_changes"], 1)

    def test_wrong_length_signals(self):
        with self.assertRaises(ValueError):
            bc.get_signals(lambda b: [0], make_bars(10))

    def test_cli_and_csv(self):
        with tempfile.TemporaryDirectory() as d:
            csvp = os.path.join(d, "p.csv")
            with open(csvp, "w") as f:
                f.write("Date,Open,High,Low,Close\n")
                for b in reversed(make_bars(120)):  # newest first, like many downloads
                    f.write(f"{b['date']},1,1,1,{b['close']}\n")
            sp = os.path.join(d, "s.py")
            with open(sp, "w") as f:
                f.write("def signals(bars):\n    return [1 if t+1 < len(bars) and bars[t+1]['close'] > bars[t]['close'] else 0 for t in range(len(bars))]\n")
            r = subprocess.run([sys.executable, os.path.join(HERE, "backtest_checks.py"), sp, csvp], capture_output=True, text=True)
            self.assertEqual(r.returncode, 2, r.stderr)
            self.assertIn("LOOKAHEAD", r.stdout)
            self.assertIn("Not investment advice", r.stdout)
            self.assertEqual(bc.load_csv(csvp)[0]["date"], make_bars(120)[0]["date"])


if __name__ == "__main__":
    unittest.main()
