"""Tasks and notes in one JSON file. No dependencies, so it's easy to test."""
import json
import os
from datetime import date


class Store:
    def __init__(self, path):
        self.path = path
        if os.path.exists(path):
            with open(path, encoding="utf-8") as f:
                self.data = json.load(f)
        else:
            self.data = {"next_id": 1, "tasks": [], "notes": []}

    def _save(self):
        os.makedirs(os.path.dirname(self.path) or ".", exist_ok=True)
        tmp = self.path + ".tmp"
        with open(tmp, "w", encoding="utf-8") as f:
            json.dump(self.data, f, ensure_ascii=False, indent=2)
        os.replace(tmp, self.path)

    def _new_id(self):
        i = self.data["next_id"]
        self.data["next_id"] += 1
        return i

    # --- tasks ---
    def add_task(self, title, due=None):
        title = title.strip()
        if not title:
            raise ValueError("A task needs a title")
        if due is not None:
            try:
                date.fromisoformat(due)
            except ValueError:
                raise ValueError("Due date must be YYYY-MM-DD")
        task = {"id": self._new_id(), "title": title, "due": due, "done": False}
        self.data["tasks"].append(task)
        self._save()
        return task

    def list_tasks(self, today=None):
        today = today or date.today().isoformat()
        open_tasks = [dict(t) for t in self.data["tasks"] if not t["done"]]
        for t in open_tasks:
            t["overdue"] = bool(t["due"]) and t["due"] < today
        return sorted(open_tasks, key=lambda t: (t["due"] is None, t["due"] or "", t["id"]))

    def complete_task(self, task_id):
        for t in self.data["tasks"]:
            if t["id"] == task_id:
                t["done"] = True
                self._save()
                return t
        raise KeyError(f"No task {task_id}")

    # --- notes ---
    def add_note(self, title, text):
        if not title.strip():
            raise ValueError("A note needs a title")
        note = {"id": self._new_id(), "title": title.strip(), "text": text}
        self.data["notes"].append(note)
        self._save()
        return note

    def search_notes(self, query):
        q = query.casefold()
        return [n for n in self.data["notes"] if q in n["title"].casefold() or q in n["text"].casefold()]
