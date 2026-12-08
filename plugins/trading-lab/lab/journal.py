"""Trade journal: import broker CSV exports into SQLite, match round trips (FIFO), answer questions.

Supported CSV layouts (detected from the header):
  - generic:  date, symbol, side (buy/sell), quantity, price, fee [, currency]
  - ibkr:     Interactive Brokers Flex/activity export: Symbol, DateTime|TradeDate, Quantity (+/-),
              TradePrice|T. Price, IBCommission|Comm/Fee, Buy/Sell (optional), CurrencyPrimary|Currency
Duplicates are skipped, so importing the same file twice is safe.
Not investment or tax advice.
"""
import csv
import hashlib
import os
import sqlite3
from collections import defaultdict, deque
from datetime import datetime

SCHEMA = """
CREATE TABLE IF NOT EXISTS fills (
  id TEXT PRIMARY KEY, date TEXT NOT NULL, symbol TEXT NOT NULL, qty REAL NOT NULL,
  price REAL NOT NULL, fee REAL NOT NULL DEFAULT 0, currency TEXT NOT NULL DEFAULT 'USD', source TEXT
);
CREATE TABLE IF NOT EXISTS fx (date TEXT NOT NULL, currency TEXT NOT NULL, rate REAL NOT NULL, PRIMARY KEY (date, currency));
"""


def _num(s):
    s = str(s or "").replace(",", "").strip()
    return float(s) if s else 0.0


def _date(s):
    s = str(s).strip().replace(";", " ")
    for fmt in ("%Y-%m-%d %H:%M:%S", "%Y-%m-%d, %H:%M:%S", "%Y%m%d %H%M%S", "%Y-%m-%d", "%Y%m%d", "%d/%m/%Y", "%m/%d/%Y %H:%M", "%d.%m.%Y"):
        try:
            return datetime.strptime(s, fmt).strftime("%Y-%m-%d %H:%M:%S")
        except ValueError:
            pass
    raise ValueError(f"Unrecognized date: {s!r}")


def parse_csv(path):
    with open(path, newline="", encoding="utf-8-sig") as f:
        rows = list(csv.DictReader(f))
    if not rows:
        return []
    keys = {k.strip().lower(): k for k in rows[0].keys() if k}
    out = []

    def g(r, *names):
        for n in names:
            if n in keys and r.get(keys[n]) not in (None, ""):
                return r[keys[n]]
        return None

    for r in rows:
        sym = g(r, "symbol", "ticker")
        when = g(r, "datetime", "date/time", "tradedate", "trade date", "date")
        if not sym or not when or sym.lower().startswith("total"):
            continue
        qty = _num(g(r, "quantity", "qty", "shares"))
        side = (g(r, "buy/sell", "side", "action") or "").strip().lower()
        if side.startswith("s") and qty > 0:
            qty = -qty
        if side.startswith("b") and qty < 0:
            qty = -qty
        price = _num(g(r, "tradeprice", "t. price", "price"))
        fee = abs(_num(g(r, "ibcommission", "comm/fee", "commission", "fee", "fees")))
        cur = (g(r, "currencyprimary", "currency") or "USD").strip().upper()
        if not qty or not price:
            continue
        out.append({"date": _date(when), "symbol": sym.strip().upper(), "qty": qty, "price": price, "fee": fee, "currency": cur})
    return out


class Journal:
    def __init__(self, path):
        self.path = path
        d = os.path.dirname(path)
        if d:
            os.makedirs(d, exist_ok=True)
        self.db = sqlite3.connect(path, check_same_thread=False)  # MCP may call tools from worker threads
        self.db.executescript(SCHEMA)

    def import_csv(self, path):
        fills = parse_csv(path)
        added = 0
        for i, f in enumerate(fills):
            # Same fill twice in one file is allowed (two real fills); count it so re-imports still dedupe.
            nth = sum(1 for x in fills[:i] if x == f)
            key = f"{f['date']}|{f['symbol']}|{f['qty']}|{f['price']}|{nth}"
            fid = hashlib.sha1(key.encode()).hexdigest()[:16]
            cur = self.db.execute("INSERT OR IGNORE INTO fills VALUES (?,?,?,?,?,?,?,?)",
                                  (fid, f["date"], f["symbol"], f["qty"], f["price"], f["fee"], f["currency"], os.path.basename(path)))
            added += cur.rowcount
        self.db.commit()
        return {"read": len(fills), "added": added, "skipped_duplicates": len(fills) - added}

    def import_fx(self, path, currency):
        """CSV with date,rate: how many units of your home currency one unit of `currency` was worth that day."""
        n = 0
        with open(path, newline="", encoding="utf-8-sig") as f:
            for r in csv.DictReader(f):
                k = {a.strip().lower(): b for a, b in r.items() if a}
                self.db.execute("INSERT OR REPLACE INTO fx VALUES (?,?,?)", (_date(k["date"])[:10], currency.upper(), _num(k["rate"])))
                n += 1
        self.db.commit()
        return {"rates": n}

    def _rate(self, day, currency):
        row = self.db.execute("SELECT rate FROM fx WHERE currency=? AND date<=? ORDER BY date DESC LIMIT 1", (currency, day)).fetchone()
        return row[0] if row else None

    def round_trips(self):
        """FIFO matching of opening and closing fills, long and short."""
        lots = defaultdict(deque)  # symbol -> deque of [qty, price, fee_per_unit, date, currency]
        trips = []
        for date, sym, qty, price, fee, cur in self.db.execute(
                "SELECT date, symbol, qty, price, fee, currency FROM fills ORDER BY date, rowid"):
            fee_unit = fee / abs(qty)
            q = qty
            while q and lots[sym] and (lots[sym][0][0] > 0) != (q > 0):
                lot = lots[sym][0]
                m = min(abs(q), abs(lot[0]))
                direction = 1 if lot[0] > 0 else -1
                pnl = direction * m * (price - lot[1]) - m * (fee_unit + lot[2])
                days = (datetime.fromisoformat(date) - datetime.fromisoformat(lot[3])).total_seconds() / 86400
                trips.append({"symbol": sym, "side": "long" if direction > 0 else "short", "qty": m,
                              "open_date": lot[3], "close_date": date, "open_price": lot[1], "close_price": price,
                              "pnl": round(pnl, 4), "currency": cur, "held_days": round(days, 3)})
                lot[0] -= direction * m
                q += direction * m
                if abs(lot[0]) < 1e-12:
                    lots[sym].popleft()
            if abs(q) > 1e-12:
                lots[sym].append([q, price, fee_unit, date, cur])
        for t in trips:
            r = self._rate(t["close_date"][:10], t["currency"])
            t["pnl_home"] = round(t["pnl"] * r, 4) if r is not None else None
        return trips

    def open_positions(self):
        net = defaultdict(float)
        for sym, qty in self.db.execute("SELECT symbol, qty FROM fills"):
            net[sym] += qty
        return {s: round(q, 8) for s, q in net.items() if abs(q) > 1e-9}

    def stats(self, symbol=None, max_held_days=None, min_held_days=None, since=None, until=None):
        ts = self.round_trips()
        if symbol:
            ts = [t for t in ts if t["symbol"] == symbol.upper()]
        if max_held_days is not None:
            ts = [t for t in ts if t["held_days"] <= max_held_days]
        if min_held_days is not None:
            ts = [t for t in ts if t["held_days"] >= min_held_days]
        if since:
            ts = [t for t in ts if t["close_date"] >= since]
        if until:
            ts = [t for t in ts if t["close_date"] <= until + " 23:59:59"]
        wins = [t["pnl"] for t in ts if t["pnl"] > 0]
        losses = [t["pnl"] for t in ts if t["pnl"] <= 0]
        res = {"round_trips": len(ts), "wins": len(wins), "losses": len(losses),
               "win_rate_pct": round(100 * len(wins) / len(ts), 1) if ts else None,
               "total_pnl": round(sum(t["pnl"] for t in ts), 2),
               "avg_win": round(sum(wins) / len(wins), 2) if wins else None,
               "avg_loss": round(sum(losses) / len(losses), 2) if losses else None,
               "profit_factor": round(sum(wins) / -sum(losses), 2) if wins and losses and sum(losses) else None,
               "currencies": sorted({t["currency"] for t in ts}),
               "note": "Not investment or tax advice."}
        home = [t["pnl_home"] for t in ts]
        if ts and all(h is not None for h in home):
            res["total_pnl_home_currency"] = round(sum(home), 2)
        return res
