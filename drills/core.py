"""Modelling drills: the game hands you a stub workbook, you build it in Excel, it marks it.

The point of doing this in real Excel rather than in a grid on a web page is that a
modelling test measures technique, not only judgement: building a debt schedule quickly
with no mouse, anchoring with F4, turning iterative calculation on when the interest
circularity bites. A browser grid cannot teach any of that, and pretending otherwise
would be the most expensive kind of help.

So the grader reads the workbook twice — once for formulas and once for Excel's cached
values — which lets it mark two separate things: whether the model is right, and whether
you built it or typed the answers in.
"""
from __future__ import annotations

from dataclasses import dataclass, field
from pathlib import Path
from typing import Callable

from openpyxl import Workbook, load_workbook
from openpyxl.styles import Alignment, Border, Font, PatternFill, Side
from openpyxl.utils import get_column_letter

MODELS_DIR = Path(__file__).resolve().parents[1] / "models"

# Blue for what you are given, which is the convention every bank uses for an input.
GIVEN = PatternFill("solid", fgColor="DCE9F7")
BUILD = PatternFill("solid", fgColor="FFF9E6")
HEAD = PatternFill("solid", fgColor="1F3458")
RULE = Side(style="thin", color="BBBBBB")


@dataclass
class Check:
    key: str
    label: str              # what is being checked, in the words a reviewer would use
    weight: int
    fn: Callable            # (G) -> (bool, str)
    teaches: str = ""       # why it matters, shown when it fails
    gate: bool = False      # failing this fails the drill whatever the score


@dataclass
class Drill:
    key: str
    name: str
    sheet: str
    blurb: str
    build: Callable         # (situation) -> Workbook
    checks: Callable        # (situation) -> list[Check]
    unlocks: str | None = None     # a pass counts as having done this research
    minutes: int = 30              # what it should take if you know what you are doing
    # (situation) -> "" if the drill fits this name, else the reason it does not. A drill
    # built around one kind of test or one stage must say so rather than hand over a
    # template that does not describe the company.
    applies: Callable | None = None

    def why_not(self, s) -> str:
        return self.applies(s) if self.applies else ""


# --------------------------------------------------------------------------- sheet help
def title(ws, row: int, text: str, width: int = 8) -> None:
    ws.cell(row=row, column=1, value=text)
    for c in range(1, width + 1):
        cell = ws.cell(row=row, column=c)
        cell.fill = HEAD
        cell.font = Font(bold=True, color="FFFFFF", size=10)


def label(ws, row: int, text: str, indent: int = 0, bold: bool = False) -> None:
    c = ws.cell(row=row, column=1, value=("    " * indent) + text)
    c.font = Font(bold=bold, size=10)


def given(ws, row: int, col: int, value, fmt: str = "#,##0") -> None:
    c = ws.cell(row=row, column=col, value=value)
    c.fill, c.number_format = GIVEN, fmt
    c.font = Font(size=10, color="1F3458")
    c.alignment = Alignment(horizontal="right")


def blank(ws, row: int, col: int, fmt: str = "#,##0") -> None:
    c = ws.cell(row=row, column=col)
    c.fill, c.number_format = BUILD, fmt
    c.border = Border(bottom=RULE)
    c.alignment = Alignment(horizontal="right")


def note(ws, row: int, text: str) -> None:
    c = ws.cell(row=row, column=1, value=text)
    c.font = Font(size=9, italic=True, color="666666")


def layout(ws, widths: dict[int, int]) -> None:
    for col, w in widths.items():
        ws.column_dimensions[get_column_letter(col)].width = w


def readme(wb: Workbook, drill: Drill, s) -> None:
    ws = wb.create_sheet("Read me", 0)
    layout(ws, {1: 108})
    rows = [
        (f"{s.name} — {drill.name}", True),
        ("", False),
        (drill.blurb, False),
        ("", False),
        ("Blue cells are given. Yellow cells are yours to build.", False),
        ("", False),
        ("Build them with formulas, not typed numbers. The grader reads your formulas as", False),
        ("well as your answers, and a right number with no formula behind it scores less", False),
        ("than a wrong one that was built properly — because in a real test the reviewer", False),
        ("is looking at exactly the same thing.", False),
        ("", False),
        ("Save as .xlsx in this folder and keep the file name. Each save is checked on the terminal; type XL n SUBMIT there when you are done.", False),
        ("", False),
        (f"Target time: {drill.minutes} minutes.", False),
    ]
    for i, (text, bold) in enumerate(rows, start=1):
        c = ws.cell(row=i, column=1, value=text)
        c.font = Font(bold=bold, size=12 if bold else 10)
        c.alignment = Alignment(wrap_text=False)


# --------------------------------------------------------------------------- grading
class Grid:
    """A workbook read twice: Excel's cached values, and the formulas behind them."""

    def __init__(self, path: Path, sheet: str):
        self.vals = load_workbook(path, data_only=True)[sheet]
        self.forms = load_workbook(path, data_only=False)[sheet]

    def v(self, row: int, col: int) -> float | None:
        x = self.vals.cell(row=row, column=col).value
        if isinstance(x, (int, float)):
            return float(x)
        return None

    def f(self, row: int, col: int) -> str:
        x = self.forms.cell(row=row, column=col).value
        return x if isinstance(x, str) else ""

    def built(self, row: int, col: int) -> bool:
        """True when the cell holds a formula rather than a typed number."""
        return self.f(row, col).startswith("=")

    def row_vals(self, row: int, cols: list[int]) -> list[float | None]:
        return [self.v(row, c) for c in cols]

    def all_built(self, rows: list[int], cols: list[int]) -> tuple[int, int]:
        hit = sum(1 for r in rows for c in cols if self.built(r, c))
        return hit, len(rows) * len(cols)


def near(a, b, tol: float = 0.01, floor: float = 0.5) -> bool:
    """Within a tolerance, with a floor so tiny numbers are not held to a percentage."""
    if a is None or b is None:
        return False
    return abs(a - b) <= max(floor, abs(b) * tol)


@dataclass
class Mark:
    key: str
    label: str
    ok: bool
    weight: int
    detail: str = ""
    teaches: str = ""
    gate: bool = False


@dataclass
class Result:
    drill: str
    case_id: str
    score: int
    total: int
    marks: list[Mark] = field(default_factory=list)
    error: str = ""

    @property
    def passed(self) -> bool:
        """Three quarters of the marks, and every gate.

        The gate exists for one thing: a model with the right numbers typed in rather
        than built does not pass, however well it scores. That is the rule in a real
        test and softening it here would teach the opposite of the lesson.
        """
        if self.total <= 0 or any(m.gate and not m.ok for m in self.marks):
            return False
        return self.score / self.total >= 0.75

    @property
    def gates_failed(self) -> list[Mark]:
        return [m for m in self.marks if m.gate and not m.ok]

    @property
    def pct(self) -> int:
        return round(100 * self.score / self.total) if self.total else 0


def grade(drill: Drill, s, path: Path) -> Result:
    if not path.exists():
        return Result(drill.key, s.id, 0, 0, error=f"No workbook at {path.name}. Export one first.")
    try:
        g = Grid(path, drill.sheet)
    except Exception as e:
        return Result(drill.key, s.id, 0, 0,
                      error=f"Could not read {path.name}: {e}. Keep the sheet name "
                            f"{drill.sheet!r} and save as .xlsx.")
    marks = []
    for ch in drill.checks(s):
        try:
            ok, detail = ch.fn(g)
        except Exception as e:                      # a broken model should mark, not crash
            ok, detail = False, f"could not be read ({type(e).__name__})"
        marks.append(Mark(ch.key, ch.label, bool(ok), ch.weight, detail, ch.teaches, ch.gate))
    score = sum(m.weight for m in marks if m.ok)
    return Result(drill.key, s.id, score, sum(m.weight for m in marks), marks)


def folder_for(s, base: Path | None = None) -> Path:
    """One folder per company. Six drills times fifty-four names is a flat directory
    nobody can read, and the workbooks for a name belong together the way the research
    on it does."""
    # `base` is the practice campaign's own folder; the real campaign passes nothing.
    d = (base or MODELS_DIR) / s.id
    d.mkdir(parents=True, exist_ok=True)
    return d


def drill_file(s, drill: Drill, base: Path | None = None) -> Path:
    """The old one-file-per-drill workbook. Still read where a save already has one."""
    # The file keeps the ticker in its name as well as its folder, because it leaves the
    # folder: it gets opened in Excel, attached to something, and found again in a
    # downloads pile where `fin.xlsx` means nothing.
    return folder_for(s, base) / f"{s.id}_{drill.key}.xlsx"


def path_for(s, drill: Drill, base: Path | None = None) -> Path:
    """Where this drill's tab lives: the name's one model, unless an old per-drill file
    for it already exists, which keeps its work and keeps being graded."""
    old = drill_file(s, drill, base)
    if old.exists():
        return old
    from drills.model import model_path
    return model_path(s, base)


def archive_models(stamp: str, base: Path | None = None) -> int:
    """Move every exported and graded workbook into a datestamped folder.

    A reset that leaves these behind is not a reset. The grader reads whatever workbook
    is sitting at the expected path, and it has no way of knowing which campaign built
    it — so a model completed before the reset would pass instantly afterwards, unlock
    the research it stands in for, and cost none of the new campaign's hours. Moving
    them keeps the player's work and makes starting again mean something.
    """
    root = base or MODELS_DIR
    if not root.exists():
        return 0
    # Workbooks live in a folder per company now, so the sweep goes one level deeper —
    # and skips previous archives, which are already set aside.
    books = [b for b in sorted(root.rglob("*.xlsx"))
             if not any(part.startswith("archive-") for part in b.relative_to(root).parts)]
    if not books:
        return 0
    dest = root / f"archive-{stamp}"
    for b in books:
        target = dest / b.relative_to(root)
        target.parent.mkdir(parents=True, exist_ok=True)
        b.rename(target)
    # Leave no empty company folders behind.
    for d in sorted(root.iterdir(), reverse=True):
        if d.is_dir() and not d.name.startswith("archive-") and not any(d.iterdir()):
            d.rmdir()
    return len(books)


def drop_model_archive(stamp: str, base: Path | None = None) -> bool:
    """Delete the workbooks set aside with the campaign of this stamp, which is gone."""
    import shutil
    d = (base or MODELS_DIR) / f"archive-{stamp}"
    if not d.is_dir():
        return False
    shutil.rmtree(d)
    return True


def archived_model_sets() -> list[Path]:
    """Every set of workbooks set aside by a reset, newest first."""
    if not MODELS_DIR.exists():
        return []
    return sorted((p for p in MODELS_DIR.glob("archive-*") if p.is_dir()), reverse=True)


def workbook_for(drill: Drill, s, base: Path | None = None) -> tuple[Path, bool]:
    """The workbook this drill's tab lives in, written if there is none: (path, written).

    New work goes into the name's one model, written whole the first time (`drills.model`).
    A workbook that exists is never rewritten, whether the model or an old per-drill file.
    """
    p = path_for(s, drill, base)
    if p.exists():
        return p, False
    from drills.model import export as export_model
    return export_model(s, base), True


def export(drill: Drill, s, base: Path | None = None) -> Path:
    """One drill on its own, in its own file, as before the model. Rewrites that file.

    The game no longer writes these (it writes the model, `workbook_for`); the tests and the
    reference models in `test_selfplay.py` grade each drill alone through it.
    """
    wb = drill.build(s)
    readme(wb, drill, s)
    from drills.coach import annotate
    annotate(drill, wb)
    p = drill_file(s, drill, base)
    wb.save(p)
    return p
