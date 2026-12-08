#!/usr/bin/env python3
"""rtl_lint: find CSS and Tailwind that break in right-to-left layouts.

Usage: rtl_lint.py [paths...] [--json]
Exit code 1 if problems were found, so it can run in CI or a test gate.
Ignore a line by adding the comment  rtl-ignore  on it.
"""
import json
import os
import re
import sys

EXTS = {".css", ".scss", ".sass", ".less", ".html", ".htm", ".jsx", ".tsx", ".js", ".ts", ".vue", ".svelte", ".astro"}
SKIP_DIRS = {"node_modules", ".git", "dist", "build", ".next", "out", "vendor", "coverage", ".venv"}

# physical CSS property -> logical replacement
CSS_PROPS = {
    "margin-left": "margin-inline-start", "margin-right": "margin-inline-end",
    "padding-left": "padding-inline-start", "padding-right": "padding-inline-end",
    "border-left": "border-inline-start", "border-right": "border-inline-end",
    "border-top-left-radius": "border-start-start-radius", "border-top-right-radius": "border-start-end-radius",
    "border-bottom-left-radius": "border-end-start-radius", "border-bottom-right-radius": "border-end-end-radius",
    "left": "inset-inline-start", "right": "inset-inline-end",
}
CSS_VALUES = {
    ("text-align", "left"): "text-align: start", ("text-align", "right"): "text-align: end",
    ("float", "left"): "float: inline-start", ("float", "right"): "float: inline-end",
    ("clear", "left"): "clear: inline-start", ("clear", "right"): "clear: inline-end",
}
PROP_RE = re.compile(r"(?<![\w-])(" + "|".join(sorted(map(re.escape, CSS_PROPS), key=len, reverse=True)) + r")(-(?:width|color|style))?\s*:")
VALUE_RE = re.compile(r"(?<![\w-])(text-align|float|clear)\s*:\s*(left|right)\b")

# Tailwind physical class -> logical class (Tailwind v3.3+)
TW = [
    (r"ml-", "ms-"), (r"mr-", "me-"), (r"pl-", "ps-"), (r"pr-", "pe-"),
    (r"left-", "start-"), (r"right-", "end-"),
    (r"border-l", "border-s"), (r"border-r", "border-e"),
    (r"rounded-l", "rounded-s"), (r"rounded-r", "rounded-e"),
    (r"rounded-tl", "rounded-ss"), (r"rounded-tr", "rounded-se"),
    (r"rounded-bl", "rounded-es"), (r"rounded-br", "rounded-ee"),
    (r"text-left", "text-start"), (r"text-right", "text-end"),
    (r"float-left", "float-start"), (r"float-right", "float-end"),
    (r"scroll-ml-", "scroll-ms-"), (r"scroll-mr-", "scroll-me-"),
]
TW_RE = re.compile(r"(?<![\w-])(-?)(?:[a-z0-9]+:)*(" + "|".join(sorted((re.escape(a) for a, _ in TW), key=len, reverse=True)) + r")([\w\[\]./%-]*)")
TW_MAP = dict(TW)
CLASS_ATTR_RE = re.compile(r"""\b(?:class|className)\s*=\s*(?:\{?\s*[`"'])([^`"']*)""")
CLASS_FN_RE = re.compile(r"""\b(?:clsx|cn|classnames|twMerge|cva)\(([^)]*)\)""")
SPACE_X_RE = re.compile(r"(?<![\w-])space-x-\d")
HTML_TAG_RE = re.compile(r"<html\b[^>]*>", re.I)


def _tw_issues(classes, line_no):
    out = []
    for m in TW_RE.finditer(classes):
        prefix = m.group(2)
        rest = m.group(3)
        # border-l / rounded-l etc. must end there or continue with "-"
        if prefix in ("border-l", "border-r", "rounded-l", "rounded-r", "rounded-tl", "rounded-tr", "rounded-bl", "rounded-br",
                      "text-left", "text-right", "float-left", "float-right") and rest and not rest.startswith("-"):
            continue
        found = m.group(0)
        fix = found.replace(prefix, TW_MAP[prefix], 1)
        out.append((line_no, "tailwind", f"'{found}' is physical. Use '{fix}'"))
    if SPACE_X_RE.search(classes) and "rtl:space-x-reverse" not in classes:
        out.append((line_no, "tailwind", "space-x-* keeps left-to-right spacing. Use gap-* on a flex/grid, or add rtl:space-x-reverse"))
    return out


def lint_text(text, ext):
    issues = []
    is_css = ext in {".css", ".scss", ".sass", ".less"}
    for i, line in enumerate(text.splitlines(), 1):
        if "rtl-ignore" in line:
            continue
        # CSS rules: in stylesheets, <style> blocks and style attributes/objects
        if is_css or "style" in line or ":" in line and ext in {".html", ".htm", ".vue", ".svelte", ".astro"}:
            for m in PROP_RE.finditer(line):
                prop = m.group(1)
                if prop in ("left", "right") and not is_css and "style" not in line:
                    continue
                issues.append((i, "css", f"'{prop}{m.group(2) or ''}' is physical. Use '{CSS_PROPS[prop]}{m.group(2) or ''}'"))
            for m in VALUE_RE.finditer(line):
                issues.append((i, "css", f"'{m.group(0)}' is physical. Use '{CSS_VALUES[(m.group(1), m.group(2))]}'"))
        if not is_css:
            for m in CLASS_ATTR_RE.finditer(line):
                issues += _tw_issues(m.group(1), i)
            for m in CLASS_FN_RE.finditer(line):
                issues += _tw_issues(m.group(1), i)
    if ext in {".html", ".htm"}:
        for m in HTML_TAG_RE.finditer(text):
            if "dir=" not in m.group(0).lower():
                line_no = text[: m.start()].count("\n") + 1
                issues.append((line_no, "html", "<html> has no dir attribute. Set dir=\"rtl\" (or dir=\"auto\" / set it per locale) and lang"))
    return issues


def iter_files(paths):
    for p in paths:
        if os.path.isfile(p):
            yield p
            continue
        for root, dirs, files in os.walk(p):
            dirs[:] = [d for d in dirs if d not in SKIP_DIRS]
            for f in files:
                if os.path.splitext(f)[1] in EXTS:
                    yield os.path.join(root, f)


def lint_paths(paths):
    results = []
    for f in iter_files(paths):
        try:
            with open(f, encoding="utf-8") as fh:
                text = fh.read()
        except (UnicodeDecodeError, OSError):
            continue
        for line, kind, msg in lint_text(text, os.path.splitext(f)[1]):
            results.append({"file": f, "line": line, "kind": kind, "message": msg})
    return results


def main(argv):
    as_json = "--json" in argv
    paths = [a for a in argv[1:] if a != "--json"] or ["."]
    results = lint_paths(paths)
    if as_json:
        print(json.dumps(results, indent=2))
    else:
        for r in results:
            print(f"{r['file']}:{r['line']}: [{r['kind']}] {r['message']}")
        print(f"\n{len(results)} RTL issue(s)" if results else "No RTL issues found.")
    return 1 if results else 0


if __name__ == "__main__":
    sys.exit(main(sys.argv))
