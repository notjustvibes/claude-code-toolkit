#!/usr/bin/env bash
set -e
cd "$(dirname "$0")/voice"
python3 -m unittest discover -q
echo "gate passed"
