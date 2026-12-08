---
name: doc-to-podcast
description: Turns a document, article or notes into a short two-host podcast episode with ElevenLabs voices. Use when the user asks to make a podcast or an audio version of something to listen to.
---
# Document to podcast

Spending rule: **show the dialogue and the cost estimate first, and generate only after an explicit yes.**

1. Read the source. Write `dialogue.txt`: lines starting with `A:` (host who explains) and `B:` (curious host who asks what a listener would ask).
   - 3 to 5 minutes is about 450 to 750 words. Natural, spoken language. Short turns.
   - Only facts from the source. If the source doesn't say it, the hosts don't say it. Name the source at the start.
   - Write in the language the user wants.
2. Show the user the dialogue. Edit until they're happy.
3. Estimate (free): `python3 "${CLAUDE_PLUGIN_ROOT}/voice/podcast.py" dialogue.txt --estimate --voice-a ID --voice-b ID`
4. Ask for approval with the numbers. Wait for an explicit yes.
5. Generate: `python3 "${CLAUDE_PLUGIN_ROOT}/voice/podcast.py" dialogue.txt --voice-a ID --voice-b ID --yes --out episode.mp3`
   You get `episode.mp3` and `episode.txt` (transcript).

Pick two clearly different voices. If the user has no voice ids, list their voices (ElevenLabs connector or API) and suggest two.
