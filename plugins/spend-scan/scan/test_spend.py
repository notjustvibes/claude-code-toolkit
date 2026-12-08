import os
import subprocess
import sys
import tempfile
import unittest
from datetime import date

HERE = os.path.dirname(os.path.abspath(__file__))
sys.path.insert(0, HERE)
import spend  # noqa: E402

US = """Date,Description,Amount
2025-01-03,NETFLIX.COM 866-579,-15.49
2025-01-05,WHOLE FOODS #123,-82.10
2025-01-15,PAYROLL ACME,3000.00
2025-02-03,NETFLIX.COM 866-579,-15.49
2025-02-07,UBER *TRIP,-23.00
2025-03-03,NETFLIX.COM 866-579,-15.49
2025-03-09,WHOLE FOODS #123,-64.00
"""
# Israeli card export: preamble lines, Hebrew headers, charges as positive numbers, Windows-1255
IL = """פירוט עסקאות לכרטיס 1234
,,,
תאריך עסקה,שם בית העסק,סכום עסקה,סכום חיוב
01/01/2025,ספוטיפיי,19.90,19.90
02/01/2025,שופרסל דיל,"1,250.40","1,250.40"
01/02/2025,ספוטיפיי,19.90,19.90
01/03/2025,ספוטיפיי,19.90,19.90
"""
EU = """Datum;Omschrijving;Debit;Credit
03.01.2025;ALBERT HEIJN 1234;45,20;
10.01.2025;Salary;;2.500,00
"""


class ParseTest(unittest.TestCase):
    def test_amounts(self):
        self.assertEqual(spend.parse_amount("1,250.40"), 1250.40)
        self.assertEqual(spend.parse_amount("1.250,40"), 1250.40)
        self.assertEqual(spend.parse_amount("45,20"), 45.20)
        self.assertEqual(spend.parse_amount("(12.00)"), -12.0)
        self.assertEqual(spend.parse_amount("₪ 19.90-"), -19.90)
        self.assertIsNone(spend.parse_amount(""))

    def test_dates(self):
        self.assertEqual(spend.parse_date("03.01.2025"), date(2025, 1, 3))
        self.assertEqual(spend.parse_date("2025-01-03"), date(2025, 1, 3))

    def test_merchant_key_ignores_numbers(self):
        self.assertEqual(spend.merchant_key("NETFLIX.COM 866-579"), spend.merchant_key("NETFLIX.COM 123-000"))


class FileTest(unittest.TestCase):
    def setUp(self):
        self.d = tempfile.TemporaryDirectory()

    def tearDown(self):
        self.d.cleanup()

    def w(self, name, text, enc="utf-8"):
        p = os.path.join(self.d.name, name)
        with open(p, "w", encoding=enc) as f:
            f.write(text)
        return p

    def test_us_bank(self):
        txs = spend.normalize_sign(spend.load(self.w("us.csv", US))[0])
        r = spend.analyze(txs, spend.DEFAULT_RULES)
        self.assertEqual(r["total_in"], 3000.0)
        self.assertAlmostEqual(r["total_spent"], 15.49 * 3 + 82.10 + 23 + 64)
        self.assertEqual(r["recurring"][0]["period"], "monthly")
        self.assertAlmostEqual(r["recurring"][0]["per_year"], 15.49 * 12)
        self.assertEqual(len(r["recurring"]), 1)  # Whole Foods amounts differ too much

    def test_israeli_card_cp1255_with_preamble(self):
        txs, roles = spend.load(self.w("il.csv", IL, "cp1255"))
        self.assertEqual(roles["amount"], 3)  # prefers "סכום חיוב" (amount charged)
        txs = spend.normalize_sign(txs)
        r = spend.analyze(txs, spend.DEFAULT_RULES)
        self.assertEqual(r["by_category"]["Groceries"], 1250.40)
        self.assertEqual(r["recurring"][0]["merchant"], "ספוטיפיי")

    def test_debit_credit_semicolon(self):
        txs = spend.normalize_sign(spend.load(self.w("eu.csv", EU))[0])
        self.assertEqual([t["amount"] for t in txs], [-45.20, 2500.0])

    def test_no_header_is_clear_error(self):
        with self.assertRaises(ValueError):
            spend.load(self.w("x.csv", "a,b\n1,2\n"))

    def test_cli_html_and_user_rules(self):
        rules = self.w("rules.json", '{"Groceries": ["albert heijn"], "Kids": ["uber"]}')
        out = os.path.join(self.d.name, "r.html")
        p = subprocess.run([sys.executable, os.path.join(HERE, "spend.py"), self.w("us.csv", US), self.w("eu.csv", EU),
                            "--rules", rules, "--html", out, "--json"], capture_output=True, text=True, check=True)
        self.assertIn('"Kids": 23.0', p.stdout)
        self.assertIn('"Groceries"', p.stdout)
        with open(out, encoding="utf-8") as f:
            self.assertIn("Recurring charges", f.read())


if __name__ == "__main__":
    unittest.main()
