"""Personal MCP server: tasks and notes for Claude.
Run: uv run --with mcp server.py   (or: pip install mcp && python3 server.py)
Data is stored in ~/.my-mcp/data.json (override with MY_MCP_DATA)."""
import json
import os

from mcp.server import MCPServer
from mcp.server.mcpserver.exceptions import ToolError

from store import Store

DEFAULT_PATH = os.path.expanduser(os.environ.get("MY_MCP_DATA", "~/.my-mcp/data.json"))


def make_server(path=DEFAULT_PATH):
    store = Store(path)
    mcp = MCPServer("my-mcp", instructions="The user's personal tasks and notes.")

    def as_json(x):
        return json.dumps(x, ensure_ascii=False)

    def safe(fn, *args):
        # An expected error (bad input, a task that doesn't exist) goes back to Claude with the explanation.
        # Without this, the SDK hides the message and Claude only sees "Error executing tool".
        try:
            return as_json(fn(*args))
        except (ValueError, KeyError) as e:
            raise ToolError(e.args[0] if e.args else str(e))

    @mcp.tool()
    def add_task(title: str, due: str | None = None) -> str:
        """Adds a task. due: due date as YYYY-MM-DD (optional)."""
        return safe(store.add_task, title, due)

    @mcp.tool()
    def list_tasks(today: str | None = None) -> str:
        """Open tasks sorted by due date, with an overdue flag on late ones."""
        return safe(store.list_tasks, today)

    @mcp.tool()
    def complete_task(task_id: int) -> str:
        """Marks a task as done."""
        return safe(store.complete_task, task_id)

    @mcp.tool()
    def add_note(title: str, text: str) -> str:
        """Saves a note."""
        return safe(store.add_note, title, text)

    @mcp.tool()
    def search_notes(query: str) -> str:
        """Searches notes by a word in the title or text."""
        return safe(store.search_notes, query)

    return mcp


if __name__ == "__main__":
    make_server().run()
