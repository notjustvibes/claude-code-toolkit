#!/bin/bash
# Runs after every Edit/Write by Claude Code. If a test fails, Claude sees the error (exit 2).
cd "${CLAUDE_PROJECT_DIR:-.}"
# No check.sh in the project: do nothing.
[ -f check.sh ] || exit 0
out=$(bash check.sh 2>&1)
if [ $? -ne 0 ]; then
  echo "Tests failed after the last change:" >&2
  echo "$out" | tail -15 >&2
  exit 2
fi
exit 0
