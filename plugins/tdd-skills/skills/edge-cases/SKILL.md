---
name: edge-cases
description: Finds untested edge cases and adds tests for them. Use when asked to strengthen tests or "what could break".
---
1. Read the function and its tests.
2. Suggest up to 5 edge cases that aren't tested yet (zero amount, one person, decimals, huge input).
3. Write a test for each one and run `bash check.sh`.
4. Report which passed right away, and which failed (= a real bug). Don't fix without asking.
