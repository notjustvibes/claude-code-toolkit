#!/usr/bin/env python3
"""PreCompact hook: write .claude/session-notes.md from the transcript."""
import json
import os
import sys

sys.path.insert(0, os.path.dirname(os.path.abspath(__file__)))
from notes import NOTES_REL, read_transcript, render, summarize  # noqa: E402


def main():
    data = json.load(sys.stdin)
    path = data.get("transcript_path")
    if not path or not os.path.exists(path):
        return 0
    cwd = data.get("cwd") or os.getcwd()
    s = summarize(read_transcript(path))
    target = os.path.join(cwd, NOTES_REL)
    os.makedirs(os.path.dirname(target), exist_ok=True)
    with open(target, "w", encoding="utf-8") as f:
        f.write(render(s, data.get("trigger", "auto")))
    return 0


if __name__ == "__main__":
    sys.exit(main())
