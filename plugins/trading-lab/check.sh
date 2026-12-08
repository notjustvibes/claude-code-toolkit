#!/usr/bin/env bash
set -e
cd "$(dirname "$0")/lab"
PY="python3"
if command -v uv >/dev/null && uv run -q --with mcp python -c "import mcp" 2>/dev/null; then PY="uv run -q --with mcp python"; fi
$PY -m unittest discover -q
echo "gate passed"
