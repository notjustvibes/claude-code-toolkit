---
name: bug-hunt
description: Fixes a bug test-first. Use when a bug or wrong behavior is reported.
---
1. State the bug in one sentence: what happened, and what should have happened.
2. Write a test that reproduces the bug and run `bash check.sh`. It must be red.
3. Only then fix the code, with the smallest change possible.
4. Run `bash check.sh` again. You're done only when everything is green, including the new test.
