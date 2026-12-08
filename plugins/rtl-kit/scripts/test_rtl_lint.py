import os
import subprocess
import sys
import tempfile
import unittest

HERE = os.path.dirname(os.path.abspath(__file__))
sys.path.insert(0, HERE)
from rtl_lint import lint_text  # noqa: E402


def msgs(text, ext):
    return [m for _, _, m in lint_text(text, ext)]


class CssTest(unittest.TestCase):
    def test_physical_properties(self):
        out = msgs(".a { margin-left: 4px; padding-right: 2px; border-left-width: 1px; }", ".css")
        self.assertEqual(len(out), 3)
        self.assertIn("margin-inline-start", out[0])
        self.assertIn("border-inline-start-width", out[2])

    def test_values(self):
        out = msgs(".a { text-align: left; float: right }", ".css")
        self.assertIn("text-align: start", out[0])
        self.assertIn("float: inline-end", out[1])

    def test_logical_is_fine(self):
        self.assertEqual(msgs(".a { margin-inline-start: 4px; text-align: start; inset-inline-end: 0 }", ".css"), [])

    def test_position_left(self):
        self.assertEqual(len(msgs(".a { position: absolute; left: 0 }", ".css")), 1)

    def test_does_not_flag_similar_names(self):
        self.assertEqual(msgs(".a { scroll-margin-left-x: 0; --left-gap: 2px }", ".css"), [])

    def test_ignore_comment(self):
        self.assertEqual(msgs(".logo { margin-left: 4px; } /* rtl-ignore */", ".css"), [])


class TailwindTest(unittest.TestCase):
    def test_classes(self):
        out = msgs('<div className="ml-4 pr-2 text-left md:rounded-l-lg flex">', ".tsx")
        self.assertEqual(len(out), 4)
        self.assertIn("'ms-4'", out[0])
        self.assertIn("'md:rounded-s-lg'", out[3])

    def test_negative_and_arbitrary(self):
        out = msgs('<div class="-ml-2 left-[3px]">', ".html")
        self.assertIn("'-ms-2'", out[0])
        self.assertIn("'start-[3px]'", out[1])

    def test_logical_classes_ok(self):
        self.assertEqual(msgs('<div className="ms-4 pe-2 text-start rounded-s-lg border-s">', ".jsx"), [])

    def test_lookalikes_ok(self):
        self.assertEqual(msgs('<div className="html-left border-lime-500 rounded-lg text-lg">', ".jsx"), [])

    def test_space_x(self):
        self.assertEqual(len(msgs('<ul className="flex space-x-4">', ".jsx")), 1)
        self.assertEqual(msgs('<ul className="flex space-x-4 rtl:space-x-reverse">', ".jsx"), [])

    def test_clsx(self):
        self.assertEqual(len(msgs("const c = clsx('pl-3', active && 'font-bold')", ".ts")), 1)


class HtmlTest(unittest.TestCase):
    def test_missing_dir(self):
        self.assertTrue(any("dir" in m for m in msgs('<html lang="ar">\n<body></body></html>', ".html")))

    def test_has_dir(self):
        self.assertEqual(msgs('<html lang="he" dir="rtl"><body></body></html>', ".html"), [])


class CliTest(unittest.TestCase):
    def test_exit_codes_and_skips_node_modules(self):
        with tempfile.TemporaryDirectory() as d:
            os.makedirs(os.path.join(d, "node_modules"))
            with open(os.path.join(d, "node_modules", "x.css"), "w") as f:
                f.write(".a{margin-left:1px}")
            with open(os.path.join(d, "ok.css"), "w") as f:
                f.write(".a{margin-inline-start:1px}")
            r = subprocess.run([sys.executable, os.path.join(HERE, "rtl_lint.py"), d], capture_output=True, text=True)
            self.assertEqual(r.returncode, 0, r.stdout)
            with open(os.path.join(d, "bad.css"), "w") as f:
                f.write(".a{padding-left:1px}")
            r = subprocess.run([sys.executable, os.path.join(HERE, "rtl_lint.py"), d], capture_output=True, text=True)
            self.assertEqual(r.returncode, 1)
            self.assertIn("bad.css:1", r.stdout)


if __name__ == "__main__":
    unittest.main()
