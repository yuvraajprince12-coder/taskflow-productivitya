"""Reproducible sample records so the project runs and demos out of the box."""
from __future__ import annotations

import random
from datetime import date, timedelta

from .models import Task

TITLES = {
    "Work": ["Prepare weekly status report", "Review pull request", "Update project plan", "Client call follow-up",
             "Fix reported bug", "Write meeting notes", "Plan sprint backlog", "Send invoice to client"],
    "Study": ["Revise Python functions", "Complete Pandas exercises", "Read statistics chapter", "Practice SQL queries",
              "Prepare lab report", "Watch ML lecture", "Solve mock test", "Summarise class notes"],
    "Personal": ["Buy groceries", "Call family", "Clean the room", "Plan weekend trip", "Renew subscription", "Book appointment"],
    "Health": ["Morning run", "Gym workout", "Meal prep", "Yoga session", "Sleep schedule check", "Doctor check-up"],
    "Finance": ["Pay electricity bill", "Track monthly expenses", "Review budget", "File reimbursement", "Update savings sheet"],
    "Other": ["Organise files", "Backup laptop", "Reply to emails", "Declutter inbox"],
}
CAT_WEIGHTS = {"Work": 4, "Study": 5, "Personal": 2, "Health": 3, "Finance": 1.5, "Other": 1}


def generate(n: int = 70, seed: int = 32, today: date = date(2026, 12, 6)) -> list[Task]:
    rng = random.Random(seed)
    cats = list(CAT_WEIGHTS)
    tasks = []
    for i in range(1, n + 1):
        cat = rng.choices(cats, weights=[CAT_WEIGHTS[c] for c in cats])[0]
        created = today - timedelta(days=rng.randint(1, 75))
        due = created + timedelta(days=rng.randint(1, 14))
        window = (due - created).days
        priority = "High" if window <= 3 else "Medium" if window <= 8 else "Low"
        if rng.random() < .25:
            priority = rng.choice(["Low", "Medium", "High"])
        completed_at, status = None, "Pending"
        p_done = {"Health": .78, "Study": .70, "Work": .66, "Finance": .6, "Personal": .55, "Other": .45}[cat]
        if rng.random() < p_done:
            for _ in range(10):                                  # bias finishing days towards Tue-Thu
                c = created + timedelta(days=rng.randint(0, (due - created).days + 3))
                if c.weekday() in (1, 2, 3) or rng.random() < .35:
                    break
            if c <= today:
                completed_at, status = c.isoformat(), "Completed"
        if status != "Completed" and due < today and rng.random() < .55:      # most old tasks eventually get done (late)
            completed_at, status = min(today, due + timedelta(days=rng.randint(1, 6))).isoformat(), "Completed"
        if status != "Completed" and rng.random() < .25:
            status = "In Progress"
        tasks.append(Task(id=i, title=rng.choice(TITLES[cat]), category=cat, due_date=due.isoformat(), priority=priority,
                          status=status, estimated_minutes=rng.choice([15, 20, 30, 45, 60, 90, 120]),
                          description="", created_at=created.isoformat(), completed_at=completed_at))
    return sorted(tasks, key=lambda t: t.created_at)
