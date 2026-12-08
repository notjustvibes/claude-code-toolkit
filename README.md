# Not Just Vibes · Claude Code Toolkit

Claude Code plugins from the Not Just Vibes series: skills, hooks and MCP servers.
Built test-first: "done" means the tests are green. Run `bash check.sh` at the repo root to test every plugin.

Everything here was built and run on real demo projects.

## What's inside

| Plugin | What it does |
|---|---|
| `tdd-skills` | 8 skills: test-first, bug-hunt, edge-cases, safe-refactor, review-diff, explain-code, write-readme, commit-message |
| `test-guard` | 2 hooks: runs your tests after every edit, and asks you before Claude changes an existing test |
| `my-mcp` | A small MCP server: tasks and notes in one local JSON file |
| `compact-saver` | Hooks: save your requests, changed files and last errors before a compaction, and restore them right after |
| `undo-guard` | Hook: back up every file before Claude edits or overwrites it. `undo-last` skill to get it back. No git needed |
| `rtl-kit` | Make UIs work in Arabic, Hebrew, Persian and Urdu: a skill plus a linter for left/right CSS and Tailwind |
| `carousel-maker` | Markdown → Instagram/LinkedIn carousel PNGs, with your brand, code blocks and automatic RTL |
| `trading-lab` | Catch lookahead bias in backtests, a local trade journal from broker CSVs, and SEC EDGAR filings as text. No advice |
| `spend-scan` | Bank and card CSV exports → spending by category and month, plus recurring charges. 100% local |
| `cv-tailor` | Tailor a CV to a job ad without invented claims: keyword coverage, an honesty check, and a PDF |
| `price-watch` | Get notified when a price drops or a page changes. Polite: obeys robots.txt |
| `voice-studio` | ElevenLabs: narrate screen recordings with subtitles, doc → podcast, diff → audio briefing. Estimate first, approve, cache |

## Install

Inside Claude Code:

```
/plugin marketplace add notjustvibes/claude-code-toolkit
/plugin install tdd-skills@notjustvibes
```

Or from your shell:

```bash
claude plugin marketplace add notjustvibes/claude-code-toolkit
claude plugin install tdd-skills@notjustvibes
claude plugin install test-guard@notjustvibes
claude plugin install my-mcp@notjustvibes
```

## What your project needs

The skills and hooks run `bash check.sh` from your project root: one file that runs all your tests (the "quality gate").
See [`templates/check.sh`](templates/check.sh) for a Python/unittest example, and adapt it to your test command.
[`templates/CLAUDE.md`](templates/CLAUDE.md) has the rules I give Claude Code in every project.

Without a `check.sh`, the test-running hook does nothing.

## License

MIT. Take it, change it, use it.
