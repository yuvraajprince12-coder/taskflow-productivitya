"""Regenerate data/tasks.json:  python scripts/make_sample_data.py"""
import sys
from pathlib import Path

sys.path.insert(0, str(Path(__file__).resolve().parents[1]))
from taskflow import sample_data
from taskflow.storage import JsonStorage

tasks = sample_data.generate()
for i, t in enumerate(tasks, 1):
    t.id = i
JsonStorage(Path(__file__).resolve().parents[1] / "data" / "tasks.json").save([t.to_dict() for t in tasks])
print(f"wrote {len(tasks)} sample tasks")
