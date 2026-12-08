#!/usr/bin/env python3
"""spend-scan: where did the money go? Reads bank / credit card CSV exports, all local.

Usage: spend.py FILE.csv [FILE2.csv ...] [--rules rules.json] [--html report.html] [--json]

- Finds the header row, the date, description and amount columns by itself (English and Hebrew headers,
  one amount column or separate debit/credit columns, comma or semicolon, UTF-8 / Windows-1255 / Latin-1).
- Categorizes by keyword rules (built-in defaults + your rules.json: {"Category": ["keyword", ...]}).
- Finds recurring charges (subscriptions): same merchant, about monthly or yearly, similar amount.
Nothing is sent anywhere. Not financial advice.
"""
import argparse
import csv
import html
import io
import json
import re
import statistics
import sys
from collections import defaultdict
from datetime import datetime

DATE_FORMATS = ["%Y-%m-%d", "%d/%m/%Y", "%d/%m/%y", "%m/%d/%Y", "%d.%m.%Y", "%d-%m-%Y", "%Y/%m/%d", "%d.%m.%y", "%Y%m%d"]
DATE_WORDS = ["date", "transaction date", "posted", "תאריך", "תאריך עסקה", "תאריך רכישה", "fecha", "datum"]
DESC_WORDS = ["description", "merchant", "payee", "details", "name", "memo", "תיאור", "שם בית העסק", "בית עסק", "פרטים", "הפעולה"]
AMOUNT_WORDS = ["amount", "sum", "value", "סכום", "סכום חיוב", "סכום עסקה", "סכום החיוב", "importe", "betrag"]
DEBIT_WORDS = ["debit", "withdrawal", "money out", "חובה", "בחובה"]
CREDIT_WORDS = ["credit", "deposit", "money in", "זכות", "בזכות"]

DEFAULT_RULES = {
    "Subscriptions & software": ["netflix", "spotify", "apple.com", "itunes", "google", "youtube", "disney", "hbo", "openai",
                                 "anthropic", "claude", "chatgpt", "adobe", "microsoft", "dropbox", "notion", "canva", "elevenlabs",
                                 "github", "icloud", "prime video", "audible", "patreon"],
    "Groceries": ["supermarket", "grocery", "whole foods", "trader joe", "aldi", "lidl", "tesco", "walmart", "costco",
                  "שופרסל", "רמי לוי", "ויקטורי", "יוחננוף", "מגה", "טיב טעם", "אושר עד", "קרפור"],
    "Eating out": ["restaurant", "cafe", "coffee", "starbucks", "mcdonald", "pizza", "burger", "wolt", "uber eats", "doordash",
                   "deliveroo", "תן ביס", "מסעדה", "קפה", "ארומה", "פיצה"],
    "Transport": ["uber", "lyft", "taxi", "gett", "fuel", "gas station", "shell", "parking", "rav-kav", "רב קו", "פז", "סונול",
                  "דלק", "דור אלון", "חניה", "פנגו", "סלופארק"],
    "Shopping": ["amazon", "aliexpress", "ebay", "shein", "temu", "ikea", "zara", "h&m"],
    "Bills & utilities": ["electric", "water", "internet", "phone", "mobile", "insurance", "חשמל", "מים", "ארנונה", "בזק",
                          "פרטנר", "סלקום", "הוט", "פלאפון", "ביטוח"],
    "Health": ["pharmacy", "clinic", "doctor", "dental", "סופר-פארם", "סופר פארם", "מכבי", "כללית", "מאוחדת", "לאומית"],
    "Cash & transfers": ["atm", "cash", "transfer", "bit ", "paybox", "משיכה", "העברה", "ביט", "פייבוקס"],
}


def read_text(path):
    with open(path, "rb") as f:
        raw = f.read()
    for enc in ("utf-8-sig", "cp1255", "latin-1"):
        try:
            return raw.decode(enc)
        except UnicodeDecodeError:
            continue
    return raw.decode("utf-8", errors="replace")


def parse_date(s):
    s = (s or "").strip()
    for fmt in DATE_FORMATS:
        try:
            return datetime.strptime(s, fmt).date()
        except ValueError:
            pass
    return None


def parse_amount(s):
    s = (s or "").strip().replace("‏", "").replace("‎", "")
    if not s:
        return None
    neg = s.startswith("(") and s.endswith(")") or s.endswith("-") or s.startswith("-")
    s = re.sub(r"[^\d,.]", "", s)
    if not s:
        return None
    if "," in s and "." in s:
        s = s.replace(",", "") if s.rfind(".") > s.rfind(",") else s.replace(".", "").replace(",", ".")
    elif "," in s:
        s = s.replace(",", ".") if re.search(r",\d{2}$", s) and s.count(",") == 1 else s.replace(",", "")
    try:
        v = float(s)
    except ValueError:
        return None
    return -v if neg else v


def _match(header, words):
    h = header.strip().lower()
    return any(h == w or w in h for w in words)


def detect(rows):
    """Find the header row and column roles. Returns (header_index, roles dict)."""
    for i, row in enumerate(rows[:40]):
        cells = [c.strip() for c in row]
        date_col = next((j for j, c in enumerate(cells) if _match(c, DATE_WORDS)), None)
        if date_col is None:
            continue
        roles = {"date": date_col}
        roles["desc"] = next((j for j, c in enumerate(cells) if j != date_col and _match(c, DESC_WORDS)), None)
        debit = next((j for j, c in enumerate(cells) if _match(c, DEBIT_WORDS)), None)
        credit = next((j for j, c in enumerate(cells) if _match(c, CREDIT_WORDS)), None)
        amount = [j for j, c in enumerate(cells) if j != date_col and _match(c, AMOUNT_WORDS)]
        if debit is not None and credit is not None:
            roles["debit"], roles["credit"] = debit, credit
        elif amount:
            roles["amount"] = amount[-1] if any("חיוב" in cells[j] for j in amount[-1:]) else amount[0]
        else:
            continue
        if roles["desc"] is None:
            used = set(roles.values())
            roles["desc"] = next((j for j in range(len(cells)) if j not in used), None)
        return i, roles
    raise ValueError("Couldn't find a header row with a date column and an amount (or debit/credit) column.")


def load(path):
    text = read_text(path)
    try:
        dialect = csv.Sniffer().sniff(text[:4096], delimiters=",;\t|")
    except csv.Error:
        dialect = csv.excel
    rows = list(csv.reader(io.StringIO(text), dialect))
    hi, roles = detect(rows)
    out = []
    for row in rows[hi + 1:]:
        if len(row) <= roles["date"]:
            continue
        d = parse_date(row[roles["date"]])
        if not d:
            continue
        desc = row[roles["desc"]].strip() if roles["desc"] is not None and roles["desc"] < len(row) else ""
        if "amount" in roles:
            amt = parse_amount(row[roles["amount"]]) if roles["amount"] < len(row) else None
        else:
            deb = parse_amount(row[roles["debit"]]) if roles["debit"] < len(row) else None
            cre = parse_amount(row[roles["credit"]]) if roles["credit"] < len(row) else None
            amt = (cre or 0) - abs(deb or 0) if (deb or cre) else None
        if amt is None:
            continue
        out.append({"date": d, "description": desc, "amount": amt, "source": path})
    return out, roles


def normalize_sign(txs):
    """Make spending negative. Credit card exports usually list charges as positive numbers."""
    if txs and sum(1 for t in txs if t["amount"] > 0) > 0.8 * len(txs):
        for t in txs:
            t["amount"] = -t["amount"]
    return txs


def merchant_key(desc):
    d = desc.lower()
    d = re.sub(r"\d+|[*#/\\.,:;_-]+", " ", d)
    words = [w for w in d.split() if len(w) > 1][:3]
    return " ".join(words) or desc.strip().lower()


def categorize(desc, rules):
    d = desc.lower()
    for cat, words in rules.items():
        if any(w.lower() in d for w in words):
            return cat
    return "Other"


def find_recurring(txs):
    groups = defaultdict(list)
    for t in txs:
        if t["amount"] < 0:
            groups[merchant_key(t["description"])].append(t)
    out = []
    for key, items in groups.items():
        if len(items) < 2:
            continue
        items.sort(key=lambda t: t["date"])
        gaps = [(b["date"] - a["date"]).days for a, b in zip(items, items[1:])]
        amounts = [-t["amount"] for t in items]
        med_gap = statistics.median(gaps)
        mean_amt = statistics.mean(amounts)
        spread = (max(amounts) - min(amounts)) / mean_amt if mean_amt else 1
        if spread > 0.2:
            continue
        if 25 <= med_gap <= 35 and (len(items) >= 3 or all(25 <= g <= 35 for g in gaps)):
            period, per_year = "monthly", 12
        elif 6 <= med_gap <= 8 and len(items) >= 4:
            period, per_year = "weekly", 52
        elif 350 <= med_gap <= 380:
            period, per_year = "yearly", 1
        else:
            continue
        out.append({"merchant": items[-1]["description"], "period": period, "count": len(items),
                    "last_amount": round(amounts[-1], 2), "last_date": items[-1]["date"].isoformat(),
                    "per_year": round(amounts[-1] * per_year, 2)})
    return sorted(out, key=lambda r: -r["per_year"])


def analyze(txs, rules):
    by_cat, by_month, by_merchant = defaultdict(float), defaultdict(float), defaultdict(float)
    income = spend = 0.0
    for t in txs:
        t["category"] = categorize(t["description"], rules)
        if t["amount"] < 0:
            spend += -t["amount"]
            by_cat[t["category"]] += -t["amount"]
            by_month[t["date"].strftime("%Y-%m")] += -t["amount"]
            by_merchant[t["description"]] += -t["amount"]
        else:
            income += t["amount"]
    r2 = lambda d: {k: round(v, 2) for k, v in sorted(d.items(), key=lambda kv: -kv[1])}  # noqa: E731
    return {"transactions": len(txs),
            "from": min(t["date"] for t in txs).isoformat() if txs else None,
            "to": max(t["date"] for t in txs).isoformat() if txs else None,
            "total_spent": round(spend, 2), "total_in": round(income, 2),
            "by_category": r2(by_cat), "by_month": dict(sorted((k, round(v, 2)) for k, v in by_month.items())),
            "top_merchants": dict(list(r2(by_merchant).items())[:15]),
            "recurring": find_recurring(txs),
            "uncategorized_examples": sorted({t["description"] for t in txs if t["category"] == "Other" and t["amount"] < 0})[:20]}


def to_html(r):
    def bars(d):
        top = max(d.values()) if d else 1
        return "".join(f'<tr><td>{html.escape(k)}</td><td class="n">{v:,.2f}</td><td><div class="bar" style="width:{220 * v / top:.0f}px"></div></td></tr>'
                       for k, v in d.items())
    rec = "".join(f"<tr><td>{html.escape(x['merchant'])}</td><td>{x['period']}</td><td class='n'>{x['last_amount']:,.2f}</td>"
                  f"<td class='n'>{x['per_year']:,.2f}</td><td>{x['last_date']}</td></tr>" for x in r["recurring"])
    rec_year = sum(x["per_year"] for x in r["recurring"])
    return f"""<!doctype html><html><head><meta charset="utf-8"><title>spend-scan</title><style>
body{{font-family:system-ui,sans-serif;max-width:900px;margin:40px auto;padding:0 20px;color:#222}}
h1{{margin-bottom:0}} .sub{{color:#666;margin-top:4px}} table{{border-collapse:collapse;width:100%;margin:10px 0 30px}}
td,th{{padding:6px 8px;border-bottom:1px solid #eee;text-align:start;unicode-bidi:plaintext}} .n{{text-align:end;font-variant-numeric:tabular-nums}}
.bar{{height:12px;background:#7c3aed;border-radius:6px}} .kpi{{display:flex;gap:30px;margin:20px 0}} .kpi b{{font-size:28px;display:block}}
</style></head><body>
<h1>Where the money went</h1><p class="sub">{r['from']} to {r['to']} · {r['transactions']} transactions · generated locally by spend-scan · not financial advice</p>
<div class="kpi"><div><b>{r['total_spent']:,.2f}</b>spent</div><div><b>{r['total_in']:,.2f}</b>came in</div><div><b>{rec_year:,.2f}</b>recurring charges per year</div></div>
<h2>Recurring charges</h2><table><tr><th>Merchant</th><th>Every</th><th class="n">Last charge</th><th class="n">Per year</th><th>Last seen</th></tr>{rec or '<tr><td colspan=5>None found</td></tr>'}</table>
<h2>By category</h2><table>{bars(r['by_category'])}</table>
<h2>By month</h2><table>{bars(r['by_month'])}</table>
<h2>Top merchants</h2><table>{bars(r['top_merchants'])}</table>
</body></html>"""


def main(argv=None):
    ap = argparse.ArgumentParser(description=__doc__, formatter_class=argparse.RawDescriptionHelpFormatter)
    ap.add_argument("files", nargs="+")
    ap.add_argument("--rules")
    ap.add_argument("--html")
    ap.add_argument("--json", action="store_true")
    a = ap.parse_args(argv)
    rules = dict(DEFAULT_RULES)
    if a.rules:
        with open(a.rules, encoding="utf-8") as f:
            user = json.load(f)
        # user rules are checked first; same category name extends the defaults
        rules = {**user, **{k: user.get(k, []) + v for k, v in DEFAULT_RULES.items()}}
        rules = {k: rules[k] for k in list(user) + [k for k in DEFAULT_RULES if k not in user]}
    txs = []
    for f in a.files:
        loaded, _ = load(f)
        txs += normalize_sign(loaded)
    r = analyze(txs, rules)
    if a.html:
        with open(a.html, "w", encoding="utf-8") as f:
            f.write(to_html(r))
    if a.json:
        print(json.dumps(r, indent=2, ensure_ascii=False, default=str))
    else:
        print(f"{r['transactions']} transactions, {r['from']} to {r['to']}. Spent {r['total_spent']:,.2f}.")
        for x in r["recurring"]:
            print(f"  recurring: {x['merchant']} ({x['period']}) {x['last_amount']:,.2f} -> {x['per_year']:,.2f}/year")
        if a.html:
            print(f"Report: {a.html}")
    return 0


if __name__ == "__main__":
    sys.exit(main())
