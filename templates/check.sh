#!/usr/bin/env bash
# Quality gate: "done" only if this passes. Adjust to your project's test command.
set -e
python3 -m compileall -q . > /dev/null
python3 -m unittest discover -v
echo "gate passed"
