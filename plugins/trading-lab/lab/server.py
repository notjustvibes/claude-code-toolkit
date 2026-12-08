"""trading-lab MCP server: a local trade journal + SEC EDGAR filings.
Run: uv run --with mcp python server.py
Journal database: ~/.trading-lab/journal.db (override with TRADING_LAB_DB).
Not investment or tax advice: these tools report facts and your own numbers.
"""
import json
import os
import sys

sys.path.insert(0, os.path.dirname(os.path.abspath(__file__)))

from mcp.server import MCPServer  # noqa: E402
from mcp.server.mcpserver.exceptions import ToolError  # noqa: E402

import filings  # noqa: E402
from journal import Journal  # noqa: E402

DEFAULT_DB = os.path.expanduser(os.environ.get("TRADING_LAB_DB", "~/.trading-lab/journal.db"))


def make_server(db_path=DEFAULT_DB, fetch=None):
    j = Journal(db_path)
    fetch = fetch or filings.fetch
    mcp = MCPServer("trading-lab", instructions=(
        "A local trade journal and SEC filings reader. Report facts and the user's own numbers. "
        "Never give buy/sell recommendations, price predictions, or tax advice."))

    def safe(fn, *a, **k):
        try:
            return json.dumps(fn(*a, **k), ensure_ascii=False)
        except (ValueError, KeyError, FileNotFoundError, OSError) as e:
            raise ToolError(str(e))

    @mcp.tool()
    def import_trades(csv_path: str) -> str:
        """Imports a broker CSV export (generic or Interactive Brokers layout). Re-importing the same file is safe."""
        return safe(j.import_csv, os.path.expanduser(csv_path))

    @mcp.tool()
    def import_fx_rates(csv_path: str, currency: str) -> str:
        """Imports daily FX rates (CSV with date,rate) to convert P&L in `currency` into the user's home currency."""
        return safe(j.import_fx, os.path.expanduser(csv_path), currency)

    @mcp.tool()
    def journal_stats(symbol: str | None = None, max_held_days: float | None = None, min_held_days: float | None = None,
                      since: str | None = None, until: str | None = None) -> str:
        """Win rate, P&L, average win/loss and profit factor of closed round trips, with optional filters.
        Dates are YYYY-MM-DD and filter on the closing date."""
        return safe(j.stats, symbol, max_held_days, min_held_days, since, until)

    @mcp.tool()
    def list_round_trips(symbol: str | None = None, limit: int = 50) -> str:
        """Closed trades matched first-in-first-out, newest first."""
        def go():
            ts = j.round_trips()
            if symbol:
                ts = [t for t in ts if t["symbol"] == symbol.upper()]
            return list(reversed(ts))[:limit]
        return safe(go)

    @mcp.tool()
    def open_positions() -> str:
        """Net open quantity per symbol, from the imported fills."""
        return safe(j.open_positions)

    @mcp.tool()
    def find_company(query: str) -> str:
        """Finds a US-listed company's SEC CIK by ticker or name."""
        return safe(lambda: filings.find_company(query, fetch(filings.TICKERS_URL)))

    @mcp.tool()
    def list_filings(cik: int, forms: list[str] | None = None, limit: int = 20) -> str:
        """Recent SEC filings for a company (e.g. forms ["10-K", "10-Q", "8-K"]), with links."""
        return safe(lambda: filings.recent_filings(fetch(filings.SUBMISSIONS_URL.format(cik=cik)), forms, limit))

    @mcp.tool()
    def read_filing(url: str, max_chars: int = 60000) -> str:
        """Fetches a filing document from sec.gov and returns it as plain text (truncated to max_chars)."""
        if not url.startswith("https://www.sec.gov/"):
            raise ToolError("Only https://www.sec.gov/ URLs are allowed.")
        return safe(lambda: {"url": url, "text": filings.html_to_text(fetch(url), max_chars)})

    return mcp


if __name__ == "__main__":
    make_server().run()
