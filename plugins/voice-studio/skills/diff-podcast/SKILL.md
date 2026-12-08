---
name: diff-podcast
description: Summarizes today's code changes (git diff/log) into a short spoken briefing with ElevenLabs, to listen to away from the screen. Use when the user asks to hear what changed, for an audio standup, or a code-change recap.
---
# Diff podcast

Spending rule: **show the text and the estimate first; generate only after an explicit yes.** Each run costs credits.

1. Collect changes: `git log --since=midnight --stat` and `git diff --stat` (or the range the user asks for). Read the important diffs.
2. Write `briefing.txt`, at most about 900 characters (about one minute):
   - What changed, in plain spoken language, most important first.
   - What's risky or unfinished, and whether the tests pass (run them if there's a test command).
   - No code read aloud, no file paths longer than a name, no hashes.
3. Show the text. Estimate: `python3 "${CLAUDE_PLUGIN_ROOT}/voice/tts.py" estimate briefing.txt`
4. After an explicit yes: `python3 "${CLAUDE_PLUGIN_ROOT}/voice/tts.py" say briefing.txt --voice ID --yes --out briefing.mp3`
