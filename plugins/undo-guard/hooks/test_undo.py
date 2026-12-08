import json
import os
import subprocess
import sys
import tempfile
import unittest

HERE = os.path.dirname(os.path.abspath(__file__))
sys.path.insert(0, HERE)
import undo  # noqa: E402


class UndoTest(unittest.TestCase):
    def setUp(self):
        self.tmp = tempfile.TemporaryDirectory()
        self.root = os.path.realpath(self.tmp.name)
        self.f = os.path.join(self.root, "app.py")
        with open(self.f, "w") as fh:
            fh.write("v1")

    def tearDown(self):
        self.tmp.cleanup()

    def test_backup_then_restore_latest(self):
        undo.backup(self.root, "app.py")
        with open(self.f, "w") as fh:
            fh.write("v2 overwritten")
        undo.restore(self.root)
        self.assertEqual(open(self.f).read(), "v1")

    def test_restore_is_itself_undoable(self):
        undo.backup(self.root, self.f)
        with open(self.f, "w") as fh:
            fh.write("v2")
        undo.restore(self.root)
        undo.restore(self.root)  # newest backup is now "v2", saved by the first restore
        self.assertEqual(open(self.f).read(), "v2")

    def test_new_file_is_not_backed_up(self):
        self.assertIsNone(undo.backup(self.root, "does_not_exist.py"))
        self.assertEqual(undo.read_log(self.root), [])

    def test_keeps_only_newest(self):
        old = undo.KEEP
        undo.KEEP = 3
        try:
            for _ in range(5):
                undo.backup(self.root, self.f)
            log = undo.read_log(self.root)
            self.assertEqual(len(log), 3)
            files = [x for x in os.listdir(undo.undo_dir(self.root)) if x != "log.jsonl"]
            self.assertEqual(len(files), 3)
        finally:
            undo.KEEP = old

    def test_hook_never_blocks(self):
        payload = json.dumps({"cwd": self.root, "tool_name": "Write", "tool_input": {"file_path": self.f}})
        r = subprocess.run([sys.executable, os.path.join(HERE, "undo.py"), "backup"], input=payload, text=True)
        self.assertEqual(r.returncode, 0)
        self.assertEqual(len(undo.read_log(self.root)), 1)

    def test_restore_unknown_id(self):
        undo.backup(self.root, self.f)
        with self.assertRaises(SystemExit):
            undo.restore(self.root, "nope")


if __name__ == "__main__":
    unittest.main()
