#!/usr/bin/env python3
"""undo-guard: back up files before Claude Code changes them, and restore them.

  undo.py backup            PreToolUse hook (reads the hook JSON from stdin)
  undo.py list [N]          show the last N backups
  undo.py restore [ID]      restore backup ID (default: the latest one)

Backups live in <project>/.claude/undo/. The newest KEEP backups are kept.
"""
import json
import os
import shutil
import sys
import time

KEEP = int(os.environ.get("UNDO_GUARD_KEEP", "100"))
MAX_BYTES = int(os.environ.get("UNDO_GUARD_MAX_BYTES", str(5 * 1024 * 1024)))


def undo_dir(root):
    return os.path.join(root, ".claude", "undo")


def _log_path(root):
    return os.path.join(undo_dir(root), "log.jsonl")


def read_log(root):
    p = _log_path(root)
    if not os.path.exists(p):
        return []
    with open(p, encoding="utf-8") as f:
        return [json.loads(l) for l in f if l.strip()]


def _write_log(root, entries):
    with open(_log_path(root), "w", encoding="utf-8") as f:
        for e in entries:
            f.write(json.dumps(e, ensure_ascii=False) + "\n")


def backup(root, path, tool="Edit", now=None):
    """Copy an existing file into the undo folder. Returns the entry, or None if nothing was saved."""
    if not path:
        return None
    abspath = path if os.path.isabs(path) else os.path.join(root, path)
    abspath = os.path.realpath(abspath)
    if not os.path.isfile(abspath) or os.path.getsize(abspath) > MAX_BYTES:
        return None  # new file (nothing to lose) or too big
    if os.path.realpath(undo_dir(root)) in abspath:
        return None
    now = now or time.time()
    entries = read_log(root)
    seq = int(entries[-1]["id"].rsplit("-", 1)[-1]) + 1 if entries else 1  # never reuse an id after pruning
    bid = f"{time.strftime('%Y%m%d-%H%M%S', time.localtime(now))}-{seq:04d}"
    os.makedirs(undo_dir(root), exist_ok=True)
    dest = os.path.join(undo_dir(root), bid)
    shutil.copy2(abspath, dest)
    entry = {"id": bid, "path": abspath, "tool": tool, "time": now}
    entries.append(entry)
    for old in entries[:-KEEP]:
        try:
            os.remove(os.path.join(undo_dir(root), old["id"]))
        except FileNotFoundError:
            pass
    _write_log(root, entries[-KEEP:])
    return entry


def restore(root, bid=None):
    entries = read_log(root)
    if not entries:
        raise SystemExit("No backups yet.")
    entry = next((e for e in entries if e["id"] == bid), None) if bid else entries[-1]
    if not entry:
        raise SystemExit(f"No backup with id {bid}. Run: undo.py list")
    # Back up the current version first, so a restore can be undone too.
    if os.path.isfile(entry["path"]):
        backup(root, entry["path"], tool="restore")
    os.makedirs(os.path.dirname(entry["path"]), exist_ok=True)
    shutil.copy2(os.path.join(undo_dir(root), entry["id"]), entry["path"])
    return entry


def main(argv):
    cmd = argv[1] if len(argv) > 1 else "list"
    if cmd == "backup":
        data = json.load(sys.stdin)
        root = data.get("cwd") or os.getcwd()
        inp = data.get("tool_input") or {}
        backup(root, inp.get("file_path") or inp.get("notebook_path"), data.get("tool_name", "Edit"))
        return 0  # never block the edit
    root = os.environ.get("CLAUDE_PROJECT_DIR") or os.getcwd()
    if cmd == "list":
        n = int(argv[2]) if len(argv) > 2 else 10
        rows = read_log(root)[-n:]
        if not rows:
            print("No backups yet.")
        for e in reversed(rows):
            print(f"{e['id']}  {e['tool']:<8} {os.path.relpath(e['path'], root)}")
        return 0
    if cmd == "restore":
        e = restore(root, argv[2] if len(argv) > 2 else None)
        print(f"Restored {os.path.relpath(e['path'], root)} from backup {e['id']}")
        return 0
    print(__doc__)
    return 1


if __name__ == "__main__":
    sys.exit(main(sys.argv))
