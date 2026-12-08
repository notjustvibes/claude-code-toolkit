#!/usr/bin/env python3
"""price-watch: check web pages for a price drop or any change, and notify.

Usage:
  watch.py check [--config watches.json] [--force]   check every watch that is due
  watch.py add NAME URL [--below 99.90] [--change] [--pattern REGEX] [--every-hours 6]
  watch.py list

watches.json is a list of:
  {"name": "...", "url": "...", "mode": "price" | "change", "below": 99.9, "pattern": "optional regex with one group",
   "every_hours": 6}
State (last price / last hash / last check) is kept next to the config in .price-watch-state.json.

Polite by default: obeys robots.txt, identifies itself, and checks each page at most every `every_hours`.
Only watch pages whose terms allow automated access.
Notifications: printed, plus ntfy.sh if NTFY_TOPIC is set, plus a desktop notification on macOS/Linux if available.
"""
import argparse
import hashlib
import html
import json
import os
import re
import shutil
import subprocess
import sys
import time
import urllib.parse
import urllib.request
import urllib.robotparser

UA = "price-watch/0.1 (+https://github.com/notjustvibes/claude-code-toolkit)"
PRICE_PATTERNS = [
    r'"price"\s*:\s*"?([\d.,]+)"?',
    r'property="(?:og|product):price:amount"\s+content="([\d.,]+)"',
    r'content="([\d.,]+)"\s+property="(?:og|product):price:amount"',
    r'itemprop="price"[^>]*content="([\d.,]+)"',
    r'content="([\d.,]+)"[^>]*itemprop="price"',
]


def http_get(url, timeout=20):
    req = urllib.request.Request(url, headers={"User-Agent": UA, "Accept-Language": "en,*;q=0.5"})
    with urllib.request.urlopen(req, timeout=timeout) as r:
        return r.read().decode(r.headers.get_content_charset() or "utf-8", errors="replace")


def allowed_by_robots(url, get=http_get):
    p = urllib.parse.urlparse(url)
    robots_url = f"{p.scheme}://{p.netloc}/robots.txt"
    rp = urllib.robotparser.RobotFileParser()
    try:
        rp.parse(get(robots_url).splitlines())
    except Exception:
        return True  # no robots.txt (or unreachable) means no rules
    return rp.can_fetch(UA, url)


def to_number(s):
    s = s.strip()
    if "," in s and "." in s:
        s = s.replace(",", "") if s.rfind(".") > s.rfind(",") else s.replace(".", "").replace(",", ".")
    elif "," in s:
        s = s.replace(",", ".") if re.search(r",\d{1,2}$", s) else s.replace(",", "")
    return float(s)


def extract_price(page, pattern=None):
    pats = [pattern] if pattern else PRICE_PATTERNS
    for p in pats:
        m = re.search(p, page, re.I | re.S)
        if m:
            try:
                return to_number(m.group(1))
            except (ValueError, IndexError):
                continue
    return None


def visible_text(page):
    page = re.sub(r"(?is)<(script|style|noscript|svg)\b.*?</\1>", " ", page)
    page = re.sub(r"(?s)<[^>]+>", " ", page)
    return re.sub(r"\s+", " ", html.unescape(page)).strip()


def notify(title, message):
    print(f"NOTIFY: {title}: {message}")
    topic = os.environ.get("NTFY_TOPIC")
    if topic:
        try:
            urllib.request.urlopen(urllib.request.Request(f"https://ntfy.sh/{topic}", data=message.encode(),
                                                          headers={"Title": title}), timeout=10)
        except Exception as e:  # never fail the check because a notification failed
            print(f"(ntfy failed: {e})")
    if sys.platform == "darwin" and shutil.which("osascript"):
        subprocess.run(["osascript", "-e", f'display notification {json.dumps(message)} with title {json.dumps(title)}'], check=False)
    elif shutil.which("notify-send"):
        subprocess.run(["notify-send", title, message], check=False)


def check_one(w, state, get=http_get, now=None, force=False, notifier=notify):
    now = now or time.time()
    s = state.setdefault(w["name"], {})
    if not force and now - s.get("checked", 0) < w.get("every_hours", 6) * 3600:
        return {"name": w["name"], "status": "not due"}
    if not allowed_by_robots(w["url"], get):
        return {"name": w["name"], "status": "blocked by robots.txt", "error": True}
    try:
        page = get(w["url"])
    except Exception as e:
        return {"name": w["name"], "status": f"fetch failed: {e}", "error": True}
    s["checked"] = now
    if w.get("mode", "price") == "change":
        region = page
        if w.get("pattern"):
            m = re.search(w["pattern"], page, re.S)
            region = m.group(1) if m and m.groups() else (m.group(0) if m else "")
        h = hashlib.sha256(visible_text(region).encode()).hexdigest()
        first = "hash" not in s
        changed = not first and s["hash"] != h
        s["hash"] = h
        if changed:
            notifier(f"Changed: {w['name']}", w["url"])
        status = "baseline saved" if first else ("changed" if changed else "no change")
        return {"name": w["name"], "status": status, "alert": changed}
    price = extract_price(page, w.get("pattern"))
    if price is None:
        return {"name": w["name"], "status": "price not found (add a 'pattern')", "error": True}
    last = s.get("price")
    s["price"] = price
    s.setdefault("history", []).append([int(now), price])
    s["history"] = s["history"][-200:]
    below = w.get("below")
    hit = below is not None and price <= below and (last is None or last > below)
    dropped = last is not None and price < last
    if hit:
        notifier(f"Price alert: {w['name']}", f"{price:g} (target {below:g}) {w['url']}")
    elif dropped and below is None:
        notifier(f"Price drop: {w['name']}", f"{last:g} -> {price:g} {w['url']}")
    return {"name": w["name"], "status": "ok", "price": price, "last": last, "alert": hit or (dropped and below is None)}


def load_json(path, default):
    if not os.path.exists(path):
        return default
    with open(path, encoding="utf-8") as f:
        return json.load(f)


def save_json(path, data):
    tmp = path + ".tmp"
    with open(tmp, "w", encoding="utf-8") as f:
        json.dump(data, f, indent=2, ensure_ascii=False)
    os.replace(tmp, path)


def state_path(config):
    return os.path.join(os.path.dirname(os.path.abspath(config)), ".price-watch-state.json")


def main(argv=None):
    ap = argparse.ArgumentParser(description=__doc__, formatter_class=argparse.RawDescriptionHelpFormatter)
    ap.add_argument("cmd", choices=["check", "add", "list"])
    ap.add_argument("args", nargs="*")
    ap.add_argument("--config", default="watches.json")
    ap.add_argument("--force", action="store_true")
    ap.add_argument("--below", type=float)
    ap.add_argument("--change", action="store_true")
    ap.add_argument("--pattern")
    ap.add_argument("--every-hours", type=float, default=6)
    a = ap.parse_args(argv)
    watches = load_json(a.config, [])
    if a.cmd == "add":
        if len(a.args) != 2:
            ap.error("add needs NAME and URL")
        name, url = a.args
        if a.every_hours < 1:
            ap.error("--every-hours must be at least 1 (be polite to the site)")
        w = {"name": name, "url": url, "mode": "change" if a.change else "price", "every_hours": a.every_hours}
        if a.below is not None:
            w["below"] = a.below
        if a.pattern:
            w["pattern"] = a.pattern
        watches = [x for x in watches if x["name"] != name] + [w]
        save_json(a.config, watches)
        print(f"Added {name}. Run: watch.py check --config {a.config}")
        return 0
    st = load_json(state_path(a.config), {})
    if a.cmd == "list":
        for w in watches:
            s = st.get(w["name"], {})
            print(f"{w['name']}: {w.get('mode', 'price')} {w['url']} last={s.get('price', '-')}")
        return 0
    errors = 0
    for w in watches:
        r = check_one(w, st, force=a.force)
        errors += bool(r.get("error"))
        print(json.dumps(r, ensure_ascii=False))
    save_json(state_path(a.config), st)
    return 1 if errors else 0


if __name__ == "__main__":
    sys.exit(main())
