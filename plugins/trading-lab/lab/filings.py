"""SEC EDGAR filings: find a company, list recent filings, fetch a filing as plain text.

Uses the free, public EDGAR APIs. The SEC asks every client to send a User-Agent with a name and
contact email, and to stay under 10 requests per second. Set SEC_USER_AGENT, e.g.
  export SEC_USER_AGENT="Jane Doe jane@example.com"
"""
import html
import json
import os
import re
import time
import urllib.request

TICKERS_URL = "https://www.sec.gov/files/company_tickers.json"
SUBMISSIONS_URL = "https://data.sec.gov/submissions/CIK{cik:010d}.json"
ARCHIVE_URL = "https://www.sec.gov/Archives/edgar/data/{cik}/{acc}/{doc}"
_last = [0.0]


def user_agent():
    ua = os.environ.get("SEC_USER_AGENT", "").strip()
    if "@" not in ua:
        raise ValueError("Set SEC_USER_AGENT to 'Your Name your@email' (the SEC requires a contact in the User-Agent).")
    return ua


def fetch(url, opener=None):
    wait = 0.12 - (time.time() - _last[0])  # stay well under 10 req/s
    if wait > 0:
        time.sleep(wait)
    _last[0] = time.time()
    req = urllib.request.Request(url, headers={"User-Agent": user_agent(), "Accept-Encoding": "identity"})
    with (opener or urllib.request.urlopen)(req, timeout=30) as r:
        return r.read().decode("utf-8", errors="replace")


def find_company(query, tickers_json):
    data = json.loads(tickers_json) if isinstance(tickers_json, str) else tickers_json
    q = query.strip().lower()
    rows = list(data.values())
    exact = [r for r in rows if r["ticker"].lower() == q]
    if exact:
        return [{"cik": r["cik_str"], "ticker": r["ticker"], "name": r["title"]} for r in exact]
    hits = [r for r in rows if q in r["title"].lower()]
    return [{"cik": r["cik_str"], "ticker": r["ticker"], "name": r["title"]} for r in hits[:10]]


def recent_filings(submissions_json, forms=None, limit=20):
    data = json.loads(submissions_json) if isinstance(submissions_json, str) else submissions_json
    rec = data["filings"]["recent"]
    cik = int(data["cik"])
    out = []
    for i in range(len(rec["accessionNumber"])):
        form = rec["form"][i]
        if forms and form not in forms:
            continue
        acc = rec["accessionNumber"][i]
        doc = rec["primaryDocument"][i]
        out.append({"form": form, "filed": rec["filingDate"][i], "report_date": rec.get("reportDate", [""] * (i + 1))[i],
                    "description": rec.get("primaryDocDescription", [""] * (i + 1))[i], "accession": acc,
                    "url": ARCHIVE_URL.format(cik=cik, acc=acc.replace("-", ""), doc=doc)})
        if len(out) >= limit:
            break
    return {"company": data.get("name"), "cik": cik, "filings": out}


def html_to_text(doc, max_chars=60000):
    doc = re.sub(r"(?is)<(script|style|head)\b.*?</\1>", " ", doc)
    doc = re.sub(r"(?is)<ix:header>.*?</ix:header>", " ", doc)
    doc = re.sub(r"(?i)<br\s*/?>|</(p|div|tr|li|h\d)>", "\n", doc)
    doc = re.sub(r"(?s)<[^>]+>", " ", doc)
    doc = html.unescape(doc).replace("\xa0", " ")
    doc = re.sub(r"[ \t]+", " ", doc)
    doc = re.sub(r"\n\s*\n+", "\n\n", doc).strip()
    return doc if len(doc) <= max_chars else doc[:max_chars] + f"\n\n[truncated: {len(doc) - max_chars} more characters]"
