"""Productivity analysis with Pandas (Phase 3)."""
from __future__ import annotations

from datetime import date

import pandas as pd

from .models import CATEGORIES, PRIORITIES, STATUSES, Task

WEEKDAYS = ["Mon", "Tue", "Wed", "Thu", "Fri", "Sat", "Sun"]


def to_dataframe(tasks: list[Task]) -> pd.DataFrame:
    df = pd.DataFrame([t.to_dict() for t in tasks])
    for col in ("due_date", "created_at", "completed_at"):
        df[col] = pd.to_datetime(df[col], format="%Y-%m-%d", errors="coerce")
    return df


def summary(df: pd.DataFrame, today: date) -> dict:
    """Headline productivity metrics."""
    today_ts = pd.Timestamp(today)
    done = df[df["status"] == "Completed"]
    open_ = df[df["status"] != "Completed"]
    overdue = open_[open_["due_date"] < today_ts]
    on_time = done[done["completed_at"] <= done["due_date"]]
    days_to_finish = (done["completed_at"] - done["created_at"]).dt.days
    last7 = done[done["completed_at"] > today_ts - pd.Timedelta(days=7)]
    best_day = done["completed_at"].dt.dayofweek.value_counts()
    return {
        "total_tasks": int(len(df)),
        "completed": int(len(done)),
        "open": int(len(open_)),
        "completion_rate_pct": round(100 * len(done) / len(df), 1) if len(df) else 0.0,
        "overdue": int(len(overdue)),
        "on_time_rate_pct": round(100 * len(on_time) / len(done), 1) if len(done) else 0.0,
        "avg_days_to_complete": round(float(days_to_finish.mean()), 1) if len(done) else 0.0,
        "completed_last_7_days": int(len(last7)),
        "minutes_completed": int(done["estimated_minutes"].sum()),
        "most_productive_weekday": WEEKDAYS[int(best_day.idxmax())] if len(done) else "n/a",
        "busiest_category": df["category"].value_counts().idxmax() if len(df) else "n/a",
    }


def by_category(df: pd.DataFrame) -> pd.DataFrame:
    t = pd.crosstab(df["category"], df["status"]).reindex(index=CATEGORIES, columns=STATUSES, fill_value=0)
    t["total"] = t.sum(axis=1)
    t["completion_pct"] = (100 * t["Completed"] / t["total"].where(t["total"] > 0)).round(1)   # NaN for empty categories
    return t


def by_priority(df: pd.DataFrame) -> pd.DataFrame:
    return pd.crosstab(df["priority"], df["status"]).reindex(index=PRIORITIES, columns=STATUSES, fill_value=0)


def weekly_completions(df: pd.DataFrame) -> pd.Series:
    """Tasks completed per ISO week (Monday start), zero-filled so gaps are visible."""
    done = df.dropna(subset=["completed_at"])
    if done.empty:
        return pd.Series(dtype=int)
    weekly = done.set_index("completed_at").resample("W-SUN", label="left", closed="left")["id"].count()
    weekly.index = weekly.index + pd.Timedelta(days=1)          # label by Monday
    return weekly.astype(int)


def weekday_completions(df: pd.DataFrame) -> pd.Series:
    done = df.dropna(subset=["completed_at"])
    return done["completed_at"].dt.dayofweek.value_counts().reindex(range(7), fill_value=0).rename(dict(enumerate(WEEKDAYS)))


def insights(df: pd.DataFrame, today: date) -> list[str]:
    s, out = summary(df, today), []
    out.append(f"You have completed {s['completed']} of {s['total_tasks']} tasks ({s['completion_rate_pct']}%).")
    out.append(f"{s['on_time_rate_pct']}% of completed tasks were finished on or before the due date.")
    if s["overdue"]:
        out.append(f"Attention: {s['overdue']} open task(s) are overdue.")
    cat = by_category(df)["completion_pct"].dropna()
    if len(cat) > 1:
        out.append(f"Strongest category: {cat.idxmax()} ({cat.max()}% done); weakest: {cat.idxmin()} ({cat.min()}%).")
    out.append(f"Most productive weekday is {s['most_productive_weekday']}; tasks take {s['avg_days_to_complete']} days on average.")
    wk = weekly_completions(df)
    if len(wk) >= 4:
        recent, prev = wk.tail(2).mean(), wk.iloc[-4:-2].mean()
        trend = "up" if recent > prev else "down" if recent < prev else "flat"
        out.append(f"Weekly completions are trending {trend} ({prev:.1f} -> {recent:.1f} per week over the last 4 weeks).")
    return out


def text_report(tasks: list[Task], today: date) -> str:
    if not tasks:
        return "No tasks yet - add some first."
    df = to_dataframe(tasks)
    s = summary(df, today)
    lines = ["=" * 60, f" PRODUCTIVITY REPORT  ({today})", "=" * 60]
    lines += [f" {k.replace('_', ' ').capitalize():<28}{v}" for k, v in s.items()]
    lines += ["", " Tasks by category", by_category(df).to_string(), "", " Priority vs status", by_priority(df).to_string(), "", " Insights"]
    lines += [f"  - {i}" for i in insights(df, today)]
    return "\n".join(lines)
