import os
import sys
import tempfile
import unittest

HERE = os.path.dirname(os.path.abspath(__file__))
sys.path.insert(0, HERE)
from journal import Journal, parse_csv  # noqa: E402

GENERIC = """date,symbol,side,quantity,price,fee,currency
2025-01-02,AAPL,buy,10,100,1,USD
2025-01-02,AAPL,buy,10,110,1,USD
2025-01-05,AAPL,sell,15,120,1.5,USD
2025-01-06,TSLA,sell,5,200,1,USD
2025-01-06,TSLA,buy,5,190,1,USD
"""
IBKR = """Symbol,DateTime,Quantity,TradePrice,IBCommission,CurrencyPrimary
MSFT,"2025-02-03, 10:00:00",4,400,-1,USD
MSFT,"2025-02-10, 15:30:00",-4,380,-1,USD
Total,,,,,
"""


class JournalTest(unittest.TestCase):
    def setUp(self):
        self.tmp = tempfile.TemporaryDirectory()
        self.j = Journal(os.path.join(self.tmp.name, "j.db"))
        self.gp = self._w("g.csv", GENERIC)
        self.ip = self._w("i.csv", IBKR)

    def tearDown(self):
        self.j.db.close()
        self.tmp.cleanup()

    def _w(self, name, text):
        p = os.path.join(self.tmp.name, name)
        with open(p, "w") as f:
            f.write(text)
        return p

    def test_parse_ibkr_signs_and_fees(self):
        rows = parse_csv(self.ip)
        self.assertEqual(len(rows), 2)
        self.assertEqual(rows[1]["qty"], -4)
        self.assertEqual(rows[0]["fee"], 1)

    def test_import_twice_is_idempotent(self):
        self.assertEqual(self.j.import_csv(self.gp)["added"], 5)
        self.assertEqual(self.j.import_csv(self.gp)["added"], 0)

    def test_fifo_and_short(self):
        self.j.import_csv(self.gp)
        trips = self.j.round_trips()
        aapl = [t for t in trips if t["symbol"] == "AAPL"]
        # 10 @100 then 5 @110 closed at 120; fees: 0.1/unit buy, 0.1/unit sell
        self.assertAlmostEqual(aapl[0]["pnl"], 10 * 20 - 10 * 0.2)
        self.assertAlmostEqual(aapl[1]["pnl"], 5 * 10 - 5 * 0.2)
        tsla = [t for t in trips if t["symbol"] == "TSLA"][0]
        self.assertEqual(tsla["side"], "short")
        self.assertAlmostEqual(tsla["pnl"], 5 * 10 - 5 * 0.4)
        self.assertEqual(self.j.open_positions(), {"AAPL": 5})

    def test_stats_filters(self):
        self.j.import_csv(self.gp)
        self.j.import_csv(self.ip)
        s = self.j.stats()
        self.assertEqual(s["round_trips"], 4)
        self.assertEqual(s["losses"], 1)
        self.assertEqual(self.j.stats(symbol="msft")["total_pnl"], -82.0)
        self.assertEqual(self.j.stats(max_held_days=1)["round_trips"], 1)  # TSLA same day

    def test_home_currency(self):
        self.j.import_csv(self.ip)
        fx = self._w("fx.csv", "date,rate\n2025-02-01,3.5\n2025-02-09,3.6\n")
        self.j.import_fx(fx, "USD")
        self.assertEqual(self.j.stats()["total_pnl_home_currency"], round(-82 * 3.6, 2))

    def test_bad_date(self):
        with self.assertRaises(ValueError):
            self.j.import_csv(self._w("b.csv", "date,symbol,side,quantity,price\nyesterday,X,buy,1,1\n"))


if __name__ == "__main__":
    unittest.main()
