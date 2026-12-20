import tempfile
import unittest
from datetime import date, timedelta
from pathlib import Path

from database import TaskDatabase


class TaskDatabaseTests(unittest.TestCase):
    def setUp(self):
        self.temp_dir = tempfile.TemporaryDirectory()
        self.db = TaskDatabase(Path(self.temp_dir.name) / "test_tasks.db")

    def tearDown(self):
        self.temp_dir.cleanup()

    def sample(self, **overrides):
        data = {"title": "Study Python", "description": "Review functions",
                "category": "Learning", "priority": "High", "due_date": "2026-12-25"}
        data.update(overrides)
        return data

    def test_add_and_retrieve_task(self):
        task_id = self.db.add_task(self.sample())
        task = self.db.get_task(task_id)
        self.assertEqual(task["title"], "Study Python")
        self.assertEqual(task["status"], "Pending")

    def test_reject_empty_title(self):
        with self.assertRaisesRegex(ValueError, "title"):
            self.db.add_task(self.sample(title="  "))

    def test_reject_invalid_priority(self):
        with self.assertRaisesRegex(ValueError, "Priority"):
            self.db.add_task(self.sample(priority="Urgent"))

    def test_reject_invalid_due_date(self):
        with self.assertRaisesRegex(ValueError, "YYYY-MM-DD"):
            self.db.add_task(self.sample(due_date="25/12/2026"))

    def test_update_task(self):
        task_id = self.db.add_task(self.sample())
        self.db.update_task(task_id, self.sample(title="Practice SQL", priority="Low"))
        task = self.db.get_task(task_id)
        self.assertEqual(task["title"], "Practice SQL")
        self.assertEqual(task["priority"], "Low")

    def test_complete_and_reopen_task(self):
        task_id = self.db.add_task(self.sample())
        self.db.set_completed(task_id)
        self.assertEqual(self.db.get_task(task_id)["status"], "Completed")
        self.assertIsNotNone(self.db.get_task(task_id)["completed_at"])
        self.db.set_completed(task_id, False)
        self.assertEqual(self.db.get_task(task_id)["status"], "Pending")
        self.assertIsNone(self.db.get_task(task_id)["completed_at"])

    def test_delete_task(self):
        task_id = self.db.add_task(self.sample())
        self.db.delete_task(task_id)
        self.assertIsNone(self.db.get_task(task_id))

    def test_filter_by_status_priority_category_and_search(self):
        self.db.add_task(self.sample())
        self.db.add_task(self.sample(title="Buy groceries", category="Personal", priority="Low"))
        self.assertEqual(len(self.db.list_tasks(status="Pending")), 2)
        self.assertEqual(len(self.db.list_tasks(priority="High")), 1)
        self.assertEqual(len(self.db.list_tasks(category="Personal")), 1)
        self.assertEqual(len(self.db.list_tasks(search="groceries")), 1)

    def test_list_categories(self):
        self.db.add_task(self.sample())
        self.db.add_task(self.sample(title="Read", category="Personal"))
        self.assertEqual(self.db.list_categories(), ["Learning", "Personal"])

    def test_progress_summary(self):
        first = self.db.add_task(self.sample())
        self.db.add_task(self.sample(title="Write tests", priority="Medium"))
        self.db.set_completed(first)
        summary = self.db.get_summary()
        self.assertEqual(summary["total"], 2)
        self.assertEqual(summary["completed"], 1)
        self.assertEqual(summary["pending"], 1)
        self.assertEqual(summary["completion_rate"], 50.0)

    def test_empty_summary(self):
        self.assertEqual(self.db.get_summary()["completion_rate"], 0.0)

    def test_overdue_count_only_includes_pending_tasks(self):
        yesterday = (date.today() - timedelta(days=1)).isoformat()
        pending_id = self.db.add_task(self.sample(title="Past due", due_date=yesterday))
        completed_id = self.db.add_task(self.sample(title="Finished past due", due_date=yesterday))
        self.db.set_completed(completed_id)
        self.assertEqual(self.db.get_summary()["overdue"], 1)
        self.db.set_completed(pending_id)
        self.assertEqual(self.db.get_summary()["overdue"], 0)

    def test_missing_task_updates_raise(self):
        with self.assertRaises(LookupError):
            self.db.update_task(999, self.sample())
        with self.assertRaises(LookupError):
            self.db.set_completed(999)
        with self.assertRaises(LookupError):
            self.db.delete_task(999)

    def test_persistence_after_reopening_database(self):
        self.db.add_task(self.sample())
        reopened = TaskDatabase(self.db.db_path)
        self.assertEqual(len(reopened.list_tasks()), 1)


if __name__ == "__main__":
    unittest.main()
