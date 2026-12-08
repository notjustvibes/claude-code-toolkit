#!/usr/bin/env python3
"""carousel: Markdown -> carousel slides (HTML + PNG).

Usage: carousel.py post.md [--out DIR] [--brand brand.json] [--html-only]

Slides are separated by a line with only '---'. Supported per slide:
  # Title, ## Subtitle, paragraphs, - bullets, 1. numbers, **bold**, `code`,
  ```fenced code```, and > quote (rendered as a highlight box).
Rendering uses headless Chrome/Chromium (set CHROME_PATH if it is not found).
"""
import argparse
import html
import json
import os
import re
import shutil
import subprocess
import sys
import tempfile

DEFAULT_BRAND = {
    "width": 1080, "height": 1350,
    "background": "#0f0f14", "text": "#f2f2f7", "accent": "#a78bfa", "muted": "#8e8ea0",
    "code_background": "#1c1c26",
    "font": "'Inter', 'Heebo', 'Noto Sans Arabic', 'Noto Sans Hebrew', system-ui, sans-serif",
    "code_font": "'JetBrains Mono', 'Fira Code', Menlo, monospace",
    "handle": "", "show_counter": True, "base_font_px": 44,
}
RTL_CHARS = re.compile(r"[\u0590-\u05FF\u0600-\u06FF\u0750-\u077F\uFB1D-\uFDFF\uFE70-\uFEFF]")
LTR_CHARS = re.compile(r"[A-Za-z]")


def split_slides(md):
    parts = re.split(r"^\s*---\s*$", md, flags=re.M)
    return [p.strip() for p in parts if p.strip()]


def direction(text):
    no_code = re.sub(r"```.*?```|`[^`]*`", "", text, flags=re.S)
    return "rtl" if len(RTL_CHARS.findall(no_code)) > len(LTR_CHARS.findall(no_code)) else "ltr"


def inline(s):
    s = html.escape(s)
    s = re.sub(r"`([^`]+)`", r'<code dir="ltr">\1</code>', s)
    s = re.sub(r"\*\*(.+?)\*\*", r"<strong>\1</strong>", s)
    return s


def md_to_html(md):
    out, lines, i = [], md.splitlines(), 0
    while i < len(lines):
        line = lines[i]
        if line.startswith("```"):
            lang = line[3:].strip()
            code = []
            i += 1
            while i < len(lines) and not lines[i].startswith("```"):
                code.append(lines[i])
                i += 1
            out.append(f'<pre dir="ltr" data-lang="{html.escape(lang)}"><code>{html.escape(chr(10).join(code))}</code></pre>')
        elif line.startswith("## "):
            out.append(f"<h2>{inline(line[3:])}</h2>")
        elif line.startswith("# "):
            out.append(f"<h1>{inline(line[2:])}</h1>")
        elif line.startswith("> "):
            out.append(f'<div class="quote">{inline(line[2:])}</div>')
        elif re.match(r"^\s*([-*]|\d+\.)\s+", line):
            ordered = bool(re.match(r"^\s*\d+\.", line))
            items = []
            while i < len(lines) and re.match(r"^\s*([-*]|\d+\.)\s+", lines[i]):
                items.append(f"<li>{inline(re.sub(r'^\s*([-*]|\d+\.)\s+', '', lines[i]))}</li>")
                i += 1
            tag = "ol" if ordered else "ul"
            out.append(f"<{tag}>{''.join(items)}</{tag}>")
            continue
        elif line.strip():
            out.append(f"<p>{inline(line)}</p>")
        i += 1
    return "\n".join(out)


def slide_html(body_md, n, total, brand):
    b = {**DEFAULT_BRAND, **brand}
    d = direction(body_md)
    counter = f"{n}/{total}" if b["show_counter"] else ""
    return f"""<!doctype html><html lang="{'he' if d == 'rtl' else 'en'}" dir="{d}"><head><meta charset="utf-8"><style>
*{{box-sizing:border-box}}
html,body{{margin:0;width:{b['width']}px;height:{b['height']}px;overflow:hidden}}
body{{background:{b['background']};color:{b['text']};font-family:{b['font']};font-size:{b['base_font_px']}px;line-height:1.4;
  display:flex;flex-direction:column;justify-content:center;padding:110px 90px 150px}}
h1{{font-size:2.05em;line-height:1.15;margin:0 0 .45em;color:{b['text']}}}
h2{{font-size:1.25em;margin:0 0 .5em;color:{b['accent']}}}
p{{margin:0 0 .6em}} strong{{color:{b['accent']}}}
ul,ol{{margin:0 0 .6em;padding-inline-start:1.2em}} li{{margin:.25em 0}} li::marker{{color:{b['accent']}}}
code{{font-family:{b['code_font']};background:{b['code_background']};padding:.08em .3em;border-radius:8px;font-size:.85em;unicode-bidi:isolate}}
pre{{background:{b['code_background']};border-radius:20px;padding:34px 38px;font-size:.66em;line-height:1.5;white-space:pre-wrap;
  text-align:left;margin:.3em 0 .8em;border-inline-start:6px solid {b['accent']}}}
pre code{{background:none;padding:0;font-size:1em}}
.quote{{border:3px solid {b['accent']};border-radius:22px;padding:.6em .8em;margin:.3em 0 .6em;font-weight:600}}
footer{{position:absolute;bottom:60px;inset-inline:90px;display:flex;justify-content:space-between;color:{b['muted']};font-size:30px}}
</style></head><body>
{md_to_html(body_md)}
<footer><span dir="ltr">{html.escape(b["handle"])}</span><span dir="ltr">{counter}</span></footer>
</body></html>"""


def find_chrome():
    cands = [os.environ.get("CHROME_PATH"), "google-chrome", "google-chrome-stable", "chromium", "chromium-browser",
             "/Applications/Google Chrome.app/Contents/MacOS/Google Chrome",
             "/Applications/Chromium.app/Contents/MacOS/Chromium",
             r"C:\Program Files\Google\Chrome\Application\chrome.exe"]
    for c in cands:
        if c and (shutil.which(c) or os.path.exists(c)):
            return shutil.which(c) or c
    return None


def render_png(chrome, html_path, png_path, w, h):
    with tempfile.TemporaryDirectory() as profile:
        subprocess.run([chrome, "--headless=new", "--disable-gpu", "--no-sandbox", "--hide-scrollbars",
                        f"--user-data-dir={profile}", "--force-device-scale-factor=1",
                        f"--window-size={w},{h}", f"--screenshot={png_path}", "file://" + os.path.abspath(html_path)],
                       check=True, capture_output=True, timeout=60)


def build(md_text, out_dir, brand=None, html_only=False):
    brand = brand or {}
    b = {**DEFAULT_BRAND, **brand}
    slides = split_slides(md_text)
    if not slides:
        raise ValueError("No slides found. Separate slides with a line containing only ---")
    os.makedirs(out_dir, exist_ok=True)
    chrome = None if html_only else find_chrome()
    if not html_only and not chrome:
        raise RuntimeError("Chrome/Chromium not found. Install it or set CHROME_PATH, or use --html-only.")
    files = []
    for n, body in enumerate(slides, 1):
        hp = os.path.join(out_dir, f"slide{n}.html")
        with open(hp, "w", encoding="utf-8") as f:
            f.write(slide_html(body, n, len(slides), brand))
        files.append(hp)
        if chrome:
            pp = os.path.join(out_dir, f"slide{n}.png")
            render_png(chrome, hp, pp, b["width"], b["height"])
            files.append(pp)
    return files


def main(argv=None):
    ap = argparse.ArgumentParser(description=__doc__, formatter_class=argparse.RawDescriptionHelpFormatter)
    ap.add_argument("markdown")
    ap.add_argument("--out", default=None)
    ap.add_argument("--brand", default=None, help="JSON file with colors, font, handle, size")
    ap.add_argument("--html-only", action="store_true")
    a = ap.parse_args(argv)
    with open(a.markdown, encoding="utf-8") as f:
        md = f.read()
    brand = {}
    if a.brand:
        with open(a.brand, encoding="utf-8") as f:
            brand = json.load(f)
    out = a.out or os.path.splitext(a.markdown)[0] + "-slides"
    files = build(md, out, brand, a.html_only)
    print("\n".join(files))
    return 0


if __name__ == "__main__":
    sys.exit(main())
