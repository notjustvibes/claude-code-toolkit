import asyncio
import json
import os
import sys
import tempfile
import unittest

HERE = os.path.dirname(os.path.abspath(__file__))
sys.path.insert(0, HERE)
try:
    from mcp import Client
    from server import make_server
    HAVE_MCP = True
except ModuleNotFoundError as e:
    if e.name != "mcp":
        raise
    HAVE_MCP = False

from test_filings import SUBS, TICKERS  # noqa: E402


def fake_fetch(url):
    if url.endswith("company_tickers.json"):
        return json.dumps(TICKERS)
    if "submissions" in url:
        return json.dumps(SUBS)
    return "<p>Net sales increased</p>"


def call(server, name, args=None):
    async def go():
        async with Client(server) as c:
            if name == "__list__":
                return sorted(t.name for t in (await c.list_tools()).tools)
            return await c.call_tool(name, args or {})
    return asyncio.run(go())


def text(r):
    return r.content[0].text


@unittest.skipUnless(HAVE_MCP, "mcp package not installed")
class ServerTest(unittest.TestCase):
    def setUp(self):
        self.d = tempfile.mkdtemp()
        self.server = make_server(os.path.join(self.d, "j.db"), fetch=fake_fetch)

    def test_tools(self):
        self.assertEqual(call(self.server, "__list__"), ["find_company", "import_fx_rates", "import_trades", "journal_stats",
                                                         "list_filings", "list_round_trips", "open_positions", "read_filing"])

    def test_journal_flow(self):
        p = os.path.join(self.d, "t.csv")
        with open(p, "w") as f:
            f.write("date,symbol,side,quantity,price,fee\n2025-01-02,AAPL,buy,1,100,0\n2025-01-03,AAPL,sell,1,90,0\n")
        self.assertIn('"added": 2', text(call(self.server, "import_trades", {"csv_path": p})))
        stats = json.loads(text(call(self.server, "journal_stats")))
        self.assertEqual(stats["total_pnl"], -10)

    def test_missing_file_is_clear_error(self):
        r = call(self.server, "import_trades", {"csv_path": "/nope.csv"})
        self.assertTrue(r.is_error)

    def test_filings_flow(self):
        self.assertIn("320193", text(call(self.server, "find_company", {"query": "AAPL"})))
        self.assertIn("10-K", text(call(self.server, "list_filings", {"cik": 320193})))
        self.assertIn("Net sales", text(call(self.server, "read_filing", {"url": "https://www.sec.gov/x.htm"})))
        self.assertTrue(call(self.server, "read_filing", {"url": "https://evil.example/x"}).is_error)


if __name__ == "__main__":
    unittest.main()
