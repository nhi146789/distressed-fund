"""Drill five: the covenant compliance schedule, including the add-back cap.

The question a compliance schedule answers is not "are they in compliance". It is "how
far can this fall before they are not", and the answer has to be in EBITDA, because
EBITDA is what falls.

Three things make this harder than it looks, and all three are the point of the drill.

**The EBITDA is defined by the agreement, not by accounting.** It starts from reported
EBITDA and adds back what the definition permits. Documented one-time items go in whole.
Unrealised cost savings and synergies go in too — but capped, usually at 25% of the
EBITDA they form part of. *Of the number they are part of*: the cap applies to the output,
not the input, so the definition is circular. Either turn iterative calculation on and let
it settle, or solve it: everything the cap does not touch, divided by one minus the cap.

**The level moves.** Step-downs tighten the test every year. Testing all five dates
against today's level is the most common way to build this schedule wrong, and it hides
the quarter where the covenant catches up with the business rather than the other way
around.

**The cushion is the deliverable.** Net debt divided by the level is the EBITDA that
makes the test exactly. Everything above that is cushion. A creditor asks for that number
in dollars and as a percentage, and nothing else in the schedule gets quoted.
"""
from __future__ import annotations

from openpyxl import Workbook

from analysis.covenants import cap_for, covenants, schedule
from drills.core import Check, Drill, blank, given, label, layout, near, note, title

SHEET = "Covenant"

COLS = [3, 4, 5, 6, 7]          # five trailing-twelve-month test dates
R = {
    "head": 4,
    "reported": 5, "onetime": 6, "runrate": 7, "uncapped": 8, "cap": 9,
    "disallowed": 10, "ca": 11,
    "test": 13,
    "netdebt": 14, "actual": 15, "level": 16, "headroom": 17, "cushion": 18,
    "cushion_pct": 19, "status": 20,
}


def _primary(s):
    """The covenant the schedule is built on: the financial test, not the incurrence one."""
    cs = covenants(s)
    for c in cs:
        if c.kind in ("maintenance", "springing") and c.key != "default":
            return c
    return cs[0]


def build(s) -> Workbook:
    wb = Workbook()
    ws = wb.active
    ws.title = SHEET
    layout(ws, {1: 50, 2: 2, 3: 13, 4: 13, 5: 13, 6: 13, 7: 13})

    cov = _primary(s)
    sch = schedule(s, cov)
    periods = [r.period for r in sch.rows]

    title(ws, 1, f"{s.name.upper()} — COVENANT COMPLIANCE", 7)
    note(ws, 2, f"{cov.name}. Opening level {cov.opening:.2f}x, stepping down "
                f"{cov.step:.2f}x a year. Cap on unrealised savings: "
                f"{cap_for(s.docs)*100:.0f}% of credit agreement EBITDA. $M.")

    title(ws, R["head"], "CREDIT AGREEMENT EBITDA — TRAILING TWELVE MONTHS", 7)
    for i, p in enumerate(periods):
        ws.cell(row=R["head"], column=COLS[i], value=p)

    for key, text, bold in (
            ("reported", "Reported EBITDA", False),
            ("onetime", "Add: one-time items permitted in full", False),
            ("runrate", "Add: run-rate savings and synergies claimed", False),
            ("uncapped", "Uncapped total", False),
            ("cap", f"Cap: {cap_for(s.docs)*100:.0f}% of credit agreement EBITDA", False),
            ("disallowed", "Disallowed above the cap", False),
            ("ca", "Credit agreement EBITDA", True)):
        label(ws, R[key], text, bold=bold)
        for c in COLS:
            blank(ws, R[key], c, "#,##0.0")

    title(ws, R["test"], "THE TEST", 7)
    for key, text, fmt, bold in (
            ("netdebt", "Net debt at the test date", "#,##0.0", False),
            ("actual", "Actual", '0.00"x"', False),
            ("level", "Level in force", '0.00"x"', False),
            ("headroom", "Headroom %", "0.0%", False),
            ("cushion", "EBITDA cushion before breach $M", "#,##0.0", True),
            ("cushion_pct", "Cushion as a share of EBITDA", "0.0%", False)):
        label(ws, R[key], text, bold=bold)
        for c in COLS:
            blank(ws, R[key], c, fmt)

    note(ws, R["status"] + 1,
         "The level is not the same in every column. Step-downs run forward in time, so the "
         "earliest date carries the loosest test. Build the level as a formula off the "
         "opening level and the step, not by typing today's number across the row.")
    note(ws, R["status"] + 2,
         "The cap is circular: it is a share of the number it is helping to make. Turn "
         "iterative calculation on, or solve it — base divided by one minus the cap.")
    return wb


def checks(s) -> list[Check]:
    cov = _primary(s)
    sch = schedule(s, cov)
    rows = sch.rows

    def row_match(rowkey, want, label_text, weight, tol=0.02, gate=False, teaches="",
                  floor=0.5, all_periods=False):
        """`floor` matters: near() allows half a unit absolutely, which is right for $M
        and wrong for a multiple, where the whole schedule moves by a quarter turn."""
        def fn(G, _rk=rowkey, _w=want, _t=tol, _f=floor, _all=all_periods):
            got = [G.v(R[_rk], c) for c in COLS]
            if all(g is None for g in got):
                return False, "nothing built"
            hits = sum(1 for a, b in zip(got, _w) if near(a, b, _t, _f))
            need = len(_w) if _all else len(_w) - 1
            return hits >= need, f"{hits} of {len(_w)} periods match"
        return Check(rowkey, label_text, weight, fn, gate=gate, teaches=teaches)

    reported = [r.ltm_reported for r in rows]
    onetime = [r.ca.one_time for r in rows]
    claimed = [r.ca.run_rate_claimed for r in rows]
    ca = [r.ca.value for r in rows]
    disallowed = [r.ca.disallowed for r in rows]
    levels = [r.level for r in rows]
    actual = [r.metric_value for r in rows]
    cushion = [r.cushion_ebitda for r in rows]

    def formulas_in(rowkeys, need):
        def fn(G):
            hit = sum(1 for rk in rowkeys for c in COLS if G.built(R[rk], c))
            return hit >= need, f"{hit} formula cells across those rows"
        return fn

    return [
        row_match("reported", reported, "Reported EBITDA, trailing twelve months", 12,
                  gate=True,
                  teaches="Four quarters rolled, not the fiscal year. A test date in the "
                          "middle of a year is tested on the twelve months to that date."),
        row_match("onetime", onetime, "One-time items permitted in full", 9,
                  teaches="The definition lists what goes in whole. Documented, dated, "
                          "non-recurring."),
        row_match("runrate", claimed, "Run-rate savings claimed", 9,
                  teaches="What management is asking for before the cap is applied."),
        row_match("disallowed", disallowed, "Disallowed above the cap", 14,
                  tol=0.08, floor=0.3, all_periods=True,
                  teaches="Zero in a period is a legitimate answer: the cap only bites when "
                          "the claim is more than a quarter of the result."),
        row_match("ca", ca, "Credit agreement EBITDA", 16, all_periods=True,
                  teaches="Base divided by one minus the cap when the cap binds, the simple "
                          "sum when it does not. Getting this one right is the drill."),

        Check("ca_built", "Credit agreement EBITDA is built, not typed", 10,
              formulas_in(["ca", "uncapped"], 6), gate=True,
              teaches="A circular definition solved by hand and typed in is a number nobody "
                      "can check and nothing can update."),

        row_match("level", levels, "The level in force at each test date", 14, tol=0.005,
                  floor=0.02, all_periods=True,
                  teaches="Step-downs. If every column holds the same number, the schedule "
                          "cannot show you the quarter the covenant catches the business."),
        row_match("actual", actual, "The ratio actually tested", 12, floor=0.03,
                  teaches="Net debt over credit agreement EBITDA, at each date."),
        row_match("cushion", cushion, "EBITDA cushion before breach", 14, tol=0.05,
                  teaches="Net debt divided by the level is the EBITDA that makes the test "
                          "exactly. The cushion is what sits above it, and it is the only "
                          "line in this schedule anyone quotes."),
    ]


def _applies(s) -> str:
    """The stub is a leverage schedule. Where the company has none, say why, do not export.

    Meridian is in Chapter 11 and its covenants are superseded, so there is nothing to
    test. Tamarind's only financial test is a current ratio, a minimum, which this
    template does not describe — the sheet would have told the player to divide net debt
    by EBITDA and then marked them against a current ratio.
    """
    cov = _primary(s)
    if cov.key == "default":
        return ("Does not apply: the company is in default or a proceeding and its "
                "financial covenants are no longer operative. There is nothing to test.")
    if not cov.metric.endswith("leverage"):
        return (f"Does not apply: the financial test here is a {cov.name.lower()} "
                f"({cov.metric.replace('_', ' ')}), not a leverage maintenance test, and "
                f"this schedule is built for leverage. Read it on COV instead.")
    return ""


DRILL = Drill(key="cov", name="Covenant compliance schedule", sheet=SHEET,
              blurb="Build the compliance schedule across five trailing-twelve-month test "
                    "dates. Credit agreement EBITDA first — including the cap on unrealised "
                    "savings, which is a share of the number it is part of and therefore "
                    "circular. Then the test, with the step-downs, and the cushion in EBITDA "
                    "terms. Figures come from the filings and the debt note.",
              build=build, checks=checks, unlocks="capstruct", minutes=40,
              applies=_applies)
