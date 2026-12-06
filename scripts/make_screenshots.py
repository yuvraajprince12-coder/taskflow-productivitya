"""Render the recorded output traces as terminal-style screenshots -> outputs/screenshots/*.png"""
import re
import sys
import textwrap
from pathlib import Path

import matplotlib
matplotlib.use("Agg")
import matplotlib.pyplot as plt

ROOT = Path(__file__).resolve().parents[1]
OUT = ROOT / "outputs"
SHOTS = OUT / "screenshots"


def render(text: str, title: str, path: Path, width: int = 100):
    lines = []
    for ln in text.rstrip().splitlines():
        lines += textwrap.wrap(ln, width, subsequent_indent="    ", drop_whitespace=False) or [""]
    h = 0.17 * len(lines) + 0.9
    fig = plt.figure(figsize=(10.5, h), facecolor="#0f172a")
    ax = fig.add_axes([0, 0, 1, 1]); ax.axis("off"); ax.set_xlim(0, 1); ax.set_ylim(0, h)
    for i, c in enumerate(("#ef4444", "#f59e0b", "#22c55e")):
        ax.plot([0.022 + i * .02], [h - .3], "o", color=c, markersize=7)
    ax.text(.5, h - .3, title, color="#94a3b8", ha="center", va="center", fontsize=9, family="DejaVu Sans Mono")
    y = h - .7
    for ln in lines:
        col = "#f87171" if ln.startswith("[REJECTED]") or "  !" in ln[:6] else "#4ade80" if ln.startswith("[OK]") or "✓" in ln[:6] else "#e2e8f0"
        if ln.strip().startswith("reason:"):
            col = "#fca5a5"
        if ln.startswith("==="):
            col = "#38bdf8"
        ax.text(.015, y, ln, color=col, family="DejaVu Sans Mono", fontsize=7.6, va="top")
        y -= .17
    path.parent.mkdir(parents=True, exist_ok=True)
    fig.savefig(path, dpi=160, facecolor=fig.get_facecolor())
    plt.close(fig)
    return path


def main():
    trace = (OUT / "output_trace.txt").read_text(encoding="utf-8")
    parts = re.split(r"(?m)^(?==== \d\.)", trace)
    sec = {int(re.match(r"=== (\d)\.", p).group(1)): p for p in parts if p.startswith("===")}
    menu = (OUT / "menu_session.txt").read_text(encoding="utf-8")
    cut = menu.index("Choose an option: 5")
    menu_a, menu_b = menu[:cut].rstrip() + "\n", menu[cut:]
    jobs = [("1_display_and_add", "python scripts/demo.py - display & add", sec[1] + "\n" + sec[2]),
            ("2_invalid_inputs", "python scripts/demo.py - invalid input handling", sec[3]),
            ("3_boundary_values", "python scripts/demo.py - boundary values", sec[4]),
            ("4_update_complete_delete", "python scripts/demo.py - update / complete / delete", sec[5]),
            ("5_search", "python scripts/demo.py - search", sec[6]),
            ("6_storage_errors", "python scripts/demo.py - storage failures", sec[7]),
            ("7_productivity_report", "python main.py report", sec[8]),
            ("8a_menu_add", "python main.py  (interactive menu) - adding tasks", menu_a),
            ("8b_menu_other", "python main.py  (interactive menu) - search, complete, errors", menu_b),
            ("9_unit_tests", "python -m unittest discover -s tests -t . -v",
             "\n".join(re.sub(r" \(tests\.test_taskflow\.", "  (", l).replace(")", "", 1) if "(tests." in l else l
                       for l in (OUT / "test_results.txt").read_text().splitlines()))]
    for name, title, text in jobs:
        render(text, title, SHOTS / f"{name}.png")
    print("wrote", len(jobs), "screenshots")


if __name__ == "__main__":
    main()
