"""What a drill's tab hands on to the next step, read from the player's own workbook.

Gatto ends each chapter's JCPenney example with a figure the next chapter starts from (the
adjusted EBITDA of ch. 7 is the denominator of ch. 9's leverage, and so on). The guided case
ends each step the same way: the MD names the figure on the tab the player just built.

This reads only what the player typed or built, as Excel last saved it. It never computes
the right answer and never reads the engine, so it cannot print one: a cell that is empty,
or a workbook that is not there, reads as None and the caller says so.
"""
from __future__ import annotations

from pathlib import Path

from openpyxl import load_workbook

from drills import ALL
from drills.core import path_for

# name -> (drill, label in column A, columns to read right to left, format)
CELLS: dict[str, tuple[str, str, tuple[int, ...], str]] = {
    "run_rate": ("ltm", "Carried forward at the second-half rate of change", (3,), "money"),
    "ebitda":   ("fin", "Your defensible EBITDA", (3,), "money"),
    "fcf":      ("fin", "Free cash flow", (3,), "money"),
    "tested":   ("cov", "Actual", (7, 6, 5, 4, 3), "x"),
    "cushion":  ("cov", "EBITDA cushion before breach $M", (7, 6, 5, 4, 3), "money"),
    "exit_lev": ("debt", "Net leverage", (5, 4, 3), "x"),
    "ev_low":   ("val", "Low", (3,), "money"),
    "ev_high":  ("val", "High", (3,), "money"),
    "fulcrum":  ("wf", "Which claim is the fulcrum?", (3,), "text"),
}


def drill_no(key: str) -> int:
    """The number the player types after XL."""
    return list(ALL).index(key) + 1


def _fmt(x, kind: str) -> str | None:
    if kind == "text":
        t = str(x).strip() if x is not None else ""
        return t or None
    if isinstance(x, bool) or not isinstance(x, (int, float)):
        return None
    if kind == "x":
        return f"{x:.2f}x"
    return f"${x:,.0f}M" if abs(x) >= 100 else f"${x:,.1f}M"


_CACHE: dict = {}


def _sheet(path: Path, sheet: str):
    """The saved values of one sheet, read once per save of the file.

    The committee's live read and the guide ask for these after every move; reading a whole
    model each time made a walk of the guided case ten times slower. Keyed on the file's
    modification time, so a save in Excel is always read fresh.
    """
    try:
        stamp = path.stat().st_mtime_ns
    except OSError:
        return None
    k = (str(path), sheet)
    hit = _CACHE.get(k)
    if hit and hit[0] == stamp:
        return hit[1]
    try:
        ws = load_workbook(path, data_only=True)[sheet]
    except Exception:
        ws = None
    _CACHE[k] = (stamp, ws)
    return ws


def value(name: str, s, base: Path | None = None):
    """The player's own cell for `name` as Excel last saved it: a number, a text for the
    fulcrum, or None if there is nothing there to read."""
    key, text, cols, kind = CELLS[name]
    path = path_for(s, ALL[key], base)
    ws = _sheet(path, ALL[key].sheet)
    if ws is None:
        return None
    for row in ws.iter_rows(min_col=1, max_col=1):
        cell = row[0]
        if isinstance(cell.value, str) and cell.value.strip().startswith(text):
            for col in cols:
                x = ws.cell(row=cell.row, column=col).value
                if _fmt(x, kind) is not None:
                    return x.strip() if isinstance(x, str) else float(x)
            return None
    return None


def read(name: str, s, base: Path | None = None) -> str | None:
    """The player's own figure for `name`, formatted, or None if there is none to read."""
    return _fmt(value(name, s, base), CELLS[name][3])
