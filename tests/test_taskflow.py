"""Valid, invalid and boundary tests for every phase of the system."""
import json
import sys
import tempfile
import unittest
from datetime import date
from pathlib import Path

sys.path.insert(0, str(Path(__file__).resolve().parents[1]))

from taskflow import analytics as A
from taskflow.exceptions import StorageError, TaskNotFoundError, ValidationError
from taskflow.manager import TaskManager
from taskflow.models import Task, parse_date, suggest_priority
from taskflow.storage import JsonStorage, export_csv, import_csv

TODAY = date(2026, 12, 6)


def make_manager(records=None):
    path = Path(tempfile.mkdtemp()) / "tasks.json"
    if records is not None:
        path.write_text(json.dumps(records))
    return TaskManager(JsonStorage(path), today=lambda: TODAY)


def rec(**kw):
    base = dict(id=1, title="Task", category="Work", due_date="2026-12-10", priority="Medium", status="Pending",
                estimated_minutes=30, description="", created_at="2026-12-01", completed_at=None)
    return base | kw


class TestModelValidation(unittest.TestCase):
    # valid
    def test_valid_task_is_normalised(self):
        t = Task(1, "  Write report  ", "work", "2026-12-10", priority="high")
        self.assertEqual((t.title, t.category, t.priority), ("Write report", "Work", "High"))

    # boundary
    def test_title_length_boundaries(self):
        Task(1, "a", "Work", "2026-12-10")
        Task(1, "a" * 80, "Work", "2026-12-10")
        for bad in ("", "   ", "a" * 81):
            with self.assertRaises(ValidationError):
                Task(1, bad, "Work", "2026-12-10")

    def test_minutes_boundaries(self):
        Task(1, "x", "Work", "2026-12-10", estimated_minutes=1)
        Task(1, "x", "Work", "2026-12-10", estimated_minutes=1440)
        for bad in (0, 1441, -5, "abc", None):
            with self.assertRaises(ValidationError):
                Task(1, "x", "Work", "2026-12-10", estimated_minutes=bad)

    # invalid
    def test_invalid_dates_rejected(self):
        for bad in ("2026-13-01", "2026-02-30", "06/12/2026", "tomorrow", "", None):
            with self.assertRaises(ValidationError):
                parse_date(bad)

    def test_invalid_choices_rejected(self):
        with self.assertRaises(ValidationError):
            Task(1, "x", "Hobby", "2026-12-10")
        with self.assertRaises(ValidationError):
            Task(1, "x", "Work", "2026-12-10", priority="Urgent")
        with self.assertRaises(ValidationError):
            Task(1, "x", "Work", "2026-12-10", status="Done")

    def test_invalid_id_rejected(self):
        for bad in (0, -1, "abc"):
            with self.assertRaises(ValidationError):
                Task(bad, "x", "Work", "2026-12-10")

    def test_completed_requires_completion_date(self):
        with self.assertRaises(ValidationError):
            Task(1, "x", "Work", "2026-12-10", status="Completed")

    def test_priority_rule_boundaries(self):
        self.assertEqual(suggest_priority(date(2026, 12, 6), TODAY), "High")    # today
        self.assertEqual(suggest_priority(date(2026, 12, 8), TODAY), "High")    # +2
        self.assertEqual(suggest_priority(date(2026, 12, 9), TODAY), "Medium")  # +3
        self.assertEqual(suggest_priority(date(2026, 12, 13), TODAY), "Medium") # +7
        self.assertEqual(suggest_priority(date(2026, 12, 14), TODAY), "Low")    # +8


class TestManager(unittest.TestCase):
    def test_add_assigns_incrementing_ids_and_auto_priority(self):
        m = make_manager()
        a = m.add("First", "Study", "2026-12-07")
        b = m.add("Second", "Work", "2026-12-30", priority="low")
        self.assertEqual((a.id, b.id), (1, 2))
        self.assertEqual((a.priority, b.priority), ("High", "Low"))
        self.assertEqual(a.created_at, "2026-12-06")

    def test_add_today_is_allowed_but_yesterday_is_not(self):
        m = make_manager()
        m.add("Today", "Work", "2026-12-06")
        with self.assertRaises(ValidationError):
            m.add("Yesterday", "Work", "2026-12-05")

    def test_failed_add_does_not_change_data(self):
        m = make_manager()
        with self.assertRaises(ValidationError):
            m.add("", "Work", "2026-12-10")
        self.assertEqual(m.tasks, [])

    def test_persistence_roundtrip(self):
        m = make_manager()
        m.add("Persist me", "Health", "2026-12-20")
        again = TaskManager(m.storage, today=lambda: TODAY)
        self.assertEqual(again.tasks[0].title, "Persist me")

    def test_update_fields(self):
        m = make_manager([rec()])
        t = m.update(1, title="New title", priority="High", estimated_minutes="45")
        self.assertEqual((t.title, t.priority, t.estimated_minutes), ("New title", "High", 45))

    def test_invalid_update_leaves_task_unchanged(self):
        m = make_manager([rec()])
        with self.assertRaises(ValidationError):
            m.update(1, due_date="31/12/2026")
        self.assertEqual(m.get(1).due_date, "2026-12-10")
        with self.assertRaises(ValidationError):
            m.update(1, id=5)                                    # id is not editable

    def test_complete_sets_and_clears_completion_date(self):
        m = make_manager([rec()])
        self.assertEqual(m.complete(1).completed_at, "2026-12-06")
        self.assertIsNone(m.update(1, status="Pending").completed_at)

    def test_delete(self):
        m = make_manager([rec(), rec(id=2)])
        m.delete(1)
        self.assertEqual([t.id for t in m.tasks], [2])

    def test_missing_task_errors(self):
        m = make_manager([rec()])
        for fn in (m.delete, m.complete, m.get):
            with self.assertRaises(TaskNotFoundError):
                fn(99)
        with self.assertRaises(ValidationError):
            m.get("abc")

    def test_search_filters(self):
        m = make_manager([rec(id=1, title="Buy milk", category="Personal"),
                          rec(id=2, title="Write essay", category="Study", due_date="2026-12-01"),
                          rec(id=3, title="Gym", category="Health", status="Completed", completed_at="2026-12-02")])
        self.assertEqual([t.id for t in m.search("MILK")], [1])
        self.assertEqual([t.id for t in m.search(category="study")], [2])
        self.assertEqual([t.id for t in m.search(status="completed")], [3])
        self.assertEqual([t.id for t in m.search(overdue_only=True)], [2])
        self.assertEqual(m.search("nothing-matches"), [])

    def test_sorting(self):
        m = make_manager([rec(id=1, due_date="2026-12-20", priority="Low"), rec(id=2, due_date="2026-12-08", priority="High")])
        self.assertEqual([t.id for t in m.list_tasks("due_date")], [2, 1])
        self.assertEqual([t.id for t in m.list_tasks("priority")], [2, 1])
        with self.assertRaises(ValidationError):
            m.list_tasks("colour")


class TestStorage(unittest.TestCase):
    def test_missing_file_means_empty_store(self):
        self.assertEqual(JsonStorage(Path(tempfile.mkdtemp()) / "none.json").load(), [])

    def test_corrupt_json_raises_storage_error_and_backs_up(self):
        p = Path(tempfile.mkdtemp()) / "tasks.json"
        p.write_text("{ not json")
        with self.assertRaises(StorageError):
            JsonStorage(p).load()
        self.assertTrue(p.with_suffix(".corrupt.json").exists())

    def test_wrong_structure_rejected(self):
        p = Path(tempfile.mkdtemp()) / "tasks.json"
        p.write_text('{"a": 1}')
        with self.assertRaises(StorageError):
            JsonStorage(p).load()

    def test_record_with_bad_data_is_reported_on_load(self):
        with self.assertRaises(ValidationError):
            make_manager([rec(category="Nonsense")])

    def test_csv_export_import_roundtrip(self):
        m = make_manager([rec(), rec(id=2, status="Completed", completed_at="2026-12-03")])
        path = Path(tempfile.mkdtemp()) / "out.csv"
        export_csv([t.to_dict() for t in m.tasks], path)
        m2 = make_manager()
        self.assertEqual(m2.replace_all(import_csv(path)), 2)
        self.assertEqual(m2.get(2).completed_at, "2026-12-03")

    def test_csv_errors(self):
        with self.assertRaises(StorageError):
            import_csv("/no/such/file.csv")
        bad = Path(tempfile.mkdtemp()) / "bad.csv"
        bad.write_text("foo,bar\n1,2\n")
        with self.assertRaises(StorageError):
            import_csv(bad)

    def test_unwritable_location_raises_storage_error(self):
        with self.assertRaises(StorageError):
            JsonStorage("/proc/forbidden/tasks.json").save([])


class TestAnalytics(unittest.TestCase):
    def setUp(self):
        self.tasks = make_manager([
            rec(id=1, status="Completed", due_date="2026-12-02", created_at="2026-11-30", completed_at="2026-12-01"),  # Tue, on time
            rec(id=2, status="Completed", due_date="2026-12-01", created_at="2026-11-27", completed_at="2026-12-03", category="Study"),  # late
            rec(id=3, status="Pending", due_date="2026-12-04", category="Study"),                                  # overdue
            rec(id=4, status="In Progress", due_date="2026-12-20", priority="High"),
        ]).tasks
        self.df = A.to_dataframe(self.tasks)

    def test_summary_metrics(self):
        s = A.summary(self.df, TODAY)
        self.assertEqual((s["total_tasks"], s["completed"], s["open"], s["overdue"]), (4, 2, 2, 1))
        self.assertEqual(s["completion_rate_pct"], 50.0)
        self.assertEqual(s["on_time_rate_pct"], 50.0)
        self.assertEqual(s["avg_days_to_complete"], 3.5)

    def test_category_table_handles_empty_categories(self):
        t = A.by_category(self.df)
        self.assertEqual(t.loc["Study", "total"], 2)
        self.assertTrue(t.loc["Other", "completion_pct"] != t.loc["Other", "completion_pct"])   # NaN, no crash

    def test_weekly_completions_sum(self):
        self.assertEqual(int(A.weekly_completions(self.df).sum()), 2)

    def test_report_text_and_empty_case(self):
        self.assertIn("PRODUCTIVITY REPORT", A.text_report(self.tasks, TODAY))
        self.assertIn("No tasks yet", A.text_report([], TODAY))


if __name__ == "__main__":
    unittest.main(verbosity=2)
