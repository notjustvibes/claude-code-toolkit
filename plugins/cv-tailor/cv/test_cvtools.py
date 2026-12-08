import os
import sys
import tempfile
import unittest

HERE = os.path.dirname(os.path.abspath(__file__))
sys.path.insert(0, HERE)
import cvtools  # noqa: E402

JOB = """Senior Backend Engineer. You will design REST APIs in Python and Go, run services on Kubernetes,
and own PostgreSQL performance. Experience with event-driven systems (Kafka) is a plus. CI/CD with GitHub Actions.
Python and Kubernetes experience required. Strong REST APIs design."""
CV = """# Dana Levi
## Experience
### Backend Developer, Acme (2019-2024)
- Built REST APIs in Python serving 2M requests a day
- Cut PostgreSQL query time by 40%
"""


class KeywordTest(unittest.TestCase):
    def test_found_and_missing(self):
        r = cvtools.keyword_report(JOB, CV)
        self.assertIn("python", r["found"])
        self.assertIn("postgresql", r["found"])
        self.assertIn("kubernetes", r["missing"])
        self.assertIn("kafka", r["missing"])
        self.assertNotIn("experience", r["found"] + r["missing"])

    def test_special_chars(self):
        r = cvtools.keyword_report("We use C# and C++ and Node.js daily. C# C++ Node.js", "I write C# every day")
        self.assertIn("c#", r["found"])
        self.assertIn("c++", r["missing"])

    def test_no_partial_matches(self):
        r = cvtools.keyword_report("Go Go Go developer", "Google Ads")
        self.assertIn("go", r["missing"])


class ClaimsTest(unittest.TestCase):
    def test_flags_invented_numbers_and_names(self):
        tailored = CV.replace("40%", "60%") + "- Led migration to Kubernetes at Acme\n"
        new = {c["value"] for c in cvtools.claims_report(CV, tailored)}
        self.assertIn("60%", new)
        self.assertIn("Kubernetes", new)
        self.assertNotIn("Acme", new)

    def test_rewording_is_fine(self):
        tailored = CV.replace("Built REST APIs", "Designed and built REST APIs")
        self.assertEqual(cvtools.claims_report(CV, tailored), [])


class HtmlTest(unittest.TestCase):
    def test_md_to_html(self):
        h = cvtools.md_to_html(CV)
        self.assertIn("<h1>Dana Levi</h1>", h)
        self.assertIn("<li>Cut PostgreSQL", h)
        self.assertIn('dir="ltr"', h)
        self.assertIn('dir="rtl"', cvtools.md_to_html("# דנה לוי\nמפתחת backend"))

    @unittest.skipUnless(cvtools.find_chrome(), "no chrome")
    def test_pdf(self):
        with tempfile.TemporaryDirectory() as d:
            md = os.path.join(d, "cv.md")
            with open(md, "w") as f:
                f.write(CV)
            out = cvtools.to_pdf(md, os.path.join(d, "cv.pdf"))
            with open(out, "rb") as f:
                self.assertEqual(f.read(5), b"%PDF-")


if __name__ == "__main__":
    unittest.main()
