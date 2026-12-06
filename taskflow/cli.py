"""Command-line interface: an interactive menu (default) plus one-shot sub-commands."""
from __future__ import annotations

import argparse
from pathlib import Path

from . import analytics, charts
from .exceptions import TaskFlowError
from .manager import TaskManager
from .models import CATEGORIES, PRIORITIES, STATUSES, Task
from .storage import JsonStorage, export_csv, import_csv

ROOT = Path(__file__).resolve().parents[1]
DATA_FILE = ROOT / "data" / "tasks.json"
OUT_DIR = ROOT / "outputs"


def format_table(tasks: list[Task], today) -> str:
    if not tasks:
        return "  (no tasks found)"
    head = f"{'ID':>3}  {'Title':<32} {'Category':<9} {'Priority':<8} {'Status':<11} {'Due':<10}"
    rows = [head, "-" * len(head)]
    for t in tasks:
        title = t.title if len(t.title) <= 31 else t.title[:30] + "…"
        flag = " !" if t.is_overdue(today) else ""
        rows.append(f"{t.id:>3}  {title:<32} {t.category:<9} {t.priority:<8} {t.status:<11} {t.due_date}{flag}")
    rows.append(f"\n{len(tasks)} task(s).  '!' = overdue")
    return "\n".join(rows)


def _ask(prompt, default=None, required=True):
    while True:
        raw = input(f"{prompt}{f' [{default}]' if default else ''}: ").strip()
        if raw:
            return raw
        if default is not None:
            return default
        if not required:
            return None
        print("  ! This field is required.")


def _ask_valid(prompt, checker, default=None, required=True):
    """Keep asking until `checker(value)` stops raising a TaskFlowError."""
    while True:
        val = _ask(prompt, default, required)
        if val is None:
            return None
        try:
            checker(val)
            return val
        except TaskFlowError as exc:
            print(f"  ! {exc}")


def interactive_add(mgr: TaskManager):
    title = _ask_valid("Title", lambda v: Task(1, v, "Work", "2999-01-01"))
    cat = _ask_valid(f"Category {CATEGORIES}", lambda v: Task(1, "x", v, "2999-01-01"))
    due = _ask_valid("Due date (YYYY-MM-DD)", lambda v: Task(1, "x", "Work", v))
    pri = _ask_valid(f"Priority {PRIORITIES} (Enter = auto)", lambda v: Task(1, "x", "Work", "2999-01-01", priority=v), required=False)
    mins = _ask_valid("Estimated minutes (1-1440)", lambda v: Task(1, "x", "Work", "2999-01-01", estimated_minutes=v), default="30")
    return mgr.add(title, cat, due, pri, mins)


def run_menu(mgr: TaskManager):
    menu = """
================ TaskFlow ================
 1  Add task            6  Mark complete
 2  View all tasks      7  Productivity report
 3  Update task         8  Generate charts
 4  Delete task         9  Export to CSV
 5  Search tasks        0  Exit
==========================================="""
    while True:
        print(menu)
        choice = input("Choose an option: ").strip()
        try:
            if choice == "1":
                t = interactive_add(mgr)
                print(f"  ✓ Added task #{t.id} ({t.priority} priority).")
            elif choice == "2":
                print(format_table(mgr.list_tasks(_ask("Sort by (due_date/priority/id/title)", "due_date")), mgr.today))
            elif choice == "3":
                tid = _ask("Task id")
                print("  Press Enter to keep the current value.")
                ch = {"title": _ask("New title", required=False), "category": _ask("New category", required=False),
                      "priority": _ask("New priority", required=False), "status": _ask(f"New status {STATUSES}", required=False),
                      "due_date": _ask("New due date", required=False), "estimated_minutes": _ask("New minutes", required=False)}
                mgr.update(tid, **ch)
                print("  ✓ Task updated.")
            elif choice == "4":
                tid = _ask("Task id to delete")
                if _ask(f"Delete '{mgr.get(tid).title}'? (y/n)", "n").lower() == "y":
                    mgr.delete(tid)
                    print("  ✓ Deleted.")
            elif choice == "5":
                res = mgr.search(_ask("Keyword", required=False), _ask("Category", required=False),
                                 _ask("Status", required=False), _ask("Priority", required=False))
                print(format_table(mgr.list_tasks(tasks=res), mgr.today))
            elif choice == "6":
                t = mgr.complete(_ask("Task id"))
                print(f"  ✓ '{t.title}' completed on {t.completed_at}.")
            elif choice == "7":
                print(analytics.text_report(mgr.tasks, mgr.today))
            elif choice == "8":
                print("  Saved:", *[p.name for p in charts.generate_all(mgr.tasks, mgr.today, OUT_DIR / "charts")], sep="\n   ")
            elif choice == "9":
                print("  ✓ Exported to", export_csv([t.to_dict() for t in mgr.tasks], OUT_DIR / "tasks_export.csv"))
            elif choice == "0":
                print("Goodbye!")
                return
            else:
                print("  ! Invalid option - enter a number from 0 to 9.")
        except TaskFlowError as exc:                         # every expected error is reported, never a traceback
            print(f"  ! {exc}")
        except (KeyboardInterrupt, EOFError):
            print("\nGoodbye!")
            return


def build_parser() -> argparse.ArgumentParser:
    p = argparse.ArgumentParser(prog="taskflow", description="Task & productivity tracker")
    p.add_argument("--data", default=str(DATA_FILE), help="path to the JSON data file")
    sub = p.add_subparsers(dest="cmd")
    a = sub.add_parser("add", help="add a task")
    a.add_argument("title"); a.add_argument("--category", required=True); a.add_argument("--due", required=True)
    a.add_argument("--priority"); a.add_argument("--minutes", default=30); a.add_argument("--description", default="")
    l = sub.add_parser("list", help="show tasks"); l.add_argument("--sort", default="due_date")
    u = sub.add_parser("update", help="update a task"); u.add_argument("id")
    for f in ("title", "category", "priority", "status", "due_date"):
        u.add_argument(f"--{f.replace('_', '-')}", dest=f)
    u.add_argument("--minutes", dest="estimated_minutes")
    sub.add_parser("done", help="mark complete").add_argument("id")
    sub.add_parser("delete", help="delete a task").add_argument("id")
    s = sub.add_parser("search", help="search tasks"); s.add_argument("keyword", nargs="?")
    s.add_argument("--category"); s.add_argument("--status"); s.add_argument("--priority"); s.add_argument("--overdue", action="store_true")
    sub.add_parser("report", help="productivity report"); sub.add_parser("charts", help="generate charts")
    sub.add_parser("export", help="export CSV").add_argument("--out", default=str(OUT_DIR / "tasks_export.csv"))
    sub.add_parser("import", help="replace tasks from CSV").add_argument("csv")
    sub.add_parser("menu", help="interactive menu (default)")
    return p


def main(argv=None) -> int:
    args = build_parser().parse_args(argv)
    try:
        mgr = TaskManager(JsonStorage(args.data))
        cmd = args.cmd or "menu"
        if cmd == "menu":
            run_menu(mgr)
        elif cmd == "add":
            t = mgr.add(args.title, args.category, args.due, args.priority, args.minutes, args.description)
            print(f"Added task #{t.id}: {t.title} [{t.priority}] due {t.due_date}")
        elif cmd == "list":
            print(format_table(mgr.list_tasks(args.sort), mgr.today))
        elif cmd == "update":
            t = mgr.update(args.id, **{k: getattr(args, k) for k in ("title", "category", "priority", "status", "due_date", "estimated_minutes")})
            print(f"Updated task #{t.id}: {t.title} [{t.status}]")
        elif cmd == "done":
            t = mgr.complete(args.id); print(f"Completed #{t.id}: {t.title}")
        elif cmd == "delete":
            t = mgr.delete(args.id); print(f"Deleted #{t.id}: {t.title}")
        elif cmd == "search":
            print(format_table(mgr.list_tasks(tasks=mgr.search(args.keyword, args.category, args.status, args.priority, args.overdue)), mgr.today))
        elif cmd == "report":
            print(analytics.text_report(mgr.tasks, mgr.today))
        elif cmd == "charts":
            print(*charts.generate_all(mgr.tasks, mgr.today, OUT_DIR / "charts"), sep="\n")
        elif cmd == "export":
            print("Exported to", export_csv([t.to_dict() for t in mgr.tasks], args.out))
        elif cmd == "import":
            print(f"Imported {mgr.replace_all(import_csv(args.csv))} tasks")
        return 0
    except TaskFlowError as exc:
        print(f"Error: {exc}")
        return 1
