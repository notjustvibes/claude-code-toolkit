#!/usr/bin/env python3
"""PreToolUse: before Claude Code changes an existing test file, it has to ask me.
A new test file is allowed. Changing an existing test -> "ask" (I approve or reject)."""
import json
import os
import sys

data = json.load(sys.stdin)
path = data.get("tool_input", {}).get("file_path", "")
name = os.path.basename(path)
if data.get("tool_name") in ("Edit", "Write", "MultiEdit") and name.startswith("test_") and name.endswith(".py") and os.path.exists(path):
    print(json.dumps({"hookSpecificOutput": {
        "hookEventName": "PreToolUse",
        "permissionDecision": "ask",
        "permissionDecisionReason": f"{name} is an existing test. Don't change a test to make it pass without approval.",
    }}))
sys.exit(0)
