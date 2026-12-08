#!/usr/bin/env python3
"""narrate: script -> narration audio + subtitles (+ merged onto your screen recording).

  narrate.py script.md --estimate
  narrate.py script.md --voice ID --yes [--video screen.mp4] [--out-dir build/]

Script format: paragraphs separated by a blank line. Each paragraph is one clip (and one subtitle block).
Lines starting with '#' are notes for you and are not read. A line '[pause 1.5]' adds silence.
Only paragraphs that changed since the last run are generated again (cache), so edits are cheap.
"""
import argparse
import json
import os
import re
import subprocess
import sys
import tempfile

sys.path.insert(0, os.path.dirname(os.path.abspath(__file__)))
import tts  # noqa: E402

PAUSE_RE = re.compile(r"^\[pause\s+([\d.]+)\]$")


def parse_script(text):
    items = []
    for block in re.split(r"\n\s*\n", text):
        lines = [l.strip() for l in block.strip().splitlines() if l.strip() and not l.strip().startswith("#")]
        if not lines:
            continue
        if len(lines) == 1 and PAUSE_RE.match(lines[0]):
            items.append({"pause": float(PAUSE_RE.match(lines[0]).group(1))})
        else:
            items.append({"text": " ".join(lines)})
    return items


def _ts(sec):
    ms = int(round(sec * 1000))
    h, ms = divmod(ms, 3600000)
    m, ms = divmod(ms, 60000)
    s, ms = divmod(ms, 1000)
    return f"{h:02d}:{m:02d}:{s:02d},{ms:03d}"


def split_for_subtitles(text, max_chars=84):
    """Split a paragraph into subtitle-sized pieces at sentence/comma boundaries."""
    parts, cur = [], ""
    for piece in re.split(r"(?<=[.!?…,;:])\s+", text):
        if cur and len(cur) + 1 + len(piece) > max_chars:
            parts.append(cur)
            cur = piece
        else:
            cur = f"{cur} {piece}".strip()
    if cur:
        parts.append(cur)
    return parts


def build_srt(timeline):
    """timeline: list of (start, end, text). Long paragraphs are split, time shared by character count."""
    out, n = [], 1
    for start, end, text in timeline:
        pieces = split_for_subtitles(text)
        total = sum(len(p) for p in pieces) or 1
        t = start
        for p in pieces:
            d = (end - start) * len(p) / total
            out.append(f"{n}\n{_ts(t)} --> {_ts(t + d)}\n{p}\n")
            n += 1
            t += d
    return "\n".join(out)


def silence(secs, out):
    subprocess.run(["ffmpeg", "-loglevel", "error", "-y", "-f", "lavfi", "-i", "anullsrc=r=44100:cl=mono", "-t", f"{secs}",
                    "-c:a", "libmp3lame", out], check=True)
    return out


def merge_video(video, audio, srt, out):
    """Put the narration on the video. If the narration is longer, the last frame is held."""
    extra = max(0.0, tts.duration(audio) - tts.duration(video))
    vf = f"tpad=stop_mode=clone:stop_duration={extra + 0.5:.2f}" if extra > 0 else "null"
    cmd = ["ffmpeg", "-loglevel", "error", "-y", "-i", video, "-i", audio, "-i", srt,
           "-map", "0:v", "-map", "1:a", "-map", "2:s", "-vf", vf, "-c:v", "libx264", "-pix_fmt", "yuv420p",
           "-c:a", "aac", "-c:s", "mov_text"]
    if extra == 0:
        cmd.append("-shortest")  # narration is shorter: end the video with the voice
    subprocess.run(cmd + [out], check=True)
    return out


def run(script_text, voice, model, approved, out_dir, video=None):
    items = parse_script(script_text)
    texts = [i["text"] for i in items if "text" in i]
    est = tts.estimate(texts, voice, model)
    if est["new_characters"] and not approved and os.environ.get("VOICE_STUDIO_FAKE") != "1":
        raise tts.SpendNotApproved(json.dumps(est))
    os.makedirs(out_dir, exist_ok=True)
    parts, timeline, t = [], [], 0.0
    with tempfile.TemporaryDirectory() as tmp:
        for i, it in enumerate(items):
            if "pause" in it:
                parts.append(silence(it["pause"], os.path.join(tmp, f"p{i}.mp3")))
                t += it["pause"]
                continue
            clip = tts.synthesize(it["text"], voice, model, approved=approved)
            d = tts.duration(clip)
            timeline.append((t, t + d, it["text"]))
            parts.append(clip)
            t += d
        audio = tts.concat(parts, os.path.join(out_dir, "narration.mp3"))
    srt = os.path.join(out_dir, "narration.srt")
    with open(srt, "w", encoding="utf-8") as f:
        f.write(build_srt(timeline))
    result = {"estimate": est, "audio": audio, "subtitles": srt, "seconds": round(t, 2)}
    if video:
        result["video"] = merge_video(video, audio, srt, os.path.join(out_dir, "lesson.mp4"))
    return result


def main(argv=None):
    ap = argparse.ArgumentParser(description=__doc__, formatter_class=argparse.RawDescriptionHelpFormatter)
    ap.add_argument("script")
    ap.add_argument("--voice", default=os.environ.get("VOICE_STUDIO_VOICE", ""))
    ap.add_argument("--model", default=tts.DEFAULT_MODEL)
    ap.add_argument("--video")
    ap.add_argument("--out-dir", default="build")
    ap.add_argument("--estimate", action="store_true")
    ap.add_argument("--yes", action="store_true")
    a = ap.parse_args(argv)
    with open(a.script, encoding="utf-8") as f:
        text = f.read()
    if a.estimate:
        print(json.dumps(tts.estimate([i["text"] for i in parse_script(text) if "text" in i], a.voice, a.model)))
        return 0
    try:
        print(json.dumps(run(text, a.voice, a.model, a.yes, a.out_dir, a.video), indent=2))
    except tts.SpendNotApproved as e:
        print(f"Not generated. Estimate: {e}\nRun again with --yes to approve.")
        return 3
    return 0


if __name__ == "__main__":
    sys.exit(main())
