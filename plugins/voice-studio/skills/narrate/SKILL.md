---
name: narrate
description: Turns a written script into narration audio and subtitles with ElevenLabs, and puts them on a screen recording. Use when the user wants a voice-over for a video, lesson, demo or tutorial without recording their own voice.
---
# Narrate a recording

Spending rule: **never generate audio before the user has seen the estimate and said yes in this conversation.**

1. Write or clean up the script with the user, in `script.md`: one paragraph per clip, a blank line between them. Lines starting with `#` are notes and are not read. `[pause 1.5]` adds silence. Write for the ear: short sentences, no symbols or URLs read aloud.
2. Estimate (free):
   `python3 "${CLAUDE_PLUGIN_ROOT}/voice/narrate.py" script.md --estimate --voice VOICE_ID`
   Tell the user the new characters, approximate credits and approximate cost. Only changed paragraphs count; unchanged ones are cached.
3. Ask for approval with the numbers. Wait for an explicit yes.
4. Generate:
   `python3 "${CLAUDE_PLUGIN_ROOT}/voice/narrate.py" script.md --voice VOICE_ID --yes --video screen.mp4 --out-dir build`
   Output: `build/narration.mp3`, `build/narration.srt`, and `build/lesson.mp4` with the voice and a subtitle track. If the narration is longer than the video, the last frame is held.
5. Fixing one sentence: edit that paragraph and run again. Only that paragraph is generated again. Never re-run just to "try again" with the same text: it's cached and won't change.

Needs `ELEVENLABS_API_KEY`, ffmpeg, and a voice id (`--voice` or `VOICE_STUDIO_VOICE`). Model: `eleven_v4` by default (`--model`).
