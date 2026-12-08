import asyncio
import json
import os
import tempfile
import unittest

try:
    from mcp import Client
    from server import make_server
    HAVE_MCP = True
except ModuleNotFoundError as e:
    if e.name != "mcp":
        raise
    HAVE_MCP = False


def call(server, name, args=None):
    async def go():
        async with Client(server) as c:
            if name == "__list__":
                return [t.name for t in (await c.list_tools()).tools]
            return await c.call_tool(name, args or {})
    return asyncio.run(go())


@unittest.skipUnless(HAVE_MCP, "mcp package not installed (uv run / pip install mcp)")
class TestServer(unittest.TestCase):
    def setUp(self):
        self.server = make_server(os.path.join(tempfile.mkdtemp(), "data.json"))

    def test_exposes_tools(self):
        self.assertEqual(
            sorted(call(self.server, "__list__")),
            ["add_note", "add_task", "complete_task", "list_tasks", "search_notes"],
        )

    def test_add_then_list_through_mcp(self):
        call(self.server, "add_task", {"title": "Pay property tax", "due": "2026-12-10"})
        r = call(self.server, "list_tasks", {"today": "2026-12-07"})
        self.assertFalse(r.is_error)
        tasks = json.loads(r.content[0].text)
        self.assertEqual(tasks[0]["title"], "Pay property tax")

    def test_error_is_reported_not_crash(self):
        r = call(self.server, "complete_task", {"task_id": 999})
        self.assertTrue(r.is_error)
        self.assertIn("999", r.content[0].text)


if __name__ == "__main__":
    unittest.main()
