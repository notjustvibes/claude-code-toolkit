import http.server
import json
import os
import subprocess
import sys
import tempfile
import threading
import unittest

HERE = os.path.dirname(os.path.abspath(__file__))
sys.path.insert(0, HERE)
import watch  # noqa: E402


def page(price):
    return f'<html><head><script type="application/ld+json">{{"@type":"Product","offers":{{"price":"{price}"}}}}</script></head><body>x</body></html>'


class FakeWeb:
    def __init__(self, pages, robots=""):
        self.pages, self.robots, self.calls = pages, robots, []

    def __call__(self, url):
        self.calls.append(url)
        if url.endswith("/robots.txt"):
            return self.robots
        return self.pages[url]


class ExtractTest(unittest.TestCase):
    def test_jsonld_meta_itemprop(self):
        self.assertEqual(watch.extract_price(page("1,299.00")), 1299.0)
        self.assertEqual(watch.extract_price('<meta property="product:price:amount" content="49.90">'), 49.9)
        self.assertEqual(watch.extract_price('<span itemprop="price" content="12,50">'), 12.5)
        self.assertIsNone(watch.extract_price("<p>no price</p>"))

    def test_custom_pattern(self):
        self.assertEqual(watch.extract_price('<b class="p">₪ 349</b>', r'class="p">\D*([\d.,]+)'), 349.0)


class CheckTest(unittest.TestCase):
    def setUp(self):
        self.notes = []
        self.notifier = lambda t, m: self.notes.append((t, m))

    def test_target_alert_fires_once(self):
        web = FakeWeb({"https://shop.example/p": page("120")})
        w = {"name": "kettle", "url": "https://shop.example/p", "below": 100}
        st = {}
        watch.check_one(w, st, web, now=1, force=True, notifier=self.notifier)
        web.pages["https://shop.example/p"] = page("95")
        r = watch.check_one(w, st, web, now=2, force=True, notifier=self.notifier)
        self.assertTrue(r["alert"])
        watch.check_one(w, st, web, now=3, force=True, notifier=self.notifier)  # still 95: no repeat alert
        self.assertEqual(len(self.notes), 1)
        self.assertEqual(len(st["kettle"]["history"]), 3)

    def test_drop_without_target(self):
        web = FakeWeb({"https://s.example/p": page("50")})
        w = {"name": "x", "url": "https://s.example/p"}
        st = {}
        watch.check_one(w, st, web, now=1, force=True, notifier=self.notifier)
        web.pages["https://s.example/p"] = page("45")
        watch.check_one(w, st, web, now=2, force=True, notifier=self.notifier)
        self.assertIn("50 -> 45", self.notes[0][1])

    def test_not_due(self):
        web = FakeWeb({"https://s.example/p": page("50")})
        st = {"x": {"checked": 1000}}
        r = watch.check_one({"name": "x", "url": "https://s.example/p", "every_hours": 6}, st, web, now=2000)
        self.assertEqual(r["status"], "not due")
        self.assertEqual(web.calls, [])

    def test_robots_blocks(self):
        web = FakeWeb({"https://s.example/p": page("50")}, robots="User-agent: *\nDisallow: /")
        r = watch.check_one({"name": "x", "url": "https://s.example/p"}, {}, web, force=True)
        self.assertEqual(r["status"], "blocked by robots.txt")
        self.assertNotIn("https://s.example/p", web.calls)

    def test_change_mode_ignores_scripts(self):
        web = FakeWeb({"https://s.example/a": "<p>Appointments: none</p><script>t=1</script>"})
        w = {"name": "a", "url": "https://s.example/a", "mode": "change"}
        st = {}
        self.assertEqual(watch.check_one(w, st, web, force=True, notifier=self.notifier)["status"], "baseline saved")
        web.pages[w["url"]] = "<p>Appointments: none</p><script>t=2</script>"
        self.assertEqual(watch.check_one(w, st, web, force=True, notifier=self.notifier)["status"], "no change")
        web.pages[w["url"]] = "<p>Appointments: Monday 10:00</p>"
        self.assertEqual(watch.check_one(w, st, web, force=True, notifier=self.notifier)["status"], "changed")


class Handler(http.server.BaseHTTPRequestHandler):
    price = "80"

    def do_GET(self):
        body = ("User-agent: *\nAllow: /\n" if self.path == "/robots.txt" else page(Handler.price)).encode()
        self.send_response(200)
        self.send_header("Content-Type", "text/html; charset=utf-8")
        self.end_headers()
        self.wfile.write(body)

    def log_message(self, *a):
        pass


class EndToEndTest(unittest.TestCase):
    def test_cli_against_local_server(self):
        srv = http.server.HTTPServer(("127.0.0.1", 0), Handler)
        threading.Thread(target=srv.serve_forever, daemon=True).start()
        url = f"http://127.0.0.1:{srv.server_port}/item"
        try:
            with tempfile.TemporaryDirectory() as d:
                cfg = os.path.join(d, "watches.json")
                run = lambda *a: subprocess.run([sys.executable, os.path.join(HERE, "watch.py"), *a, "--config", cfg],  # noqa: E731
                                                capture_output=True, text=True, env={**os.environ, "NTFY_TOPIC": ""})
                self.assertEqual(run("add", "item", url, "--below", "75").returncode, 0)
                self.assertEqual(run("check").returncode, 0)
                Handler.price = "70"
                out = run("check", "--force").stdout
                self.assertIn("Price alert: item", out)
                with open(os.path.join(d, ".price-watch-state.json")) as f:
                    self.assertEqual(json.load(f)["item"]["price"], 70.0)
                self.assertNotEqual(run("add", "x", url, "--every-hours", "0.1").returncode, 0)
        finally:
            srv.shutdown()
            srv.server_close()


if __name__ == "__main__":
    unittest.main()
