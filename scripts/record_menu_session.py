"""Records a scripted run of the interactive menu (typed answers are echoed) -> outputs/menu_session.txt"""
import builtins
import io
import shutil
import sys
import tempfile
from contextlib import redirect_stdout
from datetime import date
from pathlib import Path

ROOT = Path(__file__).resolve().parents[1]
sys.path.insert(0, str(ROOT))
from taskflow import cli
from taskflow.manager import TaskManager
from taskflow.storage import JsonStorage

answers = iter([
    "1", "Prepare viva presentation", "Study", "12/12/2026", "2026-12-12", "", "90",   # add: bad date, then fixed
    "1", "", "Buy gift", "Personal", "2026-12-20", "Urgent", "Low", "",                # empty title, bad priority
    "5", "viva", "", "", "",                                                           # search
    "6", "71",                                                                          # complete
    "6", "500",                                                                         # unknown id
    "abc",                                                                              # invalid menu option
    "4", "72", "n",                                                                     # delete (cancelled)
    "0"])
buf = io.StringIO()


def fake_input(prompt=""):
    a = next(answers)
    buf.write(f"{prompt}{a}\n")
    return a


work = Path(tempfile.mkdtemp()) / "tasks.json"
shutil.copy(ROOT / "data" / "tasks.json", work)
mgr = TaskManager(JsonStorage(work), today=lambda: date(2026, 12, 6))
old = builtins.input
builtins.input = fake_input
try:
    with redirect_stdout(buf):
        cli.run_menu(mgr)
finally:
    builtins.input = old
(ROOT / "outputs" / "menu_session.txt").write_text(buf.getvalue(), encoding="utf-8")
print(buf.getvalue())
