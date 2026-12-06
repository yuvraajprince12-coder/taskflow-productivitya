"""Labelled charts for task completion trends (Phase 3)."""
from __future__ import annotations

from datetime import date
from pathlib import Path

import matplotlib
matplotlib.use("Agg")
import matplotlib.dates as mdates
import matplotlib.pyplot as plt

from . import analytics as A
from .models import CATEGORIES, STATUSES

COLORS = {"Completed": "#0f766e", "In Progress": "#f59e0b", "Pending": "#cbd5e1"}
PRI = {"High": "#dc2626", "Medium": "#f59e0b", "Low": "#0f766e"}
plt.rcParams.update({"axes.spines.top": False, "axes.spines.right": False, "axes.titleweight": "bold",
                     "axes.grid": True, "grid.alpha": .25, "figure.dpi": 110})


def _save(fig, path: Path) -> Path:
    path.parent.mkdir(parents=True, exist_ok=True)
    fig.savefig(path, dpi=150, bbox_inches="tight", facecolor="white")
    plt.close(fig)
    return path


def p_trend(ax, df):
    w = A.weekly_completions(df)
    ax.bar(w.index, w.values, width=5, color="#99f6e4", label="Completed per week")
    ax.plot(w.index, w.rolling(3, min_periods=1).mean(), color="#0f766e", lw=2.4, marker="o", label="3-week average")
    ax.set(title="Task completion trend", xlabel="Week starting", ylabel="Tasks completed")
    ax.set_ylim(0, max(w.max(), 1) * 1.3)
    ax.xaxis.set_major_formatter(mdates.DateFormatter("%d %b"))
    ax.legend(frameon=False, loc="upper left", ncol=2, fontsize=8)


def p_category(ax, df):
    t = A.by_category(df)[STATUSES]
    bottom = None
    for s in STATUSES:
        ax.bar(t.index, t[s], bottom=bottom, color=COLORS[s], label=s)
        bottom = t[s] if bottom is None else bottom + t[s]
    ax.set(title="Tasks by category and status", xlabel="Category", ylabel="Number of tasks")
    ax.legend(frameon=False)


def p_priority(ax, df):
    t = A.by_priority(df)
    ax.barh(t.index, t["Completed"], color=COLORS["Completed"], label="Completed")
    ax.barh(t.index, t["In Progress"] + t["Pending"], left=t["Completed"], color="#e2e8f0", label="Open")
    for i, p in enumerate(t.index):
        tot = t.loc[p].sum()
        ax.text(tot + .3, i, f"{100*t.loc[p,'Completed']/tot:.0f}% done", va="center", fontsize=9)
    ax.set(title="Priority mix (green = completed, grey = open)", xlabel="Number of tasks", ylabel="Priority")
    ax.set_xlim(0, t.sum(axis=1).max() * 1.25)


def p_weekday(ax, df):
    d = A.weekday_completions(df)
    ax.bar(d.index, d.values, color=["#0f766e" if v == d.max() else "#94a3b8" for v in d.values])
    ax.set(title="Productivity by weekday", xlabel="Weekday completed", ylabel="Tasks completed")


def generate_all(tasks, today: date, out_dir: Path) -> list[Path]:
    df = A.to_dataframe(tasks)
    out_dir, paths = Path(out_dir), []
    for name, fn, size in (("1_completion_trend", p_trend, (8, 3.8)), ("2_category_status", p_category, (7, 4)),
                           ("3_priority_mix", p_priority, (7, 3.4)), ("4_weekday_productivity", p_weekday, (7, 3.8))):
        fig, ax = plt.subplots(figsize=size)
        fn(ax, df)
        paths.append(_save(fig, out_dir / f"{name}.png"))
    s = A.summary(df, today)
    fig = plt.figure(figsize=(13, 8.2), facecolor="#f8fafc")
    gs = fig.add_gridspec(3, 2, height_ratios=[.28, 1.5, 1.5], hspace=.55, wspace=.25)
    ax = fig.add_subplot(gs[0, :]); ax.axis("off"); ax.set_xlim(0, 5); ax.set_ylim(0, 1)
    for i, (k, v) in enumerate([("Total tasks", s["total_tasks"]), ("Completed", f"{s['completion_rate_pct']}%"),
                                ("On-time rate", f"{s['on_time_rate_pct']}%"), ("Overdue", s["overdue"]),
                                ("Avg days to finish", s["avg_days_to_complete"])]):
        ax.text(i + .5, .62, str(v), ha="center", fontsize=20, fontweight="bold", color="#0f766e")
        ax.text(i + .5, .15, k, ha="center", fontsize=10, color="#64748b")
    for pos, fn in ((gs[1, 0], p_trend), (gs[1, 1], p_category), (gs[2, 0], p_priority), (gs[2, 1], p_weekday)):
        fn(fig.add_subplot(pos), df)
    fig.suptitle("TaskFlow - Productivity Dashboard", fontsize=16, fontweight="bold", x=.07, ha="left", y=.98)
    paths.append(_save(fig, out_dir / "0_dashboard.png"))
    return paths
