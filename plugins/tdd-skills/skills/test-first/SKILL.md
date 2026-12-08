---
name: test-first
description: Adds a new feature test-first. Use when asked for a feature, a bug fix or a behavior change in the project.
---

1. State in one sentence what the feature should do, and ask me if that's right.
2. Write 3 tests: the normal case, an edge case, and what must not happen.
3. Run `bash check.sh` and show me that the new tests are red.
4. Write the minimal code that makes them pass.
5. Run `bash check.sh` again. "Done" only when everything is green.
6. Don't change an existing test to make it pass without asking me.
