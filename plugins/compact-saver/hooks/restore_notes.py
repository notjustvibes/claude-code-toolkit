#!/usr/bin/env python3
"""SessionStart (source=compact): print the saved notes so they go back into context."""
import json
import os
import sys

sys.path.insert(0, os.path.dirname(os.path.abspath(__file__)))
from notes import NOTES_REL  # noqa: E402


def main():
    try:
        data = json.load(sys.stdin)
    except json.JSONDecodeError:
        data = {}
    target = os.path.join(data.get("cwd") or os.getcwd(), NOTES_REL)
    if os.path.exists(target):
        with open(target, encoding="utf-8") as f:
            print(f.read())
    return 0


if __name__ == "__main__":
    sys.exit(main())
