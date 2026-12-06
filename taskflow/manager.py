"""Task management logic (Phase 2): add, update, delete, search, display, complete and save."""
from __future__ import annotations

from datetime import date
from typing import Callable

from .exceptions import TaskNotFoundError, ValidationError
from .models import PRIORITIES, Task, parse_date, suggest_priority
from .storage import JsonStorage

_PRIORITY_RANK = {p: i for i, p in enumerate(reversed(PRIORITIES))}   # High=0 ... Low=2


class TaskManager:
    def __init__(self, storage: JsonStorage, today: Callable[[], date] = date.today):
        self.storage, self._today = storage, today
        self.tasks: list[Task] = [Task(**r) for r in storage.load()]

    # ---- helpers -------------------------------------------------------
    @property
    def today(self) -> date:
        return self._today()

    def save(self) -> None:
        self.storage.save([t.to_dict() for t in self.tasks])

    def get(self, task_id) -> Task:
        try:
            tid = int(task_id)
        except (TypeError, ValueError):
            raise ValidationError(f"task id must be a whole number, got {task_id!r}") from None
        for t in self.tasks:
            if t.id == tid:
                return t
        raise TaskNotFoundError(f"No task with id {tid}")

    # ---- create / update / delete ----------------------------------------
    def add(self, title, category, due_date, priority=None, estimated_minutes=30, description="") -> Task:
        due = parse_date(due_date, "due_date")
        if due < self.today:
            raise ValidationError(f"due_date {due} is in the past")
        task = Task(id=max((t.id for t in self.tasks), default=0) + 1, title=title, category=category,
                    due_date=due.isoformat(), priority=priority or suggest_priority(due, self.today),
                    estimated_minutes=estimated_minutes, description=description,
                    created_at=self.today.isoformat())
        self.tasks.append(task)
        self.save()
        return task

    def update(self, task_id, **changes) -> Task:
        old = self.get(task_id)
        allowed = {"title", "description", "category", "priority", "status", "due_date", "estimated_minutes"}
        bad = set(changes) - allowed
        if bad:
            raise ValidationError(f"cannot update field(s): {sorted(bad)}")
        data = old.to_dict() | {k: v for k, v in changes.items() if v is not None}
        if data["status"] == "Completed" and old.status != "Completed":
            data["completed_at"] = self.today.isoformat()
        elif data["status"] != "Completed":
            data["completed_at"] = None
        new = Task(**data)                                  # validates everything before we touch the list
        self.tasks[self.tasks.index(old)] = new
        self.save()
        return new

    def complete(self, task_id) -> Task:
        return self.update(task_id, status="Completed")

    def delete(self, task_id) -> Task:
        task = self.get(task_id)
        self.tasks.remove(task)
        self.save()
        return task

    # ---- read ---------------------------------------------------------------
    def search(self, keyword=None, category=None, status=None, priority=None, overdue_only=False) -> list[Task]:
        out = self.tasks
        if keyword:
            k = keyword.strip().lower()
            out = [t for t in out if k in t.title.lower() or k in t.description.lower()]
        for attr, val in (("category", category), ("status", status), ("priority", priority)):
            if val:
                out = [t for t in out if getattr(t, attr).lower() == str(val).strip().lower()]
        if overdue_only:
            out = [t for t in out if t.is_overdue(self.today)]
        return list(out)

    def list_tasks(self, sort_by="due_date", tasks=None) -> list[Task]:
        tasks = self.tasks if tasks is None else tasks
        keys = {"id": lambda t: t.id, "due_date": lambda t: (t.due_date, _PRIORITY_RANK[t.priority]),
                "priority": lambda t: (_PRIORITY_RANK[t.priority], t.due_date), "title": lambda t: t.title.lower()}
        if sort_by not in keys:
            raise ValidationError(f"sort_by must be one of {sorted(keys)}")
        return sorted(tasks, key=keys[sort_by])

    def replace_all(self, records: list[dict]) -> int:
        self.tasks = [Task(**r) for r in records]           # all-or-nothing validation
        self.save()
        return len(self.tasks)
