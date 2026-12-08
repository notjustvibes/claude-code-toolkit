# voice-studio

ElevenLabs voice tools for Claude Code that **never spend credits by surprise**.

| Tool | What you get |
|---|---|
| `narrate` | Script → narration + `.srt` subtitles, merged onto your screen recording. Perfect for tutorials when you don't want to record your own voice. |
| `doc-to-podcast` | Any document → a two-host episode (`A:` / `B:` dialogue), with transcript. |
| `diff-podcast` | Today's commits → a one-minute spoken briefing. |

## How it protects your credits

- **Estimate first**: `--estimate` shows new characters, approximate credits and approximate API cost, and spends nothing.
- **Explicit approval**: nothing is generated without `--yes`. The skills tell Claude to show you the estimate and wait for your yes.
- **Cache**: every clip is cached by voice + model + text. Change one paragraph of a 40-paragraph script and only that paragraph is generated again. Re-running unchanged text costs zero.
- **Test mode**: `VOICE_STUDIO_FAKE=1` runs the whole pipeline with silent audio, with no API calls, which is how the tests run.

```
$ python3 voice/narrate.py lesson1.md --estimate --voice $VOICE
{"model": "eleven_v4", "clips": 14, "cached": 13, "new_characters": 212, "approx_credits": 212, "approx_usd_api_price": 0.017}
```

## Setup

```
claude plugin install voice-studio@notjustvibes
export ELEVENLABS_API_KEY=...            # or, on macOS, keep it in the Keychain:
# security add-generic-password -a "$USER" -s elevenlabs-api-key -w
export VOICE_STUDIO_VOICE=<voice id>      # default voice for narrate / diff-podcast
```

Needs ffmpeg. Default model `eleven_v4` (supports 90+ languages); change with `--model` or `VOICE_STUDIO_MODEL`. Prices in the estimate are ElevenLabs API list prices and may change. Check your plan.

Only narrate content you have the rights to. If you publish AI-voiced content, check the platform's disclosure rules.
