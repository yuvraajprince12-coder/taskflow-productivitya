#!/usr/bin/env python3
"""Builds docs/Project_Report.pdf from the real outputs (trace, tests, charts, data)."""
import json
import re
import sys
from collections import Counter
from datetime import date
from pathlib import Path

ROOT = Path(__file__).resolve().parents[1]
sys.path.insert(0, str(ROOT))
import matplotlib
matplotlib.use("Agg")
import matplotlib.pyplot as plt
from matplotlib.patches import FancyArrowPatch, FancyBboxPatch
from PIL import Image as PI
from reportlab.lib import colors
from reportlab.lib.enums import TA_CENTER
from reportlab.lib.pagesizes import A4
from reportlab.lib.styles import ParagraphStyle, getSampleStyleSheet
from reportlab.lib.units import cm
from reportlab.platypus import Image, KeepTogether, PageBreak, Paragraph, SimpleDocTemplate, Spacer, Table, TableStyle

from taskflow import analytics as A
from taskflow.manager import TaskManager
from taskflow.models import CATEGORIES, FIELDS, PRIORITIES, STATUSES
from taskflow.storage import JsonStorage

TODAY = date(2026, 12, 6)
OUT, SHOTS, CH = ROOT / "outputs", ROOT / "outputs" / "screenshots", ROOT / "outputs" / "charts"
PDF = ROOT / "docs" / "Project_Report.pdf"
TEAL, DARK, LIGHT = colors.HexColor("#0f766e"), colors.HexColor("#0f172a"), colors.HexColor("#f1f5f9")
W = A4[0] - 4 * cm

mgr = TaskManager(JsonStorage(ROOT / "data" / "tasks.json"), today=lambda: TODAY)
df = A.to_dataframe(mgr.tasks)
S = A.summary(df, TODAY)
tests_txt = (OUT / "test_results.txt").read_text()
by_class = Counter(re.findall(r"\(tests\.test_taskflow\.(\w+)\.", tests_txt))
n_tests = sum(by_class.values())
trace = (OUT / "output_trace.txt").read_text(encoding="utf-8")
n_rej, n_ok = trace.count("[REJECTED]"), trace.count("[OK]")

ss = getSampleStyleSheet()
BODY = ParagraphStyle("b", parent=ss["BodyText"], fontName="Helvetica", fontSize=10, leading=14.5, spaceAfter=6)
H1 = ParagraphStyle("h1", parent=ss["Heading1"], fontName="Helvetica-Bold", fontSize=16, textColor=TEAL, spaceBefore=4, spaceAfter=8)
H2 = ParagraphStyle("h2", parent=ss["Heading2"], fontName="Helvetica-Bold", fontSize=11.5, textColor=DARK, spaceBefore=8, spaceAfter=4)
CAP = ParagraphStyle("c", parent=BODY, fontSize=8.5, textColor=colors.HexColor("#475569"), alignment=TA_CENTER, spaceAfter=8)
CELL = ParagraphStyle("cell", parent=BODY, fontSize=8.5, leading=11, spaceAfter=0)
BUL = ParagraphStyle("u", parent=BODY, leftIndent=14, bulletIndent=2, spaceAfter=3)


def P(t, s=BODY): return Paragraph(t, s)
def bullets(items): return [Paragraph(i, BUL, bulletText="\u2022") for i in items]


def img(path, width=W, caption=None):
    w, h = PI.open(path).size
    height = width * h / w
    if height > 600:                                   # keep tall screenshots on one page
        width, height = width * 600 / height, 600
    parts = [Image(str(path), width=width, height=height)]
    if caption:
        parts.append(P(caption, CAP))
    return KeepTogether(parts)


def table(data, widths):
    rows = [[Paragraph(f"<font color='white'><b>{c}</b></font>" if i == 0 else str(c), CELL) for c in r] for i, r in enumerate(data)]
    t = Table(rows, colWidths=widths, repeatRows=1)
    t.setStyle(TableStyle([("BACKGROUND", (0, 0), (-1, 0), TEAL), ("GRID", (0, 0), (-1, -1), .4, colors.HexColor("#cbd5e1")),
                           ("ROWBACKGROUNDS", (0, 1), (-1, -1), [colors.white, LIGHT]), ("VALIGN", (0, 0), (-1, -1), "MIDDLE"),
                           ("TOPPADDING", (0, 0), (-1, -1), 4), ("BOTTOMPADDING", (0, 0), (-1, -1), 4)]))
    return [t, Spacer(1, 8)]


def flow_diagram(path):
    fig, ax = plt.subplots(figsize=(10.5, 3.3)); ax.axis("off"); ax.set_xlim(0, 10.5); ax.set_ylim(0, 3.3)
    boxes = [("main.py / CLI", "menu + commands"), ("TaskManager", "add update delete\nsearch complete"), ("Task model", "validation +\npriority rule"),
             ("JSON / CSV", "atomic save\nimport / export"), ("Pandas", "metrics +\ninsights"), ("Charts", "5 labelled\nPNG charts")]
    for i, (t, s) in enumerate(boxes):
        x = .15 + i * 1.7
        ax.add_patch(FancyBboxPatch((x, 1.3), 1.45, 1.2, boxstyle="round,pad=0.03,rounding_size=0.1", fc="#0f766e" if i % 2 == 0 else "#115e59", ec="none"))
        ax.text(x + .725, 2.1, t, ha="center", color="white", fontsize=9, fontweight="bold")
        ax.text(x + .725, 1.63, s, ha="center", va="center", color="#ccfbf1", fontsize=7.5)
        if i < len(boxes) - 1:
            ax.add_patch(FancyArrowPatch((x + 1.47, 1.9), (x + 1.68, 1.9), arrowstyle="-|>", mutation_scale=9, color="#ea580c"))
    ax.text(5.25, .75, "Task life-cycle:   Pending  ->  In Progress  ->  Completed   (completed_at is set / cleared automatically)", ha="center", fontsize=9)
    ax.text(5.25, .35, "All errors -> ValidationError / TaskNotFoundError / StorageError -> clear message, no crash", ha="center", fontsize=9, color="#475569")
    ax.text(5.25, 3.05, "System design", ha="center", fontsize=12, fontweight="bold")
    fig.savefig(path, dpi=150, bbox_inches="tight", facecolor="white"); plt.close(fig)


flow = ROOT / "docs" / "_flow.png"
flow_diagram(flow)


def footer(c, d):
    c.saveState(); c.setFont("Helvetica", 8); c.setFillColor(colors.HexColor("#64748b"))
    c.drawString(2 * cm, 1.2 * cm, "TaskFlow - Task Management & Productivity Analytics  |  Yuvraj (2601060092)")
    c.drawRightString(A4[0] - 2 * cm, 1.2 * cm, f"Page {d.page}")
    c.setStrokeColor(TEAL); c.setLineWidth(1.1); c.line(2 * cm, 1.6 * cm, A4[0] - 2 * cm, 1.6 * cm); c.restoreState()


def first(c, d):
    c.saveState(); c.setFillColor(DARK); c.rect(0, A4[1] - 5.2 * cm, A4[0], 5.2 * cm, fill=1, stroke=0)
    c.setFillColor(TEAL); c.rect(0, A4[1] - 5.2 * cm, A4[0], 4, fill=1, stroke=0)
    c.setFillColor(colors.white); c.setFont("Helvetica-Bold", 25); c.drawString(2 * cm, A4[1] - 2.4 * cm, "TaskFlow")
    c.setFont("Helvetica", 12.5); c.drawString(2 * cm, A4[1] - 3.2 * cm, "Task Management & Productivity Analytics System (Python)")
    c.setFillColor(colors.HexColor("#5eead4")); c.setFont("Helvetica", 9.5)
    c.drawString(2 * cm, A4[1] - 4.2 * cm, f"Yuvraj  |  Roll no. 2601060092  |  Lab project report  |  {date.today():%d %B %Y}")
    c.restoreState(); footer(c, d)


st = [Spacer(1, 4.3 * cm)]
# ---------------- Phase 1 ----------------
st += [P("1. Problem and planning (Phase 1)", H1),
       P("Students and professionals lose track of tasks and cannot see whether they are actually productive. <b>TaskFlow</b> is one Python application "
         "that records tasks, stores them in files, analyses completion behaviour with Pandas and presents the results as labelled charts. "
         "It runs as a single program (<font name='Courier'>python main.py</font>) with an interactive menu and one-line commands."),
       P("Task data fields", H2)]
st += table([["Field", "Rule"],
             ["id", "whole number >= 1, assigned automatically (max + 1)"],
             ["title", f"required, 1-80 characters, whitespace trimmed"],
             ["category", f"one of {', '.join(CATEGORIES)} (case-insensitive)"],
             ["priority", f"one of {', '.join(PRIORITIES)}; if omitted it is suggested from the due date"],
             ["status", f"{' -> '.join(STATUSES)}; Completed sets completed_at, reopening clears it"],
             ["due_date", "real calendar date, strict YYYY-MM-DD; new tasks cannot be due in the past"],
             ["estimated_minutes", "whole number from 1 to 1440"],
             ["description, created_at, completed_at", "optional text (max 500 chars) and system-set dates"]], [4.6 * cm, W - 4.6 * cm])
st += [P("<b>Priority rule:</b> due within 2 days = <b>High</b>, within 7 days = <b>Medium</b>, later = <b>Low</b>. "
         "<b>Category logic:</b> six fixed categories keep analysis comparable; the report shows completion rate per category."),
       img(flow, caption="Figure 1 - System design and task life-cycle"), PageBreak()]

# ---------------- Phase 2 ----------------
st += [P("2. Implementation and file storage (Phase 2)", H1),
       P("The code is modular: each file has one responsibility, and the CLI only talks to the manager."),
       ]
st += table([["Module", "Responsibility"],
             ["models.py", "Task dataclass, field normalisation and validation, priority rule"],
             ["manager.py", "add, update, delete, search, sort, complete, import; validates before it changes any data"],
             ["storage.py", "JSON store with atomic writes, corrupt-file backup, CSV export / import"],
             ["analytics.py", "Pandas metrics, grouped tables, weekly / weekday trends, text insights"],
             ["charts.py", "five labelled matplotlib charts, one combined dashboard"],
             ["cli.py / main.py", "interactive menu with re-prompting + sub-commands (add, list, update, done, delete, search, report, charts, export, import)"],
             ["exceptions.py", "ValidationError, TaskNotFoundError, StorageError"]], [3.4 * cm, W - 3.4 * cm])
st += [P("Records are saved to <font name='Courier'>data/tasks.json</font> after every change using a temporary file followed by an atomic replace, "
         "so a crash cannot leave a half-written file. The sample file holds "
         f"<b>{S['total_tasks']} reproducible records</b> covering all categories, priorities and statuses."),
       img(SHOTS / "1_display_and_add.png", caption="Figure 2 - Display (sorted by priority, '!' = overdue) and adding valid tasks"),
       img(SHOTS / "8a_menu_add.png", width=W * .95, caption="Figure 3 - Interactive menu: bad input is re-prompted, valid input is saved"),
       img(SHOTS / "8b_menu_other.png", width=W * .95, caption="Figure 3b - Interactive menu: search, complete, unknown id, invalid option, cancelled delete"),
       img(SHOTS / "4_update_complete_delete.png", width=W * .95, caption="Figure 4 - Update, complete and delete (including missing ids)"),
       img(SHOTS / "5_search.png", width=W * .95, caption="Figure 5 - Search by keyword, category / status and overdue filter"),
       PageBreak()]

# ---------------- Phase 3 ----------------
cat = A.by_category(df)["completion_pct"].dropna()
st += [P("3. Productivity analysis and visualization (Phase 3)", H1),
       P(f"Pandas turns the task list into metrics. On the {S['total_tasks']} sample tasks: <b>{S['completion_rate_pct']}%</b> are complete, "
         f"<b>{S['on_time_rate_pct']}%</b> of completed tasks were on time, <b>{S['overdue']}</b> open tasks are overdue, tasks take on average "
         f"<b>{S['avg_days_to_complete']} days</b> to finish and <b>{S['most_productive_weekday']}</b> is the most productive weekday. "
         f"{cat.idxmax()} has the highest completion rate ({cat.max()}%) and {cat.idxmin()} the lowest ({cat.min()}%).")]
st += table([["Metric", "Meaning", "Value"],
             ["Completion rate", "completed / total tasks", f"{S['completion_rate_pct']}%"],
             ["On-time rate", "completed on or before due date", f"{S['on_time_rate_pct']}%"],
             ["Overdue", "open tasks past their due date", S["overdue"]],
             ["Avg days to complete", "completed_at - created_at", S["avg_days_to_complete"]],
             ["Completed last 7 days", "recent momentum", S["completed_last_7_days"]],
             ["Most productive weekday", "weekday with most completions", S["most_productive_weekday"]]], [4.2 * cm, W - 7.2 * cm, 3 * cm])
st += [img(CH / "0_dashboard.png", caption="Figure 6 - Productivity dashboard (KPIs + four charts, all axes and legends labelled)"),
       img(CH / "1_completion_trend.png", width=W * .8, caption="Figure 7 - Weekly completion trend with 3-week average"),
       P("<b>Insights generated by the program</b> (from <font name='Courier'>python main.py report</font>):")]
st += bullets(A.insights(df, TODAY)) + [PageBreak()]

# ---------------- Phase 4 ----------------
st += [P("4. Testing and exception handling (Phase 4)", H1),
       P(f"<b>{n_tests} automated tests pass</b> (<font name='Courier'>python -m unittest discover -s tests -t .</font>) and the scripted demo "
         f"exercised <b>{n_ok} accepted</b> and <b>{n_rej} rejected</b> operations. Test cases are grouped as valid, invalid and boundary inputs:")]
st += table([["Test class", "Tests", "What it proves"],
             ["TestModelValidation", by_class["TestModelValidation"], "valid normalisation; title 1 / 80 / 81 chars; minutes 0 / 1 / 1440 / 1441; bad dates; bad choices; priority rule at 2 / 3 / 7 / 8 days"],
             ["TestManager", by_class["TestManager"], "add / update / delete / search / sort / complete; past due dates; failed operations never change data"],
             ["TestStorage", by_class["TestStorage"], "missing file, corrupt JSON (with backup), wrong structure, bad records, CSV round-trip and errors, unwritable path"],
             ["TestAnalytics", by_class["TestAnalytics"], "hand-computed metrics (50% completion, 3.5 days), empty categories, empty data"]], [3.8 * cm, 1.4 * cm, W - 5.2 * cm])
st += [P("<b>Exception handling:</b> the code raises specific exceptions and the interface converts every one into a one-line message. "
         "Nothing is written until validation succeeds, so a rejected command never corrupts the data file."),
       img(SHOTS / "2_invalid_inputs.png", width=W * .95, caption="Figure 8 - Invalid inputs rejected with clear reasons"),
       img(SHOTS / "3_boundary_values.png", width=W * .95, caption="Figure 9 - Boundary values (accepted at the limit, rejected just beyond it)"),
       img(SHOTS / "6_storage_errors.png", width=W * .95, caption="Figure 10 - Corrupt and malformed data files are reported, not crashed on"),
       img(SHOTS / "9_unit_tests.png", width=W * .9, caption=f"Figure 11 - Unit test run: {n_tests} tests, all OK"),
       PageBreak()]

# ---------------- Phase 5 ----------------
st += [P("5. Final demonstration and conclusion (Phase 5)", H1),
       P("<b>How to run the final system</b>"),
       P("<font name='Courier'>pip install -r requirements.txt</font><br/><font name='Courier'>python main.py</font>  (menu)  "
         "or  <font name='Courier'>python main.py report</font><br/><font name='Courier'>python scripts/demo.py</font>  (regenerates all evidence in outputs/)"),
       img(SHOTS / "7_productivity_report.png", width=W * .8, caption="Figure 12 - Full productivity report printed by the application"),
       P("<b>Results.</b> The system meets every requirement: it manages tasks with full CRUD, search and CSV / JSON storage, analyses completion "
         "patterns with Pandas, plots labelled trend charts, validates all input and survives corrupt files. Sample-data analysis shows that "
         f"{S['most_productive_weekday']} is the strongest day, finance and other low-volume categories lag, and about "
         f"{100 - S['on_time_rate_pct']:.0f}% of finished tasks were late - actionable insight for planning."),
       P("<b>Limitations and future work.</b> The sample data is generated; real use would add recurring tasks, reminders, a web or GUI front-end "
         "and a database back-end. The module split (manager / storage / analytics) allows these without rewriting the core."),
       P("<b>Originality.</b> Priority suggestion rules, atomic storage with corrupt-file backup, automatic completion dating and generated "
         "plain-English insights were designed for this project; all code is in the submitted repository.")]

doc = SimpleDocTemplate(str(PDF), pagesize=A4, leftMargin=2 * cm, rightMargin=2 * cm, topMargin=1.8 * cm, bottomMargin=2.2 * cm,
                        title="TaskFlow - Project Report", author="Yuvraj")
doc.build(st, onFirstPage=first, onLaterPages=footer)
flow.unlink()
print("wrote", PDF)
