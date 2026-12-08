---
name: review-diff
description: Reviews the latest changes before saving, looking for bugs and risks. Use when asked for a review or before a commit.
---
1. Show the changes (`git diff` or a comparison with the previous version).
2. For each change: what it does, in one sentence.
3. Look for: a test that was deleted or changed, hard-coded values, missing error handling.
4. Run `bash check.sh`.
5. Summary: "ready", or a short list of what to fix. Don't fix it yourself.
