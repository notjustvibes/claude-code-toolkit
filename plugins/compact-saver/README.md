# compact-saver

When Claude Code compacts a long session, the summary can lose the details: what you asked for, which files changed, the last error.
This plugin saves those details to `.claude/session-notes.md` right before compaction, and puts them back into context right after.

- `PreCompact` hook: reads the session transcript and writes the notes (your requests, files changed, recent commands, last errors).
- `SessionStart` hook (only after a compaction): prints the notes, so Claude sees them again.

No network, no model calls. Add `.claude/session-notes.md` to `.gitignore` if you don't want it committed.

```
claude plugin install compact-saver@notjustvibes
```
