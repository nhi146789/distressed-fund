"""One model per name, a tab per step, each tab building on the one before.

Gatto builds a single JCPenney model through Part Two: the adjusted income exhibit of
ch. 7 (pp. 217-218) is the EBITDA ch. 9 levers through (p. 277), ch. 10 carries it forward
(p. 312) and ch. 11 values it (p. 333). The six drills used to be six unrelated files. Here
they are the tabs of one workbook, in the order of the steps, and the cells a later tab
starts from are formulas into the tab that produced them:

    3(a)  LTM                the run-rate, from the 10-Qs
    3(a)  Three statement    the add-back bridge: YOUR defensible EBITDA
    3(c)  Covenant           the test as the credit agreement defines it
    4     Debt schedule      starts from your EBITDA (x1.00, x1.05, x1.09)
    5     Valuation          the denominator is your EBITDA
    5     Waterfall          the value poured down is your valuation's midpoint

The workbook is written once, whole, the first time any tab is asked for, and never again.
Writing a tab into a workbook the player has saved would mean rewriting their file: openpyxl
drops the values Excel cached (which the grader reads), drops charts, and a copy open in
Excel would save straight over the new tab. A file written once and only ever opened has
none of those failure modes, and an empty tab costs nothing.

Each tab keeps its drill's sheet name and is graded on its own by its drill, exactly as the
separate files were; a linked input is read as the value Excel computed, so a later tab is
marked on the arithmetic it does with whatever the earlier tab handed it. The covenant tab
takes no link: credit agreement EBITDA is the document's definition, not the analyst's.

Nothing here reads the case's resolution: every given cell comes from the drills' own
builders, and the one input that used to (the waterfall's test value) is replaced by the
player's own midpoint.
"""
from __future__ import annotations

from copy import copy
from pathlib import Path

from openpyxl import Workbook
from openpyxl.comments import Comment
from openpyxl.styles import Font, PatternFill

from drills.core import folder_for, layout

# Green for a cell that comes from another of your tabs: not given, not yours to type.
LINKED = PatternFill("solid", fgColor="E2F0D9")

# (drill, step) in the order the steps reach them. `drills.ALL` is in the same order, so
# the number after XL is the tab's place in the model.
TABS: tuple[tuple[str, str], ...] = (
    ("ltm", "3(a)"), ("fin", "3(a)"), ("cov", "3(c)"), ("debt", "4"), ("val", "5"),
    ("wf", "5"),
)
STEP_OF = dict(TABS)


def model_path(s, base: Path | None = None) -> Path:
    return folder_for(s, base) / f"{s.id}_model.xlsx"


def tabs_for(s) -> list[str]:
    """The drills this name's model has a tab for: a drill that declines the name has none."""
    from drills import ALL
    return [k for k, _ in TABS if not ALL[k].why_not(s)]


# --------------------------------------------------------------------------- the links
def links(s, present: set[str]) -> list[tuple[str, int, int, str, str]]:
    """Every cross-tab formula: (sheet, row, col, formula, what it says it is).

    Only between tabs this model has. Built from the drills' own row maps, so a drill that
    moves a row moves its link with it (`test_model.py` reads each link's target label).
    """
    from drills import debt, three_statement, valuation, waterfall
    out = []
    fin = three_statement.SHEET
    adj = three_statement._rows(s)["adj"]
    src = f"'{fin}'!$C${adj}"
    if "fin" in present and "debt" in present:
        for col, m in zip(debt.YR, (1.00, 1.05, 1.09)):
            f = f"={src}" if m == 1.00 else f"={src}*{m:.2f}"
            out.append((debt.SHEET, debt.R["ebitda"], col, f,
                        "Your defensible EBITDA, from the Three statement tab"
                        + ("" if m == 1.00 else f", grown {m - 1:.0%}")))
    if "fin" in present and "val" in present:
        out.append((valuation.SHEET, valuation.R["yours"], 3, f"={src}",
                    "Your defensible EBITDA, from the Three statement tab"))
    if "val" in present and "wf" in present:
        out.append((waterfall.SHEET, waterfall.R["ev"], 3,
                    f"='{valuation.SHEET}'!$C${valuation.R['r_mid']}",
                    "The midpoint of your range, from the Valuation tab"))
    return out


# --------------------------------------------------------------------------- building
def _copy_sheet(src, dst) -> None:
    """A sheet from one workbook into another: values, formulas, styles, widths, merges."""
    for row in src.iter_rows():
        for c in row:
            if c.value is None and not c.has_style:
                continue
            d = dst.cell(row=c.row, column=c.column, value=c.value)
            if c.has_style:
                d.font, d.fill, d.border = copy(c.font), copy(c.fill), copy(c.border)
                d.alignment, d.protection = copy(c.alignment), copy(c.protection)
                d.number_format = c.number_format
            if c.comment is not None:
                d.comment = Comment(c.comment.text, c.comment.author,
                                    width=c.comment.width, height=c.comment.height)
    for key, dim in src.column_dimensions.items():
        dst.column_dimensions[key].width = dim.width
    for rng in src.merged_cells.ranges:
        dst.merge_cells(str(rng))


def _readme(wb: Workbook, s, present: list[str]) -> None:
    from drills import ALL
    from drills.handoff import drill_no
    ws = wb.create_sheet("Read me", 0)
    layout(ws, {1: 10, 2: 10, 3: 46, 4: 30})
    ws.cell(row=1, column=1, value=f"{s.name} — your model").font = Font(bold=True, size=12)
    lines = [
        "One workbook, a tab for each step, in the order the steps reach them. A later tab "
        "starts from what an earlier one built:",
        "green cells are formulas into your own earlier tab. Change your EBITDA on the Three "
        "statement tab and the forecast, the valuation and the waterfall all move with it.",
        "Blue cells are given. Yellow cells are yours to build, with formulas: the grader reads "
        "the formulas as well as the numbers.",
        "Each save is checked on the terminal. XL n SUBMIT grades tab n on its own.",
        "This file is written once and never again by the game, so nothing you build here is "
        "ever overwritten. Keep the file name and the tab names.",
    ]
    for i, t in enumerate(lines, start=3):
        ws.cell(row=i, column=1, value=t).font = Font(size=10)
    r = len(lines) + 4
    for col, h in enumerate(("STEP", "XL", "TAB", "BUILDS"), start=1):
        ws.cell(row=r, column=col, value=h).font = Font(bold=True, size=10)
    for key in present:
        r += 1
        d = ALL[key]
        for col, v in enumerate((STEP_OF[key], f"XL {drill_no(key)}", d.sheet, d.name),
                                start=1):
            ws.cell(row=r, column=col, value=v).font = Font(size=10)


def build(s) -> Workbook:
    from drills import ALL
    from drills.coach import annotate
    present = tabs_for(s)
    wb = Workbook()
    wb.remove(wb.active)
    for key in present:
        d = ALL[key]
        one = d.build(s)
        _copy_sheet(one[d.sheet], wb.create_sheet(d.sheet))
        annotate(d, wb)
    for sheet, row, col, formula, says in links(s, set(present)):
        c = wb[sheet].cell(row=row, column=col)
        c.value = formula
        c.fill = LINKED
        c.comment = Comment(f"{says}. A link, not a typed number: change the source and "
                            f"this follows.", "Ferrance", width=300, height=80)
    _readme(wb, s, present)
    # The links have no cached value until Excel computes them; have it do so on opening.
    wb.calculation.fullCalcOnLoad = True
    return wb


def export(s, base: Path | None = None) -> Path:
    """Write the whole model, once. Never called on a file that exists."""
    p = model_path(s, base)
    if p.exists():
        raise FileExistsError(f"{p.name} exists; the game never rewrites your model.")
    build(s).save(p)
    return p
