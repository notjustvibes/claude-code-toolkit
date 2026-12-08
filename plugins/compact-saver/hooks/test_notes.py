import json
import os
import subprocess
import sys
import tempfile
import unittest

HERE = os.path.dirname(os.path.abspath(__file__))
sys.path.insert(0, HERE)
from notes import summarize, render  # noqa: E402

TRANSCRIPT = [
    {"type": "user", "message": {"role": "user", "content": "Add a discount field to the invoice form"}},
    {"type": "assistant", "message": {"role": "assistant", "content": [
        {"type": "tool_use", "name": "Edit", "input": {"file_path": "src/form.py"}},
        {"type": "tool_use", "name": "Bash", "input": {"command": "pytest -q"}}]}},
    {"type": "user", "message": {"role": "user", "content": [
        {"type": "tool_result", "is_error": True, "content": "FAILED test_form.py::test_discount - KeyError: 'discount'"}]}},
    {"type": "user", "message": {"role": "user", "content": "<command-name>/clear</command-name>"}},
    {"type": "user", "message": {"role": "user", "content": "Don't use floats for money, use Decimal"}},
]


class NotesTest(unittest.TestCase):
    def test_summary_keeps_asks_files_commands_errors(self):
        s = summarize(TRANSCRIPT)
        self.assertEqual(s["asks"], ["Add a discount field to the invoice form", "Don't use floats for money, use Decimal"])
        self.assertEqual(s["files"], ["src/form.py"])
        self.assertEqual(s["commands"], ["pytest -q"])
        self.assertIn("KeyError", s["errors"][0])

    def test_render_has_sections(self):
        md = render(summarize(TRANSCRIPT), "manual")
        self.assertIn("## What the user asked", md)
        self.assertIn("Decimal", md)
        self.assertIn("trigger: manual", md)

    def test_hooks_end_to_end(self):
        with tempfile.TemporaryDirectory() as d:
            tp = os.path.join(d, "t.jsonl")
            with open(tp, "w") as f:
                f.write("\n".join(json.dumps(e) for e in TRANSCRIPT) + "\nnot json\n")
            payload = json.dumps({"transcript_path": tp, "cwd": d, "trigger": "auto"})
            subprocess.run([sys.executable, os.path.join(HERE, "save_notes.py")], input=payload, text=True, check=True)
            self.assertTrue(os.path.exists(os.path.join(d, ".claude", "session-notes.md")))
            out = subprocess.run([sys.executable, os.path.join(HERE, "restore_notes.py")],
                                 input=json.dumps({"cwd": d, "source": "compact"}), text=True, capture_output=True, check=True)
            self.assertIn("src/form.py", out.stdout)

    def test_restore_without_notes_prints_nothing(self):
        with tempfile.TemporaryDirectory() as d:
            out = subprocess.run([sys.executable, os.path.join(HERE, "restore_notes.py")],
                                 input=json.dumps({"cwd": d}), text=True, capture_output=True, check=True)
            self.assertEqual(out.stdout, "")


if __name__ == "__main__":
    unittest.main()
