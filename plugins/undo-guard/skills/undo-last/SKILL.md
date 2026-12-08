---
name: undo-last
description: Restores a file to how it was before Claude Code changed it, from undo-guard's automatic backups. Use when the user says "undo", "bring back the previous version", or a file was overwritten by mistake.
---
1. List the recent backups: `python3 "${CLAUDE_PLUGIN_ROOT}/hooks/undo.py" list 15`
2. Show the user the list and confirm which file and which backup they mean. If they said "the last one", use the newest backup of that file.
3. Before restoring, show a short diff between the backup (`.claude/undo/<ID>`) and the current file, so the user sees what will change.
4. Restore: `python3 "${CLAUDE_PLUGIN_ROOT}/hooks/undo.py" restore <ID>`. The current version is backed up first, so this can be undone too.
5. If the project has tests, run them and say whether they pass.
