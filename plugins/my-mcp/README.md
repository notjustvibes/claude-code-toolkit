# my-mcp

A personal MCP server with five tools: `add_task`, `list_tasks` (flags overdue tasks), `complete_task`, `add_note`, `search_notes`.
Data lives in one local JSON file, `~/.my-mcp/data.json` (override with the `MY_MCP_DATA` environment variable).
Once installed, ask Claude things like "what's on my list this week?" or "where did I save the Wi-Fi code?".

Requires [uv](https://docs.astral.sh/uv/). The logic is in `store.py` (plain Python, no dependencies); `server.py` only wraps it as MCP tools.

Tests: `bash check.sh` (7 tests, including calls through a real in-process MCP client).

## Install

```
/plugin install my-mcp --marketplace notjustvibes/claude-code-toolkit
```
