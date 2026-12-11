"""The MD beside the workbook: where each figure lives, and one note at a time on a check.

Two things, both public and neither carrying a figure:

**Sources.** Every input row of a drill names the filing section and the terminal screen
that hold it, using the section headings `situations/filing.py` actually prints. On export
each row's label cell gets an Excel comment in her voice, so the pointer is on the sheet
before a number is typed. A row that is worked out from the rows above says so, because
"no filing has this" is itself the lesson of the fourth quarter.

**Coaching.** After a check or a submit she raises one thing: the heaviest failed check
(a gate first), and gets more specific each time the same check fails — a nudge, then
where to look, then the method from the grader's own `teaches` line. She never quotes a
figure: the grader's `detail` (which prints the expected value) is never read here.

Design: docs/design/model-by-step.md, sections 5 and 6.
"""
from __future__ import annotations

from dataclasses import dataclass

from openpyxl.comments import Comment

MD = "Ferrance"
DERIVED = "derived"


@dataclass(frozen=True)
class Source:
    form: str            # "10-K", "10-Q", or DERIVED
    section: str         # a heading the filing prints; "" when derived
    screens: tuple[str, ...]
    say: str             # her line, with no figure in it

    def where(self) -> str:
        if self.form == DERIVED:
            return "Worked out from the rows above; no filing prints it"
        return f"{self.form} · {self.section} · {', '.join(self.screens)}"


_Q_OPS = Source("10-Q", "Item 2. Management's discussion and analysis", ("FIL", "QTR"),
                "Revenue by quarter is in the 10-Q MD&A table. The full year is in the "
                "10-K, Item 7. Last year's quarters are the 10-Qs' comparative column.")
_Q_REC = Source("10-Q", "Reconciliation to adjusted EBITDA", ("FIL", "FA"),
                "EBITDA is not on the face of the statements. Use the reconciliation table "
                "in each 10-Q, and the 10-K's for the year.")
_DERIVE = Source(DERIVED, "", ("QTR",),
                 "Nobody files this. Work it out from what you have already entered.")

SOURCES: dict[str, dict[str, Source]] = {
    "ltm": {
        "c_rev": _Q_OPS, "p_rev": _Q_OPS,
        "c_ebitda": _Q_REC, "p_ebitda": _Q_REC,
        "c_adj": _Q_REC, "p_adj": _Q_REC,
        "q4_yoy": _DERIVE, "h2_cur": _DERIVE, "h2_pri": _DERIVE, "h2_yoy": _DERIVE,
        "rr_fy_adj": Source("10-K", "Reconciliation of net income to adjusted EBITDA",
                            ("FIL", "FA"), "Management's headline is the 10-K "
                            "reconciliation's bottom line. Take theirs, then test it."),
        "rr_implied": _DERIVE, "rr_gap": _DERIVE,
        "netdebt": Source("10-K", "Note 4. Long-term debt", ("CAP",),
                          "Debt at principal is in Note 4. Cash is on the Item 8 balance "
                          "sheet. Net one against the other."),
        "lev_mgmt": _DERIVE, "lev_rr": _DERIVE,
    },
}

# Which row a check is about, where the check's key is not itself a row.
CHECK_ROW: dict[str, dict[str, str]] = {
    "ltm": {"q4_derived": "c_ebitda", "h2": "h2_cur", "implied": "rr_implied"},
}


def _rows(drill_key: str) -> dict[str, int]:
    from drills import ALL
    mod = __import__(ALL[drill_key].build.__module__, fromlist=["R"])
    return getattr(mod, "R", {})


def source_for(drill_key: str, check_key: str) -> Source | None:
    src = SOURCES.get(drill_key, {})
    return src.get(CHECK_ROW.get(drill_key, {}).get(check_key, check_key))


def annotate(drill, wb) -> int:
    """Put her pointer on each input row's label cell. Returns how many were written."""
    src = SOURCES.get(drill.key)
    if not src:
        return 0
    ws, rows, n = wb[drill.sheet], _rows(drill.key), 0
    for key, so in src.items():
        if key not in rows:
            continue
        c = ws.cell(row=rows[key], column=1)
        c.comment = Comment(f"{so.say}\n\nWhere: {so.where()}", MD, width=320, height=110)
        n += 1
    return n


def coach(drill_key: str, result, tries: dict[str, int] | None = None) -> tuple[str, str, int]:
    """(her line, the check it is about, the hint tier) for the one thing to fix next.

    `tries` counts how often each check has failed before; the caller keeps it. A clean
    result gives ("", "", 0). Nothing in the line is read from `Mark.detail`.
    """
    failed = [m for m in result.marks if not m.ok]
    if not failed:
        return "", "", 0
    m = max(failed, key=lambda m: (m.gate, m.weight))
    tier = min(3, 1 + (tries or {}).get(m.key, 0))
    so = source_for(drill_key, m.key)
    if tier == 1:
        line = f"Look again at '{m.label}'. Before you change it, ask where it came from."
    elif tier == 2:
        line = (f"'{m.label}': {so.say} Where: {so.where()}." if so else
                f"'{m.label}': go back to the filing it comes from, on FIL.")
    else:
        line = f"'{m.label}': {m.teaches}" if m.teaches else f"'{m.label}': {so.say if so else ''}"
    return line.strip(), m.key, tier
