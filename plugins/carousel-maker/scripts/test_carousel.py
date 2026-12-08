import os
import sys
import tempfile
import unittest

HERE = os.path.dirname(os.path.abspath(__file__))
sys.path.insert(0, HERE)
import carousel  # noqa: E402

MD = """# 3 hooks I use every day
Swipe →
---
## 1. Run tests after every edit
```json
{"matcher": "Edit|Write"}
```
---
# בדיקה בעברית
- נקודה ראשונה עם `code`
- **חשוב**
"""


class CarouselTest(unittest.TestCase):
    def test_split(self):
        self.assertEqual(len(carousel.split_slides(MD)), 3)

    def test_direction(self):
        s = carousel.split_slides(MD)
        self.assertEqual(carousel.direction(s[0]), "ltr")
        self.assertEqual(carousel.direction(s[2]), "rtl")

    def test_code_is_escaped_and_ltr(self):
        h = carousel.md_to_html('```html\n<script>alert(1)</script>\n```')
        self.assertIn("&lt;script&gt;", h)
        self.assertIn('dir="ltr"', h)

    def test_lists_and_inline(self):
        h = carousel.md_to_html("- a **b**\n- `c`\n\n1. one\n2. two")
        self.assertIn("<ul><li>a <strong>b</strong></li><li><code", h)
        self.assertIn("<ol><li>one</li><li>two</li></ol>", h)

    def test_counter_and_handle(self):
        h = carousel.slide_html("# hi", 2, 5, {"handle": "@me"})
        self.assertIn("2/5", h)
        self.assertIn("@me", h)

    def test_handle_stays_ltr_on_rtl_slide(self):
        h = carousel.slide_html("# שלום עולם", 1, 1, {"handle": "@me"})
        self.assertIn('<span dir="ltr">@me</span>', h)

    def test_html_only_build(self):
        with tempfile.TemporaryDirectory() as d:
            files = carousel.build(MD, d, html_only=True)
            self.assertEqual(len(files), 3)
            with open(files[2], encoding="utf-8") as f:
                self.assertIn('dir="rtl"', f.read())

    def test_empty_is_error(self):
        with self.assertRaises(ValueError):
            carousel.build("  \n---\n ", tempfile.gettempdir(), html_only=True)

    @unittest.skipUnless(carousel.find_chrome(), "Chrome not installed")
    def test_png_render(self):
        with tempfile.TemporaryDirectory() as d:
            files = carousel.build(MD, d)
            pngs = [f for f in files if f.endswith(".png")]
            self.assertEqual(len(pngs), 3)
            with open(pngs[0], "rb") as f:
                head = f.read(24)
            self.assertEqual(head[:8], b"\x89PNG\r\n\x1a\n")
            w = int.from_bytes(head[16:20], "big")
            h = int.from_bytes(head[20:24], "big")
            self.assertEqual((w, h), (1080, 1350))


if __name__ == "__main__":
    unittest.main()
