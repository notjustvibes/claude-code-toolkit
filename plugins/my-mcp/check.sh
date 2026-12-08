#!/usr/bin/env bash
# Quality gate: "done" only if this passes
set -e
PY="python3"
# With uv: run with the mcp package, so the server tests run too instead of being skipped
if command -v uv >/dev/null && uv run -q --with mcp python -c "import mcp" 2>/dev/null; then
  PY="uv run -q --with mcp python"
fi
$PY -m compileall -q -x '(\.venv|venv)' . > /dev/null
$PY -m unittest discover -v
echo "gate passed"
