"""Drill one: a three-year debt schedule with a cash sweep.

The most tested model in credit, and the one with the circularity in it: interest depends
on average balances, average balances depend on repayments, repayments depend on cash flow
after interest. Excel will complain until iterative calculation is switched on, and
knowing that is half the test.
"""
from __future__ import annotations

from openpyxl import Workbook

from drills.core import Check, Drill, blank, given, label, layout, near, note, title

SHEET = "Debt schedule"
YR = [3, 4, 5]                       # columns C, D, E  — FY+1, FY+2, FY+3

R = {
    "assum": 4, "min_cash": 5, "sweep_pct": 6, "rev_commit": 7, "rev_rate": 8,
    "t1_rate": 9, "t2_rate": 10, "amort_pct": 11,
    "fcast": 14, "ebitda": 15, "interest": 16, "tax": 17, "capex": 18, "nwc": 19, "fcf": 20,
    "sched": 23, "open_cash": 24, "fcf2": 25, "amort": 26, "avail": 27, "sweep": 28,
    "revmove": 29, "close_cash": 30,
    "stack": 32,
    "rev_open": 33, "rev_move": 34, "rev_close": 35,
    "t1_open": 36, "t1_amort": 37, "t1_sweep": 38, "t1_close": 39,
    "t2_open": 40, "t2_close": 41,
    "total": 42, "net": 43,
    "checks": 45, "netlev": 46, "cover": 47,
}
MIN_CASH, SWEEP, AMORT_PCT = 25.0, 0.75, 0.01


def _rates(s):
    """The two term tranches, senior first, with their cash coupons."""
    t = sorted(s.tranches, key=lambda x: x.rank)[:2]
    while len(t) < 2:
        t = t + [t[-1]]
    return t


def build(s) -> Workbook:
    wb = Workbook()
    ws = wb.active
    ws.title = SHEET
    layout(ws, {1: 42, 2: 2, 3: 13, 4: 13, 5: 13})
    t1, t2 = _rates(s)
    y = s.years[-1]
    base = y.honest_ebitda

    title(ws, 1, f"{s.name.upper()} — DEBT SCHEDULE", 5)
    note(ws, 2, "All figures $M. Blue is given, yellow is yours. Build with formulas.")

    title(ws, R["assum"], "ASSUMPTIONS", 5)
    for r, text, val, fmt in [
        ("min_cash", "Minimum cash the business must hold", MIN_CASH, "#,##0"),
        ("sweep_pct", "Cash sweep, % of excess free cash flow", SWEEP, "0%"),
        ("rev_commit", "Revolver commitment", float(s.abl_commitment or 150), "#,##0"),
        ("rev_rate", "Revolver rate", 0.0785, "0.00%"),
        ("t1_rate", f"{t1.name} rate", float(t1.cash_coupon), "0.00%"),
        ("t2_rate", f"{t2.name} rate", float(t2.cash_coupon), "0.00%"),
        ("amort_pct", f"{t1.name} mandatory amortisation, % of original", AMORT_PCT, "0.0%"),
    ]:
        label(ws, R[r], text)
        given(ws, R[r], 3, val, fmt)

    title(ws, R["fcast"], "OPERATING FORECAST", 5)
    for i, c in enumerate(YR):
        ws.cell(row=R["fcast"], column=c, value=f"FY{27+i}")
    ebitda = [round(base * m, 1) for m in (1.00, 1.05, 1.09)]
    capex = [round(-y.capex * m, 1) for m in (1.00, 1.03, 1.05)]
    # negative is a use of cash, as the cash flow statement prints it
    nwc = [round(-y.delta_nwc * m, 1) for m in (0.6, 0.4, 0.3)]
    label(ws, R["ebitda"], "EBITDA")
    label(ws, R["interest"], "Cash interest")
    label(ws, R["tax"], "Cash taxes")
    label(ws, R["capex"], "Capex")
    label(ws, R["nwc"], "Changes in operating assets and liabilities")
    label(ws, R["fcf"], "Free cash flow before debt service", bold=True)
    for i, c in enumerate(YR):
        given(ws, R["ebitda"], c, ebitda[i], "#,##0.0")
        blank(ws, R["interest"], c, "#,##0.0")
        given(ws, R["tax"], c, 0, "#,##0.0")
        given(ws, R["capex"], c, capex[i], "#,##0.0")
        given(ws, R["nwc"], c, nwc[i], "#,##0.0")
        blank(ws, R["fcf"], c, "#,##0.0")
    note(ws, R["fcf"] + 1, "Cash interest is yours to build: it depends on the balances below, "
                           "which depend on it. Turn on iterative calculation.")

    title(ws, R["sched"], "CASH AND SWEEP", 5)
    for i, c in enumerate(YR):
        ws.cell(row=R["sched"], column=c, value=f"FY{27+i}")
    for r, text in [("open_cash", "Opening cash"), ("fcf2", "Free cash flow before debt service"),
                    ("amort", "Mandatory amortisation"), ("avail", "Cash available for sweep"),
                    ("sweep", "Cash sweep"), ("revmove", "Revolver draw / (repay)"),
                    ("close_cash", "Closing cash")]:
        label(ws, R[r], text, bold=(r == "close_cash"))
        for c in YR:
            blank(ws, R[r], c, "#,##0.0")
    given(ws, R["open_cash"], YR[0], float(max(y.cash, 0)), "#,##0.0")

    title(ws, R["stack"], "THE STACK", 5)
    for r, text, indent in [
        ("rev_open", "Revolver — opening", 0), ("rev_move", "draw / (repay)", 1),
        ("rev_close", "closing", 1),
        ("t1_open", f"{t1.name} — opening", 0), ("t1_amort", "mandatory amortisation", 1),
        ("t1_sweep", "cash sweep", 1), ("t1_close", "closing", 1),
        ("t2_open", f"{t2.name} — opening", 0), ("t2_close", "closing", 1),
        ("total", "Total debt", 0), ("net", "Net debt", 0),
    ]:
        label(ws, R[r], text, indent, bold=r in ("total", "net"))
        for c in YR:
            blank(ws, R[r], c, "#,##0.0")
    given(ws, R["rev_open"], YR[0], float(s.abl_drawn or 0), "#,##0.0")
    given(ws, R["t1_open"], YR[0], float(t1.amount), "#,##0.0")
    given(ws, R["t2_open"], YR[0], float(t2.amount), "#,##0.0")

    title(ws, R["checks"], "WHAT THE REVIEWER LOOKS AT FIRST", 5)
    label(ws, R["netlev"], "Net leverage")
    label(ws, R["cover"], "Interest coverage")
    for c in YR:
        blank(ws, R["netlev"], c, "0.00\"x\"")
        blank(ws, R["cover"], c, "0.00\"x\"")
    return wb


# --------------------------------------------------------------------------- grading
def _filled(g, keys) -> int:
    """How many of these build cells the player has actually populated."""
    return sum(1 for k in keys for c in YR if g.v(R[k], c) is not None)


def checks(s) -> list[Check]:
    t1, t2 = _rates(s)

    def rollforward(g):
        """Closing = opening less what was repaid, in every tranche, in every year."""
        if not _filled(g, ("rev_close", "t1_close", "t2_close")):
            return False, "the stack is empty"
        bad = []
        for i, c in enumerate(YR):
            rv = [g.v(R[k], c) for k in ("rev_open", "rev_move", "rev_close")]
            if None not in rv and not near(rv[2], rv[0] + rv[1]):
                bad.append(f"revolver FY{27+i}")
            t = [g.v(R[k], c) for k in ("t1_open", "t1_amort", "t1_sweep", "t1_close")]
            if None not in t and not near(t[3], t[0] - abs(t[1]) - abs(t[2])):
                bad.append(f"{t1.name} FY{27+i}")
            u = [g.v(R[k], c) for k in ("t2_open", "t2_close")]
            if None not in u and not near(u[1], u[0]):
                bad.append(f"{t2.name} FY{27+i}")
        return (not bad, "balances roll forward" if not bad else "breaks at " + ", ".join(bad[:3]))

    def continuity(g):
        """This year's opening is last year's closing. Cash too."""
        if not _filled(g, ("rev_close", "t1_close", "close_cash")):
            return False, "the stack is empty"
        bad = []
        for a, b in zip(YR, YR[1:]):
            for k in ("rev", "t1", "t2"):
                o, cl = g.v(R[f"{k}_open"], b), g.v(R[f"{k}_close"], a)
                if o is not None and cl is not None and not near(o, cl):
                    bad.append(k)
            oc, cc = g.v(R["open_cash"], b), g.v(R["close_cash"], a)
            if oc is not None and cc is not None and not near(oc, cc):
                bad.append("cash")
        return (not bad, "periods join up" if not bad else "a gap at " + ", ".join(sorted(set(bad))))

    def interest_on_average(g):
        """Interest struck on average balances, not opening ones."""
        rates = [g.v(R["rev_rate"], 3), g.v(R["t1_rate"], 3), g.v(R["t2_rate"], 3)]
        bad, used_opening = [], 0
        for i, c in enumerate(YR):
            shown = g.v(R["interest"], c)
            if shown is None:
                bad.append(f"FY{27+i} empty"); continue
            avg = opening = 0.0
            for k, rate in zip(("rev", "t1", "t2"), rates):
                o, cl = g.v(R[f"{k}_open"], c), g.v(R[f"{k}_close"], c)
                if o is None or cl is None or rate is None:
                    return False, "the stack is not complete enough to check interest"
                avg += (o + cl) / 2 * rate
                opening += o * rate
            if near(abs(shown), avg, 0.03):
                continue
            if near(abs(shown), opening, 0.03):
                used_opening += 1
            else:
                bad.append(f"FY{27+i}")
        if used_opening and not bad:
            return False, "struck on opening balances; a reviewer expects average balances"
        if not bad:
            spread = abs(avg - opening) / max(abs(avg), 1)
            return True, ("interest ties to average balances" if spread > 0.01 else
                          "interest ties; balances move too little here for average and "
                          "opening to differ")
        return False, "does not tie in " + ", ".join(bad[:3])

    def fcf_build(g):
        bad = []
        for i, c in enumerate(YR):
            parts = [g.v(R[k], c) for k in ("ebitda", "interest", "tax", "capex", "nwc")]
            shown = g.v(R["fcf"], c)
            if None in parts or shown is None:
                bad.append(f"FY{27+i}"); continue
            # capex is already negative in the stub; interest may be typed either way
            expect = parts[0] - abs(parts[1]) - abs(parts[2]) + parts[3] + parts[4]
            if not near(shown, expect, 0.02):
                bad.append(f"FY{27+i}")
        return (not bad, "free cash flow ties" if not bad else "does not tie in " + ", ".join(bad))

    def sweep_rule(g):
        if not _filled(g, ("sweep", "avail")):
            return False, "the sweep is empty"
        pct = g.v(R["sweep_pct"], 3) or SWEEP
        bad = []
        for i, c in enumerate(YR):
            avail, sweep = g.v(R["avail"], c), g.v(R["sweep"], c)
            t1c, t1o = g.v(R["t1_close"], c), g.v(R["t1_open"], c)
            if avail is None or sweep is None:
                bad.append(f"FY{27+i} empty"); continue
            want = max(0.0, avail) * pct
            if t1o is not None:
                want = min(want, max(0.0, t1o))        # cannot sweep more than is owed
            if not near(abs(sweep), want, 0.03):
                bad.append(f"FY{27+i}")
        return (not bad, f"sweep is {pct:.0%} of what is available" if not bad
                else "wrong in " + ", ".join(bad[:3]))

    def minimum_cash(g):
        if not _filled(g, ("close_cash",)):
            return False, "closing cash is empty"
        floor = g.v(R["min_cash"], 3) or MIN_CASH
        bad = [f"FY{27+i}" for i, c in enumerate(YR)
               if (v := g.v(R["close_cash"], c)) is not None and v < floor - 0.5]
        return (not bad, f"cash never goes below {floor:,.0f}" if not bad
                else "falls below the minimum in " + ", ".join(bad))

    def revolver_covers(g):
        """If the business cannot fund itself the revolver has to draw. A model that
        lets cash go negative rather than drawing is not a model of this company."""
        if not _filled(g, ("close_cash", "revmove")):
            return False, "the cash line is empty"
        bad = []
        for i, c in enumerate(YR):
            cc, mv = g.v(R["close_cash"], c), g.v(R["rev_move"], c)
            floor = g.v(R["min_cash"], 3) or MIN_CASH
            if cc is None or mv is None:
                continue
            if cc < floor - 0.5 and mv <= 0:
                bad.append(f"FY{27+i}")
        return (not bad, "the revolver draws when it is needed" if not bad
                else "no draw where one was needed: " + ", ".join(bad))

    def totals(g):
        if not _filled(g, ("total",)):
            return False, "total debt is empty"
        bad = []
        for i, c in enumerate(YR):
            tot = g.v(R["total"], c)
            parts = [g.v(R[k], c) for k in ("rev_close", "t1_close", "t2_close")]
            net, cash = g.v(R["net"], c), g.v(R["close_cash"], c)
            if tot is None or None in parts:
                bad.append(f"FY{27+i} total"); continue
            if not near(tot, sum(parts)):
                bad.append(f"FY{27+i} total")
            if net is not None and cash is not None and not near(net, tot - cash):
                bad.append(f"FY{27+i} net")
        return (not bad, "totals add up" if not bad else "wrong at " + ", ".join(bad[:3]))

    def ratios(g):
        bad = []
        for i, c in enumerate(YR):
            lev, cov = g.v(R["netlev"], c), g.v(R["cover"], c)
            net, eb, intr = g.v(R["net"], c), g.v(R["ebitda"], c), g.v(R["interest"], c)
            if None in (lev, net, eb) or not near(lev, net / eb, 0.02, 0.05):
                bad.append(f"FY{27+i} leverage")
            if None not in (cov, eb, intr) and abs(intr) > 0.01 and \
                    not near(cov, eb / abs(intr), 0.02, 0.05):
                bad.append(f"FY{27+i} coverage")
        return (not bad, "ratios tie to the schedule" if not bad
                else "wrong at " + ", ".join(bad[:3]))

    def formulas(g):
        rows = [R[k] for k in ("interest", "fcf", "amort", "avail", "sweep", "revmove",
                               "close_cash", "rev_close", "t1_amort", "t1_sweep", "t1_close",
                               "t2_close", "total", "net", "netlev", "cover")]
        hit, n = g.all_built(rows, YR)
        share = hit / n if n else 0
        return (share >= 0.85,
                f"{hit} of {n} build cells hold formulas"
                + ("" if share >= 0.85 else " — the rest are typed numbers"))

    return [
        Check("roll", "Balances roll forward", 14, rollforward,
              "Opening less repayments equals closing. If that does not hold the schedule "
              "is decoration."),
        Check("cont", "Periods join up", 10, continuity,
              "This year's opening is last year's closing. A gap here is the most common "
              "error in a timed test."),
        Check("fcf", "Free cash flow ties", 10, fcf_build,
              "EBITDA less cash interest, tax, capex, plus the working capital movement."),
        Check("int", "Interest on average balances", 14, interest_on_average,
              "Striking interest on opening balances overstates it when debt is being "
              "repaid. Average balances is the convention, and it is what creates the "
              "circularity."),
        Check("sweep", "The sweep is applied correctly", 12, sweep_rule,
              "The sweep takes its percentage of what is actually available after "
              "mandatory amortisation, and can never repay more than is outstanding."),
        Check("mincash", "Cash never breaches the minimum", 10, minimum_cash,
              "The business has to hold a cash balance. A sweep that drains it is wrong."),
        Check("revolver", "The revolver draws when it has to", 10, revolver_covers,
              "If free cash flow does not cover the obligations, the revolver funds the "
              "gap. A model where cash simply goes negative is not modelling this company."),
        Check("total", "Totals and net debt add up", 8, totals),
        Check("ratio", "Leverage and coverage tie", 6, ratios),
        Check("built", "It was built, not typed", 16, formulas,
              "The grader reads your formulas. In a real test the reviewer does the same, "
              "and a hardcoded number is the first thing they find.", gate=True),
    ]


DRILL = Drill(
    key="debt", name="Debt schedule with a cash sweep", sheet=SHEET,
    blurb="Three years. Build the interest, the free cash flow, the sweep, the revolver "
          "and the stack. Interest runs on average balances, which makes it circular: "
          "File > Settings > Calculation, enable iterative calculation.",
    build=build, checks=checks, unlocks="model", minutes=35)
