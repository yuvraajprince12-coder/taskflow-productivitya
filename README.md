# TaskFlow - Task Management & Productivity Analytics

**Lab project** - Yuvraj (Roll no. 2601060092)

A single Python application that lets you **add, update, delete, search, display and save tasks** (JSON / CSV storage),
then **analyses productivity with Pandas** and draws **labelled charts** of completion trends.
Everything runs from one entry point, `main.py`, as either an interactive menu or one-line commands.

## Quick start
```bash
pip install -r requirements.txt

python main.py                  # interactive menu (sample data is included)
python main.py list             # show all tasks
python main.py report           # productivity report
python main.py charts           # regenerate charts in outputs/charts/
python main.py --help           # every command
```
Reproduce the evidence in `outputs/`: `python scripts/demo.py` (output trace, charts, CSV) and
`python -m unittest discover -s tests -t . -v` (30 tests).

## Commands
| Command | Example |
|---|---|
| add | `python main.py add "Submit report" --category Study --due 2026-12-20 --minutes 60` |
| list | `python main.py list --sort priority` |
| update | `python main.py update 5 --status "In Progress" --priority High` |
| done | `python main.py done 5` |
| delete | `python main.py delete 5` |
| search | `python main.py search report --category Work --status Pending` / `search --overdue` |
| report / charts | `python main.py report` / `python main.py charts` |
| export / import | `python main.py export --out tasks.csv` / `python main.py import tasks.csv` |

## Design (Phase 1)
**Task fields:** `id, title (1-80 chars), description, category, priority, status, due_date, estimated_minutes (1-1440), created_at, completed_at`

* **Categories:** Work, Study, Personal, Health, Finance, Other
* **Status:** Pending -> In Progress -> Completed (completing sets `completed_at`; reopening clears it)
* **Priority rule:** if you do not choose one it is suggested from the due date - within 2 days **High**, within 7 days **Medium**, otherwise **Low**
* **Storage:** `data/tasks.json` (atomic writes); CSV import/export for spreadsheets

```
 main.py -> taskflow/cli.py (menu + commands)
                |
         taskflow/manager.py  (add/update/delete/search/complete)  -> taskflow/models.py (Task + validation)
                |                                                   -> taskflow/storage.py (JSON, CSV)
         taskflow/analytics.py (Pandas)  ->  taskflow/charts.py (matplotlib)
```

## Project layout
```
main.py                 entry point
taskflow/               application package (models, storage, manager, analytics, charts, cli, exceptions, sample_data)
tests/test_taskflow.py  30 valid / invalid / boundary tests
data/tasks.json         70 sample records (reproducible: scripts/make_sample_data.py)
outputs/                charts/, output_trace.txt, menu_session.txt, test_results.txt, tasks_export.csv
docs/                   Project_Report.pdf + generator
scripts/                demo.py, record_menu_session.py, make_sample_data.py
```

## Analytics (Phase 3)
Completion rate, on-time rate, overdue count, average days to complete, completions per week, per category, per priority and per weekday,
plus plain-English insights. Charts: completion trend, category x status, priority mix, weekday productivity and a combined dashboard.

## Error handling (Phase 4)
Every expected failure raises a specific exception (`ValidationError`, `TaskNotFoundError`, `StorageError`) which the CLI prints as a
clear message - the program never shows a traceback for bad input. Handled cases include empty / over-long titles, unknown categories,
bad or impossible dates, dates in the past, out-of-range minutes, unknown task ids, a corrupt or malformed data file (a backup copy is made),
unwritable paths and malformed CSV files. See `outputs/output_trace.txt` and `outputs/test_results.txt`.
