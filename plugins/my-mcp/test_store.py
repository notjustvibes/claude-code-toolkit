import os
import tempfile
import unittest

from store import Store


class TestTasks(unittest.TestCase):
    def setUp(self):
        self.path = os.path.join(tempfile.mkdtemp(), "data.json")
        self.s = Store(self.path)

    def test_add_and_list_open_tasks(self):
        # Normal case: add two tasks, both in the open list, sorted by due date
        self.s.add_task("Renew car insurance", due="2026-12-20")
        self.s.add_task("Pay property tax", due="2026-12-10")
        titles = [t["title"] for t in self.s.list_tasks()]
        self.assertEqual(titles, ["Pay property tax", "Renew car insurance"])

    def test_saved_to_disk_and_overdue(self):
        # Edge case: saved to disk (a new server sees it), and flagged overdue relative to today
        t = self.s.add_task("Return library book", due="2026-12-01")
        again = Store(self.path)
        [task] = again.list_tasks(today="2026-12-07")
        self.assertEqual(task["id"], t["id"])
        self.assertTrue(task["overdue"])
        again.complete_task(t["id"])
        self.assertEqual(Store(self.path).list_tasks(), [])

    def test_rejects_bad_input(self):
        # What must not happen: empty title, invalid date, completing a task that doesn't exist
        with self.assertRaises(ValueError):
            self.s.add_task("   ")
        with self.assertRaises(ValueError):
            self.s.add_task("something", due="10/12")
        with self.assertRaises(KeyError):
            self.s.complete_task(999)


class TestNotes(unittest.TestCase):
    def setUp(self):
        self.s = Store(os.path.join(tempfile.mkdtemp(), "data.json"))

    def test_search_notes(self):
        self.s.add_note("Wi-Fi code at my parents'", "Network: Home5, password on a note in the drawer")
        self.s.add_note("Shakshuka recipe", "Tomatoes, peppers, eggs")
        self.assertEqual([n["title"] for n in self.s.search_notes("shakshuka")], ["Shakshuka recipe"])
        self.assertEqual([n["title"] for n in self.s.search_notes("home5")], ["Wi-Fi code at my parents'"])
        self.assertEqual(self.s.search_notes("pizza"), [])


if __name__ == "__main__":
    unittest.main()
