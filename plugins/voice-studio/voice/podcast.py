#!/usr/bin/env python3
"""podcast: a two-host dialogue file -> one episode mp3 + transcript.

  podcast.py dialogue.txt --estimate
  podcast.py dialogue.txt --voice-a ID --voice-b ID --yes [--out episode.mp3]

dialogue.txt: one line per turn, starting with "A:" or "B:". Blank lines and lines starting with '#' are ignored.
"""
import argparse
import json
import os
import re
import sys

sys.path.insert(0, os.path.dirname(os.path.abspath(__file__)))
import tts  # noqa: E402

TURN_RE = re.compile(r"^\s*([AB])\s*:\s*(.+)$")


def parse_dialogue(text):
    turns = []
    for n, line in enumerate(text.splitlines(), 1):
        if not line.strip() or line.strip().startswith("#"):
            continue
        m = TURN_RE.match(line)
        if not m:
            raise ValueError(f"Line {n}: expected 'A: ...' or 'B: ...'")
        if turns and turns[-1][0] == m.group(1):
            turns[-1] = (m.group(1), turns[-1][1] + " " + m.group(2).strip())  # same speaker twice: one clip
        else:
            turns.append((m.group(1), m.group(2).strip()))
    if len({s for s, _ in turns}) < 2:
        raise ValueError("A dialogue needs both A and B")
    return turns


def estimate(turns, voices, model):
    by = {"A": [], "B": []}
    for s, t in turns:
        by[s].append(t)
    ea, eb = tts.estimate(by["A"], voices["A"], model), tts.estimate(by["B"], voices["B"], model)
    return {"model": model, "turns": len(turns), "new_characters": ea["new_characters"] + eb["new_characters"],
            "approx_credits": ea["approx_credits"] + eb["approx_credits"],
            "approx_usd_api_price": round(ea["approx_usd_api_price"] + eb["approx_usd_api_price"], 3)}


def run(text, voices, model, approved, out):
    turns = parse_dialogue(text)
    est = estimate(turns, voices, model)
    if est["new_characters"] and not approved and os.environ.get("VOICE_STUDIO_FAKE") != "1":
        raise tts.SpendNotApproved(json.dumps(est))
    clips = [tts.synthesize(t, voices[s], model, approved=approved) for s, t in turns]
    tts.concat(clips, out, gap=0.35)
    transcript = os.path.splitext(out)[0] + ".txt"
    with open(transcript, "w", encoding="utf-8") as f:
        f.write("\n\n".join(f"{s}: {t}" for s, t in turns) + "\n")
    return {"estimate": est, "episode": out, "transcript": transcript, "seconds": round(tts.duration(out), 1)}


def main(argv=None):
    ap = argparse.ArgumentParser(description=__doc__, formatter_class=argparse.RawDescriptionHelpFormatter)
    ap.add_argument("dialogue")
    ap.add_argument("--voice-a", default=os.environ.get("VOICE_STUDIO_VOICE_A", ""))
    ap.add_argument("--voice-b", default=os.environ.get("VOICE_STUDIO_VOICE_B", ""))
    ap.add_argument("--model", default=tts.DEFAULT_MODEL)
    ap.add_argument("--out", default="episode.mp3")
    ap.add_argument("--estimate", action="store_true")
    ap.add_argument("--yes", action="store_true")
    a = ap.parse_args(argv)
    with open(a.dialogue, encoding="utf-8") as f:
        text = f.read()
    voices = {"A": a.voice_a, "B": a.voice_b}
    if a.estimate:
        print(json.dumps(estimate(parse_dialogue(text), voices, a.model)))
        return 0
    try:
        print(json.dumps(run(text, voices, a.model, a.yes, a.out), indent=2))
    except tts.SpendNotApproved as e:
        print(f"Not generated. Estimate: {e}\nRun again with --yes to approve.")
        return 3
    return 0


if __name__ == "__main__":
    sys.exit(main())
