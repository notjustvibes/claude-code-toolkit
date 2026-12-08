import os
import sys
import unittest

HERE = os.path.dirname(os.path.abspath(__file__))
sys.path.insert(0, HERE)
import filings  # noqa: E402

TICKERS = {"0": {"cik_str": 320193, "ticker": "AAPL", "title": "Apple Inc."},
           "1": {"cik_str": 789019, "ticker": "MSFT", "title": "MICROSOFT CORP"},
           "2": {"cik_str": 1, "ticker": "APLE", "title": "Apple Hospitality REIT, Inc."}}
SUBS = {"cik": "0000320193", "name": "Apple Inc.", "filings": {"recent": {
    "accessionNumber": ["0000320193-25-000079", "0000320193-25-000071"],
    "form": ["10-K", "8-K"], "filingDate": ["2025-10-31", "2025-10-30"], "reportDate": ["2025-09-27", "2025-10-30"],
    "primaryDocument": ["aapl-20250927.htm", "aapl-8k.htm"], "primaryDocDescription": ["10-K", "8-K"]}}}


class FilingsTest(unittest.TestCase):
    def test_ticker_exact_first(self):
        self.assertEqual(filings.find_company("aapl", TICKERS), [{"cik": 320193, "ticker": "AAPL", "name": "Apple Inc."}])

    def test_name_search(self):
        self.assertEqual(len(filings.find_company("apple", TICKERS)), 2)

    def test_recent_filings_filter_and_url(self):
        r = filings.recent_filings(SUBS, forms=["10-K"])
        self.assertEqual(len(r["filings"]), 1)
        self.assertEqual(r["filings"][0]["url"],
                         "https://www.sec.gov/Archives/edgar/data/320193/000032019325000079/aapl-20250927.htm")

    def test_html_to_text(self):
        t = filings.html_to_text("<html><head><title>x</title></head><body><p>Revenue&nbsp;rose</p><script>bad()</script><div>Risk</div></body></html>")
        self.assertIn("Revenue rose", t)
        self.assertNotIn("bad()", t)
        self.assertTrue(filings.html_to_text("a" * 100, max_chars=10).startswith("a" * 10))

    def test_user_agent_required(self):
        old = os.environ.pop("SEC_USER_AGENT", None)
        try:
            with self.assertRaises(ValueError):
                filings.user_agent()
        finally:
            if old:
                os.environ["SEC_USER_AGENT"] = old


if __name__ == "__main__":
    unittest.main()
