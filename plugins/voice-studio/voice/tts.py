#!/usr/bin/env python3
"""voice-studio core: ElevenLabs text-to-speech with a cost estimate first, a spend guard, and a cache.

  tts.py estimate FILE [--model eleven_v4]          characters, credits and approximate $ - spends nothing
  tts.py say FILE --out out.mp3 --voice ID --yes    generate (needs --yes, and ELEVENLABS_API_KEY)

Every generated clip is cached by (voice, model, settings, text). Running again with the same text
costs nothing. Set VOICE_STUDIO_FAKE=1 to test the whole pipeline with silent audio and no API calls.
"""
import argparse
import hashlib
import json
import os
import shutil
import subprocess
import sys
import urllib.request

API = "https://api.elevenlabs.io/v1/text-to-speech/{voice}?output_format=mp3_44100_128"
# API list prices per 1,000 characters (elevenlabs.io/pricing/api, checked 2026-12). On a subscription,
# most models use about 1 credit per character; Flash/Turbo models about 0.5.
PRICE_PER_1K = {"eleven_v4": 0.08, "eleven_v3": 0.08, "eleven_multilingual_v2": 0.08,
                "eleven_v4_turbo": 0.04, "eleven_flash_v2_5": 0.04, "eleven_flash_v2": 0.04}
CREDITS_PER_CHAR = {"eleven_v4_turbo": 0.5, "eleven_flash_v2_5": 0.5, "eleven_flash_v2": 0.5}
DEFAULT_MODEL = os.environ.get("VOICE_STUDIO_MODEL", "eleven_v4")
CACHE = os.path.expanduser(os.environ.get("VOICE_STUDIO_CACHE", "~/.voice-studio/cache"))


class SpendNotApproved(Exception):
    pass


def cache_key(text, voice, model, settings=None):
    blob = json.dumps({"t": text, "v": voice, "m": model, "s": settings or {}}, sort_keys=True, ensure_ascii=False)
    return hashlib.sha256(blob.encode()).hexdigest()[:24]


def cache_path(text, voice, model, settings=None):
    return os.path.join(CACHE, cache_key(text, voice, model, settings) + ".mp3")


def estimate(texts, voice="", model=DEFAULT_MODEL, settings=None):
    """Only uncached texts cost anything."""
    new = [t for t in texts if not os.path.exists(cache_path(t, voice, model, settings))]
    chars = sum(len(t) for t in new)
    return {"model": model, "clips": len(texts), "cached": len(texts) - len(new), "new_characters": chars,
            "approx_credits": round(chars * CREDITS_PER_CHAR.get(model, 1.0)),
            "approx_usd_api_price": round(chars / 1000 * PRICE_PER_1K.get(model, 0.08), 3)}


def _fake_audio(text, out):
    secs = max(0.5, len(text) / 15)  # ~15 characters per second of speech
    subprocess.run(["ffmpeg", "-loglevel", "error", "-y", "-f", "lavfi", "-i", "anullsrc=r=44100:cl=mono", "-t", f"{secs:.2f}",
                    "-c:a", "libmp3lame", "-b:a", "64k", out], check=True)


KEYCHAIN_SERVICE = "elevenlabs-api-key"


def api_key():
    """ELEVENLABS_API_KEY from the environment, or (macOS) from the login Keychain, so it never sits in a file:
    security add-generic-password -a "$USER" -s elevenlabs-api-key -w"""
    key = os.environ.get("ELEVENLABS_API_KEY", "").strip()
    if not key and sys.platform == "darwin" and shutil.which("security"):
        r = subprocess.run(["security", "find-generic-password", "-s", KEYCHAIN_SERVICE, "-w"], capture_output=True, text=True)
        key = r.stdout.strip() if r.returncode == 0 else ""
    if not key:
        raise RuntimeError("No ElevenLabs key. Set ELEVENLABS_API_KEY, or on macOS store it in the Keychain: "
                           f'security add-generic-password -a "$USER" -s {KEYCHAIN_SERVICE} -w')
    return key


def _call_api(text, voice, model, settings, out):
    key = api_key()
    body = {"text": text, "model_id": model}
    if settings:
        body["voice_settings"] = settings
    req = urllib.request.Request(API.format(voice=voice), data=json.dumps(body).encode(),
                                 headers={"xi-api-key": key, "Content-Type": "application/json", "Accept": "audio/mpeg"})
    with urllib.request.urlopen(req, timeout=300) as r, open(out + ".part", "wb") as f:
        shutil.copyfileobj(r, f)
    os.replace(out + ".part", out)


def synthesize(text, voice, model=DEFAULT_MODEL, settings=None, approved=False):
    """Returns the path of the mp3 for this text. Spends credits only if not cached and approved=True."""
    p = cache_path(text, voice, model, settings)
    if os.path.exists(p):
        return p
    os.makedirs(CACHE, exist_ok=True)
    if os.environ.get("VOICE_STUDIO_FAKE") == "1":
        _fake_audio(text, p)
        return p
    if not approved:
        raise SpendNotApproved(f"Generating {len(text)} new characters costs credits. Run the estimate and pass --yes.")
    if not voice:
        raise ValueError("A voice id is required (--voice or VOICE_STUDIO_VOICE)")
    _call_api(text, voice, model, settings, p)
    return p


def duration(path):
    out = subprocess.run(["ffprobe", "-v", "error", "-show_entries", "format=duration", "-of", "default=nw=1:nk=1", path],
                         capture_output=True, text=True, check=True).stdout
    return float(out.strip())


def concat(parts, out, gap=0.0):
    """Join mp3 files (with an optional silence gap between them) into one mp3."""
    if not parts:
        raise ValueError("Nothing to join")
    inputs, filters, idx = [], [], 0
    for i, p in enumerate(parts):
        inputs += ["-i", p]
        filters.append(f"[{idx}:a]")
        idx += 1
        if gap and i < len(parts) - 1:
            inputs += ["-f", "lavfi", "-t", f"{gap}", "-i", "anullsrc=r=44100:cl=mono"]
            filters.append(f"[{idx}:a]")
            idx += 1
    fc = "".join(filters) + f"concat=n={idx}:v=0:a=1[a]"
    subprocess.run(["ffmpeg", "-loglevel", "error", "-y", *inputs, "-filter_complex", fc, "-map", "[a]",
                    "-c:a", "libmp3lame", "-b:a", "128k", out], check=True)
    return out


def main(argv=None):
    ap = argparse.ArgumentParser(description=__doc__, formatter_class=argparse.RawDescriptionHelpFormatter)
    ap.add_argument("cmd", choices=["estimate", "say"])
    ap.add_argument("file")
    ap.add_argument("--out", default="out.mp3")
    ap.add_argument("--voice", default=os.environ.get("VOICE_STUDIO_VOICE", ""))
    ap.add_argument("--model", default=DEFAULT_MODEL)
    ap.add_argument("--yes", action="store_true", help="approve spending credits")
    a = ap.parse_args(argv)
    with open(a.file, encoding="utf-8") as f:
        text = f.read().strip()
    est = estimate([text], a.voice, a.model)
    print(json.dumps(est))
    if a.cmd == "estimate":
        return 0
    try:
        shutil.copy(synthesize(text, a.voice, a.model, approved=a.yes), a.out)
    except SpendNotApproved as e:
        print(e)
        return 3
    print(a.out)
    return 0


if __name__ == "__main__":
    sys.exit(main())
