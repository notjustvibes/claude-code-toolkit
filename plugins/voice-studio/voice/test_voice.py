import json
import os
import subprocess
import sys
import tempfile
import unittest
from unittest import mock

HERE = os.path.dirname(os.path.abspath(__file__))
sys.path.insert(0, HERE)
TMP = tempfile.mkdtemp()
os.environ["VOICE_STUDIO_CACHE"] = os.path.join(TMP, "cache")
import tts  # noqa: E402
import narrate  # noqa: E402
import podcast  # noqa: E402

SCRIPT = """# lesson 1 intro (not read)
Welcome. In this lesson we build a small server, step by step, and test it.

[pause 0.5]

First, the test. It fails, because the server doesn't exist yet. That's the point.
"""


class Fake:
    def __enter__(self):
        self.old = os.environ.get("VOICE_STUDIO_FAKE")
        os.environ["VOICE_STUDIO_FAKE"] = "1"

    def __exit__(self, *a):
        if self.old is None:
            os.environ.pop("VOICE_STUDIO_FAKE", None)
        else:
            os.environ["VOICE_STUDIO_FAKE"] = self.old


class EstimateTest(unittest.TestCase):
    def test_estimate_counts_only_uncached(self):
        e = tts.estimate(["hello world", "x" * 1000], "v-est", "eleven_v4")
        self.assertEqual(e["new_characters"], 1011)
        self.assertEqual(e["approx_credits"], 1011)
        self.assertAlmostEqual(e["approx_usd_api_price"], 0.081, places=3)
        self.assertEqual(tts.estimate(["abcd"], "v", "eleven_flash_v2_5")["approx_credits"], 2)

    def test_no_spend_without_approval(self):
        os.environ.pop("VOICE_STUDIO_FAKE", None)
        with mock.patch.object(tts, "_call_api", side_effect=AssertionError("API must not be called")):
            with self.assertRaises(tts.SpendNotApproved):
                tts.synthesize("never generated", "v1", approved=False)

    def test_cache_hit_spends_nothing(self):
        with Fake():
            tts.synthesize("cached line", "v1")
        os.environ.pop("VOICE_STUDIO_FAKE", None)
        with mock.patch.object(tts, "_call_api", side_effect=AssertionError("API must not be called")):
            self.assertTrue(tts.synthesize("cached line", "v1", approved=False).endswith(".mp3"))
        self.assertEqual(tts.estimate(["cached line"], "v1")["new_characters"], 0)

    def test_cache_key_changes_with_voice_and_model(self):
        k = tts.cache_key("hi", "a", "m")
        self.assertNotEqual(k, tts.cache_key("hi", "b", "m"))
        self.assertNotEqual(k, tts.cache_key("hi", "a", "n"))


class KeyTest(unittest.TestCase):
    def test_env_key(self):
        with mock.patch.dict(os.environ, {"ELEVENLABS_API_KEY": " abc "}):
            self.assertEqual(tts.api_key(), "abc")

    def test_keychain_on_mac(self):
        fake = mock.Mock(returncode=0, stdout="from-keychain\n")
        with mock.patch.dict(os.environ, {"ELEVENLABS_API_KEY": ""}), mock.patch.object(tts.sys, "platform", "darwin"), \
                mock.patch.object(tts.shutil, "which", return_value="/usr/bin/security"), \
                mock.patch.object(tts.subprocess, "run", return_value=fake) as run:
            self.assertEqual(tts.api_key(), "from-keychain")
            self.assertEqual(run.call_args[0][0][:3], ["security", "find-generic-password", "-s"])

    def test_no_key_message(self):
        with mock.patch.dict(os.environ, {"ELEVENLABS_API_KEY": ""}), mock.patch.object(tts.sys, "platform", "linux"):
            with self.assertRaises(RuntimeError) as e:
                tts.api_key()
            self.assertIn("Keychain", str(e.exception))


class NarrateTest(unittest.TestCase):
    def test_parse(self):
        items = narrate.parse_script(SCRIPT)
        self.assertEqual(len(items), 3)
        self.assertEqual(items[1], {"pause": 0.5})
        self.assertNotIn("lesson 1 intro", json.dumps(items))

    def test_srt_split_and_times(self):
        srt = narrate.build_srt([(0.0, 10.0, "One sentence here. " * 8)])
        self.assertTrue(srt.startswith("1\n00:00:00,000 --> "))
        self.assertIn("\n2\n", srt)
        self.assertIn("--> 00:00:10,000", srt)

    def test_refuses_without_yes(self):
        os.environ.pop("VOICE_STUDIO_FAKE", None)
        with self.assertRaises(tts.SpendNotApproved):
            narrate.run("A brand new line that is not cached.", "v9", "eleven_v4", False, os.path.join(TMP, "x"))

    def test_full_pipeline_with_video(self):
        with Fake(), tempfile.TemporaryDirectory() as d:
            video = os.path.join(d, "screen.mp4")
            subprocess.run(["ffmpeg", "-loglevel", "error", "-y", "-f", "lavfi", "-i", "testsrc=size=320x240:rate=10",
                            "-t", "2", "-pix_fmt", "yuv420p", video], check=True)
            r = narrate.run(SCRIPT, "v1", "eleven_v4", False, d, video)
            self.assertGreater(r["seconds"], 5)
            self.assertAlmostEqual(tts.duration(r["audio"]), r["seconds"], delta=0.6)
            self.assertGreaterEqual(tts.duration(r["video"]), r["seconds"] - 0.6)  # last frame held
            with open(r["subtitles"], encoding="utf-8") as f:
                self.assertIn("First, the test.", f.read())
            # second run: everything cached
            self.assertEqual(narrate.run(SCRIPT, "v1", "eleven_v4", False, d)["estimate"]["new_characters"], 0)


class PodcastTest(unittest.TestCase):
    DIALOGUE = "A: Today: why your backtest lies.\nB: Wait, lies?\nB: Really?\nA: Yes. Lookahead bias.\n"

    def test_parse_merges_same_speaker(self):
        turns = podcast.parse_dialogue(self.DIALOGUE)
        self.assertEqual([s for s, _ in turns], ["A", "B", "A"])
        self.assertEqual(turns[1][1], "Wait, lies? Really?")

    def test_bad_lines(self):
        with self.assertRaises(ValueError):
            podcast.parse_dialogue("A: hi\nhello there")
        with self.assertRaises(ValueError):
            podcast.parse_dialogue("A: only one host")

    def test_episode(self):
        with Fake(), tempfile.TemporaryDirectory() as d:
            r = podcast.run(self.DIALOGUE, {"A": "va", "B": "vb"}, "eleven_v4", False, os.path.join(d, "ep.mp3"))
            self.assertTrue(os.path.exists(r["transcript"]))
            self.assertGreater(r["seconds"], 3)


class CliTest(unittest.TestCase):
    def test_say_without_yes_exits_3(self):
        with tempfile.TemporaryDirectory() as d:
            p = os.path.join(d, "t.txt")
            with open(p, "w") as f:
                f.write("A sentence that costs money.")
            env = {k: v for k, v in os.environ.items() if k != "VOICE_STUDIO_FAKE"}
            r = subprocess.run([sys.executable, os.path.join(HERE, "tts.py"), "say", p, "--voice", "v"], capture_output=True, text=True, env=env)
            self.assertEqual(r.returncode, 3)
            self.assertIn('"new_characters": 28', r.stdout)


if __name__ == "__main__":
    unittest.main()
