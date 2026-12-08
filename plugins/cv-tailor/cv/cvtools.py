#!/usr/bin/env python3
"""cv-tailor tools.

  cvtools.py keywords JOB.txt CV.md      which important terms from the job ad appear in the CV
  cvtools.py claims ORIGINAL.md NEW.md   facts in the tailored CV that are not in the original (numbers,
                                         years, names, tools) - so nothing gets invented
  cvtools.py pdf CV.md [OUT.pdf]          render Markdown to a clean one-column PDF (Chrome/Chromium)
"""
import html
import os
import re
import shutil
import subprocess
import sys
import tempfile
from collections import Counter

STOP = set("""a an the and or of to in for with on at by from as is are be been being we you your our their they it its this that
these those will would can could should may might must have has had do does did not no but if then than so such into about over
under within across per via who what when where which while also more most other some any all each every both few many much very
role team work working job position candidate candidates experience years year ability strong excellent good great plus nice
including include includes etc run runs own owns daily hands using use used new skills skill knowledge understanding environment company join looking help
build building make making ensure responsibilities requirements required preferred qualifications day days week""".split())
TERM_RE = re.compile(r"[A-Za-z][A-Za-z0-9+#./-]*[A-Za-z0-9+#]|[A-Za-z]")


def terms(text):
    words = [w for w in TERM_RE.findall(text)]
    lowered = [w.lower().strip(".") for w in words]
    singles = Counter(w for w in lowered if w not in STOP and len(w) > 1)
    pairs = Counter(f"{a} {b}" for a, b in zip(lowered, lowered[1:]) if a not in STOP and b not in STOP and len(a) > 1 and len(b) > 1)
    tech = {w.lower() for w in words if re.search(r"[A-Z].*[A-Z]|[+#./]|\d", w[1:]) or w.isupper() and len(w) > 1}
    return singles, pairs, tech


def keyword_report(job_text, cv_text, top=25):
    singles, pairs, tech = terms(job_text)
    cv_low = " " + re.sub(r"\s+", " ", cv_text.lower()) + " "
    cands = [p for p, c in pairs.most_common() if c >= 2][:10]
    cands += [w for w in tech if w not in " ".join(cands)]
    cands += [w for w, c in singles.most_common(top * 2) if w not in cands]
    seen, ordered = set(), []
    for t in cands:
        if t not in seen:
            seen.add(t)
            ordered.append(t)
    ordered = ordered[:top]

    def present(t):
        return re.search(r"(?<![a-z0-9])" + re.escape(t) + r"(?![a-z0-9])", cv_low) is not None
    found = [t for t in ordered if present(t)]
    missing = [t for t in ordered if not present(t)]
    return {"coverage_pct": round(100 * len(found) / len(ordered)) if ordered else 0, "found": found, "missing": missing}


FACT_PATTERNS = [
    ("number", re.compile(r"\d[\d,.]*\s?(?:%|k|K|M|x|\+)?")),
    ("name", re.compile(r"\b[A-Z][a-zA-Z0-9&.+#-]*(?:\s+[A-Z][a-zA-Z0-9&.+#-]*)*")),
]
COMMON_CAPS = set("""I A The An And Or In On At For With To Of By As From Led Built Designed Developed Managed Created Improved Reduced
Increased Worked Working Responsible Experience Education Skills Summary Profile Projects Project Languages Contact Present
Senior Junior Lead Team Teams Software Engineer Developer Manager Product Data Work Professional About Certifications""".split())


def facts(text):
    found = set()
    for kind, rx in FACT_PATTERNS:
        for m in rx.findall(text):
            v = m.strip(" .,")
            if kind == "name":
                parts = [p for p in v.split() if p not in COMMON_CAPS]
                if not parts:
                    continue
                v = " ".join(parts)
            if v:
                found.add((kind, v))
    return found


def claims_report(original, tailored):
    orig_low = original.lower()
    new = []
    for kind, v in sorted(facts(tailored)):
        if v.lower() not in orig_low:
            new.append({"type": kind, "value": v})
    return new


def md_to_html(md):
    out, in_list = [], False
    for line in md.splitlines():
        s = html.escape(line.rstrip())
        s = re.sub(r"\*\*(.+?)\*\*", r"<strong>\1</strong>", s)
        s = re.sub(r"\[(.+?)\]\((.+?)\)", r'<a href="\2">\1</a>', s)
        if re.match(r"^\s*[-*] ", line):
            if not in_list:
                out.append("<ul>")
                in_list = True
            out.append(f"<li>{re.sub(r'^\s*[-*] ', '', s)}</li>")
            continue
        if in_list:
            out.append("</ul>")
            in_list = False
        m = re.match(r"^(#{1,3}) (.*)", s)
        if m:
            out.append(f"<h{len(m.group(1))}>{m.group(2)}</h{len(m.group(1))}>")
        elif s.strip():
            out.append(f"<p>{s}</p>")
    if in_list:
        out.append("</ul>")
    body = "\n".join(out)
    rtl = len(re.findall(r"[֐-ۿ]", md)) > len(re.findall(r"[A-Za-z]", md))
    return f"""<!doctype html><html dir="{'rtl' if rtl else 'ltr'}"><head><meta charset="utf-8"><style>
@page{{size:A4;margin:16mm 16mm}} body{{font-family:'Inter','Heebo','Noto Sans Hebrew','Noto Sans Arabic',Arial,sans-serif;font-size:10.5pt;line-height:1.4;color:#111}}
h1{{font-size:22pt;margin:0 0 2pt}} h2{{font-size:12pt;text-transform:uppercase;letter-spacing:.04em;border-bottom:1px solid #999;padding-bottom:2pt;margin:14pt 0 6pt}}
h3{{font-size:11pt;margin:8pt 0 2pt}} p{{margin:2pt 0}} ul{{margin:2pt 0 6pt;padding-inline-start:16pt}} li{{margin:1pt 0}} a{{color:#111}}
</style></head><body>{body}</body></html>"""


def find_chrome():
    for c in [os.environ.get("CHROME_PATH"), "google-chrome", "google-chrome-stable", "chromium", "chromium-browser",
              "/Applications/Google Chrome.app/Contents/MacOS/Google Chrome", "/Applications/Chromium.app/Contents/MacOS/Chromium"]:
        if c and (shutil.which(c) or os.path.exists(c)):
            return shutil.which(c) or c
    return None


def to_pdf(md_path, pdf_path):
    chrome = find_chrome()
    if not chrome:
        raise RuntimeError("Chrome/Chromium not found (set CHROME_PATH)")
    with open(md_path, encoding="utf-8") as f:
        page = md_to_html(f.read())
    with tempfile.TemporaryDirectory() as d:
        hp = os.path.join(d, "cv.html")
        with open(hp, "w", encoding="utf-8") as f:
            f.write(page)
        subprocess.run([chrome, "--headless=new", "--disable-gpu", "--no-sandbox", f"--user-data-dir={d}/p",
                        "--no-pdf-header-footer", f"--print-to-pdf={os.path.abspath(pdf_path)}", "file://" + hp],
                       check=True, capture_output=True, timeout=60)
    return pdf_path


def _read(p):
    with open(p, encoding="utf-8") as f:
        return f.read()


def main(argv):
    if len(argv) < 3:
        print(__doc__)
        return 1
    cmd = argv[1]
    if cmd == "keywords":
        r = keyword_report(_read(argv[2]), _read(argv[3]))
        print(f"Coverage: {r['coverage_pct']}% of the top terms in the job ad")
        print("In your CV:  " + ", ".join(r["found"]))
        print("Missing:     " + ", ".join(r["missing"]))
        print("\nAdd a missing term only if it's true for you.")
        return 0
    if cmd == "claims":
        new = claims_report(_read(argv[2]), _read(argv[3]))
        if not new:
            print("OK: no new numbers or names. Everything in the tailored CV appears in the original.")
            return 0
        print("Check these. They are in the tailored CV but not in the original:")
        for c in new:
            print(f"  [{c['type']}] {c['value']}")
        return 1
    if cmd == "pdf":
        out = argv[3] if len(argv) > 3 else os.path.splitext(argv[2])[0] + ".pdf"
        print(to_pdf(argv[2], out))
        return 0
    print(__doc__)
    return 1


if __name__ == "__main__":
    sys.exit(main(sys.argv))
