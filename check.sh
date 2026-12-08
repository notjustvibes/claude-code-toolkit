#!/usr/bin/env bash
# Runs the tests of every plugin. "Done" only if this passes.
set -e
ROOT="$(cd "$(dirname "$0")" && pwd)"
PY="python3"
if command -v uv >/dev/null && uv run -q --with mcp python -c "import mcp" 2>/dev/null; then PY="uv run -q --with mcp python"; fi
for d in plugins/*/; do
  name="$(basename "$d")"
  dirs=$(find "$d" -name 'test_*.py' -not -path '*/node_modules/*' -exec dirname {} \; | sort -u)
  for t in $dirs; do
    echo "== $name ($t)"
    if ! out=$(cd "$ROOT/$t" && $PY -m unittest discover -q 2>&1); then
      echo "$out" | tail -30; echo "FAILED: $t"; exit 1
    fi
    echo "$out" | grep -E "^Ran|^OK" | tr '\n' ' '; echo
  done
done
echo "all plugins: gate passed"
