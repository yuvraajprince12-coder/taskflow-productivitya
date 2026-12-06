"""Scripted demonstration: writes outputs/output_trace.txt, charts and the CSV export.

    python scripts/demo.py
Uses a temporary copy of data/tasks.json and a fixed 'today' (2026-12-06) so results are reproducible.
"""
import shutil
import sys
import tempfile
from datetime import date
from pathlib import Path

ROOT = Path(__file__).resolve().parents[1]
sys.path.insert(0, str(ROOT))
from taskflow import analytics, charts
from taskflow.cli import format_table
from taskflow.exceptions import TaskFlowError
from taskflow.manager import TaskManager
from taskflow.storage import JsonStorage, export_csv

OUT = ROOT / "outputs"
TODAY = date(2026, 12, 6)
lines = []


def say(text=""):
    print(text)
    lines.append(text)


def step(title):
    say(f"\n=== {title} " + "=" * max(0, 66 - len(title)))


def attempt(label, fn):
    try:
        r = fn()
        say(f"[OK]       {label}" + (f"  -> {r}" if r is not None else ""))
        return r
    except TaskFlowError as exc:
        say(f"[REJECTED] {label}\n           reason: {exc}")


work = Path(tempfile.mkdtemp()) / "tasks.json"
shutil.copy(ROOT / "data" / "tasks.json", work)
mgr = TaskManager(JsonStorage(work), today=lambda: TODAY)
say(f"TaskFlow demo - reference date {TODAY} - {len(mgr.tasks)} tasks loaded from data/tasks.json")

step("1. DISPLAY: open tasks sorted by priority")
say(format_table(mgr.list_tasks("priority", [t for t in mgr.tasks if t.status != "Completed"])[:8], TODAY))

step("2. ADD: valid tasks (priority is suggested from the due date)")
attempt("add 'Submit lab report' due 2026-12-07", lambda: (lambda t: f"#{t.id} priority={t.priority}")(mgr.add("Submit lab report", "Study", "2026-12-07", estimated_minutes=60)))
attempt("add 'Plan holiday budget' due 2026-12-18", lambda: (lambda t: f"#{t.id} priority={t.priority}")(mgr.add("Plan holiday budget", "Finance", "2026-12-18")))
attempt("add 'Renew gym plan' due 2027-02-01", lambda: (lambda t: f"#{t.id} priority={t.priority}")(mgr.add("Renew gym plan", "Health", "2027-02-01")))

step("3. INVALID INPUT: every case is rejected with a clear message")
attempt("empty title", lambda: mgr.add("   ", "Work", "2026-12-10"))
attempt("unknown category 'Hobby'", lambda: mgr.add("Paint", "Hobby", "2026-12-10"))
attempt("bad date format 06/12/2026", lambda: mgr.add("Paint", "Other", "06/12/2026"))
attempt("impossible date 2026-02-30", lambda: mgr.add("Paint", "Other", "2026-02-30"))
attempt("due date in the past", lambda: mgr.add("Paint", "Other", "2026-11-01"))
attempt("minutes = 'abc'", lambda: mgr.add("Paint", "Other", "2026-12-10", estimated_minutes="abc"))
attempt("priority 'Urgent'", lambda: mgr.add("Paint", "Other", "2026-12-10", priority="Urgent"))

step("4. BOUNDARY VALUES")
attempt("title with exactly 80 characters", lambda: f"#{mgr.add('A' * 80, 'Other', '2026-12-20').id}")
attempt("title with 81 characters", lambda: mgr.add("A" * 81, "Other", "2026-12-20"))
attempt("estimated minutes = 1 (minimum)", lambda: f"#{mgr.add('Tiny task', 'Other', '2026-12-20', estimated_minutes=1).id}")
attempt("estimated minutes = 1440 (maximum)", lambda: f"#{mgr.add('Day-long task', 'Other', '2026-12-20', estimated_minutes=1440).id}")
attempt("estimated minutes = 0", lambda: mgr.add("Zero", "Other", "2026-12-20", estimated_minutes=0))
attempt("estimated minutes = 1441", lambda: mgr.add("Too long", "Other", "2026-12-20", estimated_minutes=1441))
attempt("due date = today (allowed)", lambda: f"#{mgr.add('Due today', 'Work', '2026-12-06').id}")

step("5. UPDATE / COMPLETE / DELETE")
attempt("update #71: priority -> High", lambda: mgr.update(71, priority="High").priority)
attempt("update #71: bad status 'Done'", lambda: mgr.update(71, status="Done"))
attempt("complete #71", lambda: f"completed_at={mgr.complete(71).completed_at}")
attempt("delete #72", lambda: f"deleted '{mgr.delete(72).title}'")
attempt("delete #9999 (does not exist)", lambda: mgr.delete(9999))
attempt("complete task id 'abc'", lambda: mgr.complete("abc"))

step("6. SEARCH")
say("search keyword 'report':")
say(format_table(mgr.list_tasks(tasks=mgr.search("report"))[:6], TODAY))
say("\nsearch --category Finance --status Pending:")
say(format_table(mgr.list_tasks(tasks=mgr.search(category="Finance", status="Pending")), TODAY))
say("\nsearch --overdue:")
say(format_table(mgr.list_tasks(tasks=mgr.search(overdue_only=True)), TODAY))

step("7. STORAGE FAILURES: handled, never a crash")
bad = Path(tempfile.mkdtemp()) / "broken.json"
bad.write_text('[{"id": 1, "title": "oops"')
attempt("load a corrupt JSON file", lambda: TaskManager(JsonStorage(bad)))
say(f"           (backup saved: {bad.with_suffix('.corrupt.json').name})")
bad2 = bad.parent / "bad2.json"
bad2.write_text('[{"id": 1, "title": "x", "category": "Zzz", "due_date": "2026-12-01"}]')
attempt("load JSON containing an invalid record", lambda: TaskManager(JsonStorage(bad2)))

step("8. PRODUCTIVITY REPORT (Pandas)")
say(analytics.text_report(mgr.tasks, TODAY))

step("9. CHARTS + CSV EXPORT")
for p in charts.generate_all(mgr.tasks, TODAY, OUT / "charts"):
    say(f"saved {p.relative_to(ROOT)}")
say(f"exported {export_csv([t.to_dict() for t in mgr.tasks], OUT / 'tasks_export.csv').relative_to(ROOT)}")

(OUT / "output_trace.txt").write_text("\n".join(lines) + "\n", encoding="utf-8")
