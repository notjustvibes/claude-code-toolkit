# test-guard

Two Claude Code hooks:

- **After every Edit/Write:** runs `bash check.sh`. If it fails, Claude sees the error (exit code 2) and fixes it before moving on. Does nothing if the project has no `check.sh`.
- **Before editing an existing test file** (`test_*.py`): asks you to approve. New test files are allowed.

Requires `python3` and `bash`.

## Install

```
/plugin install test-guard --marketplace notjustvibes/claude-code-toolkit
```
