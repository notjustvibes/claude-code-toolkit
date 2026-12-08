"""Builds a short session-notes file from a Claude Code transcript (JSONL)."""
import json
import os

NOTES_REL = os.path.join(".claude", "session-notes.md")
MAX_ASKS = 8
MAX_ERRORS = 5


def _blocks(entry):
    content = (entry.get("message") or {}).get("content")
    if isinstance(content, str):
        return [{"type": "text", "text": content}]
    return content if isinstance(content, list) else []


def _text(block):
    c = block.get("content", block.get("text", ""))
    if isinstance(c, list):
        c = " ".join(x.get("text", "") for x in c if isinstance(x, dict))
    return str(c)


def _short(s, n=300):
    s = " ".join(str(s).split())
    return s if len(s) <= n else s[: n - 1] + "…"


def read_transcript(path):
    entries = []
    with open(path, encoding="utf-8") as f:
        for line in f:
            line = line.strip()
            if not line:
                continue
            try:
                entries.append(json.loads(line))
            except json.JSONDecodeError:
                continue
    return entries


def summarize(entries):
    asks, files, commands, errors = [], [], [], []
    for e in entries:
        kind = e.get("type")
        for b in _blocks(e):
            t = b.get("type")
            if kind == "user" and t == "text":
                txt = _text(b).strip()
                if txt and not txt.startswith("<"):  # skip system/command wrappers
                    asks.append(_short(txt))
            elif t == "tool_use":
                inp = b.get("input") or {}
                if b.get("name") in ("Edit", "Write", "MultiEdit", "NotebookEdit") and inp.get("file_path"):
                    files.append(inp["file_path"])
                elif b.get("name") == "Bash" and inp.get("command"):
                    commands.append(_short(inp["command"], 160))
            elif t == "tool_result" and b.get("is_error"):
                errors.append(_short(_text(b), 400))
    uniq_files = list(dict.fromkeys(files))
    return {
        "asks": asks[-MAX_ASKS:],
        "files": uniq_files[-25:],
        "commands": list(dict.fromkeys(commands))[-8:],
        "errors": errors[-MAX_ERRORS:],
    }


def render(s, trigger="auto"):
    out = ["# Session notes (saved before compaction)", "",
           f"Compaction trigger: {trigger}. These notes were written by compact-saver, not by the model.", ""]
    if s["asks"]:
        out += ["## What the user asked (latest last)"] + [f"- {a}" for a in s["asks"]] + [""]
    if s["files"]:
        out += ["## Files changed this session"] + [f"- {p}" for p in s["files"]] + [""]
    if s["commands"]:
        out += ["## Recent commands"] + [f"- `{c}`" for c in s["commands"]] + [""]
    if s["errors"]:
        out += ["## Last errors seen (may already be fixed)"] + [f"- {e}" for e in s["errors"]] + [""]
    return "\n".join(out).rstrip() + "\n"
