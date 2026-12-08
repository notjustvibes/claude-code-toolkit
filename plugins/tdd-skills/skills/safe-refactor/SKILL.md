---
name: safe-refactor
description: Improves code without changing behavior, with tests before and after. Use when asked to clean up, simplify or improve existing code.
---
1. Run `bash check.sh`. If anything is red, stop and report: no refactoring on broken code.
2. Make one small change (a clearer name, a shared function, removing duplication).
3. Run `bash check.sh` again. It must be green, without changing any test.
4. Repeat 2 and 3 until there's nothing left to improve, and report what changed.
