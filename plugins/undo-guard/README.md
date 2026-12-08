# undo-guard

Before Claude Code edits or overwrites an existing file, this hook copies it to `.claude/undo/`.
If something goes wrong, ask Claude to "undo the last change to app.py" (the `undo-last` skill), or run it yourself:

```
python3 <plugin>/hooks/undo.py list        # recent backups
python3 <plugin>/hooks/undo.py restore     # restore the newest
python3 <plugin>/hooks/undo.py restore ID  # restore a specific one
```

- Works without git, including on files git doesn't track.
- New files are skipped (nothing to lose). Files over 5 MB are skipped (`UNDO_GUARD_MAX_BYTES`).
- Keeps the newest 100 backups (`UNDO_GUARD_KEEP`).
- A restore backs up the current version first, so a restore can be undone too.
- The hook never blocks an edit.

Add `.claude/undo/` to `.gitignore`.
