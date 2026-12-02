"""Drill four: build the trailing twelve months out of the filings, and find the run-rate.

This is the first drill that hands over an empty sheet.

The other three give you the figures in blue and ask you to chain them together. That
tests modelling. It does not test the thing an analyst spends the first day of any new
name doing, which is getting the numbers *out of the documents* — and deciding, while
doing it, what each one means. Handing over a clean table of inputs skips the half of
the work where most of the mistakes are made.

So nothing is given here. The quarterly reports and the annual report are on the
terminal under FIL, and every figure in this workbook has to be read out of them. Three
things make that more than typing:

**The fourth quarter is not in any filing.** No company files one. It is the annual
figure less the nine months, and it has to be derived — which is exactly why the fourth
quarter is where a bad year hides. A company can report a full year that looks survivable
and have exited it at a run-rate that is not.

**The prior-year comparatives are in the quarterly reports, not the annual one.** To get
last year's fourth quarter you need last year's full year from the 10-K and last year's
nine months from the third-quarter 10-Q, which prints both.

**The conclusion is a judgement, not a sum.** Annualising the fourth quarter is wrong for
any seasonal business, and almost all of these are seasonal. The defensible read is like
for like — quarter against the same quarter, half against the same half — and then
carrying that rate of change onto the full year. The grader marks the defensible version.
"""
from __future__ import annotations

from openpyxl import Workbook

from drills.core import Check, Drill, blank, label, layout, near, note, title
from situations.reporting import quarters, run_rate

SHEET = "LTM build"

# Columns: C prior year, D current year, for each measure block.
CQ = {"q1": 3, "q2": 4, "q3": 5, "q4": 6, "fy": 7}

R = {
    "cur": 4,       # current year block header
    "c_rev": 5, "c_ebitda": 6, "c_adj": 7,
    "pri": 9,       # prior year block
    "p_rev": 10, "p_ebitda": 11, "p_adj": 12,
    "yoy": 14,
    "q4_yoy": 15, "h2_cur": 16, "h2_pri": 17, "h2_yoy": 18,
    "rr": 20,
    "rr_fy_adj": 21, "rr_implied": 22, "rr_gap": 23,
    "lev": 25,
    "netdebt": 26, "lev_mgmt": 27, "lev_rr": 28,
}


def build(s) -> Workbook:
    wb = Workbook()
    ws = wb.active
    ws.title = SHEET
    layout(ws, {1: 46, 2: 2, 3: 13, 4: 13, 5: 13, 6: 13, 7: 14})

    title(ws, 1, f"{s.name.upper()} — LTM BUILD AND RUN-RATE", 7)
    note(ws, 2, "Every figure comes out of the filings. Nothing is given. $M.")

    for key, heading in (("cur", "CURRENT YEAR — FROM THE 10-Qs AND THE 10-K"),
                         ("pri", "PRIOR YEAR — COMPARATIVES ARE IN THE 10-Qs")):
        title(ws, R[key], heading, 7)
        for i, h in enumerate(["Q1", "Q2", "Q3", "Q4 (derive)", "Full year"]):
            c = ws.cell(row=R[key], column=3 + i, value=h)

    for key, text in (("c_rev", "Revenue"), ("c_ebitda", "Reported EBITDA"),
                      ("c_adj", "Adjusted EBITDA (as management presents it)")):
        label(ws, R[key], text)
        for c in CQ.values():
            blank(ws, R[key], c, "#,##0.0")
    for key, text in (("p_rev", "Revenue"), ("p_ebitda", "Reported EBITDA"),
                      ("p_adj", "Adjusted EBITDA (as management presents it)")):
        label(ws, R[key], text)
        for c in CQ.values():
            blank(ws, R[key], c, "#,##0.0")

    title(ws, R["yoy"], "LIKE FOR LIKE", 7)
    for key, text in (("q4_yoy", "Q4 reported EBITDA, year on year %"),
                      ("h2_cur", "Second half reported EBITDA, this year"),
                      ("h2_pri", "Second half reported EBITDA, last year"),
                      ("h2_yoy", "Second half, year on year %")):
        label(ws, R[key], text)
        blank(ws, R[key], 3, "0.0%" if key.endswith("yoy") else "#,##0.0")

    title(ws, R["rr"], "THE RUN-RATE", 7)
    for key, text in (("rr_fy_adj", "Full year adjusted EBITDA (management's headline)"),
                      ("rr_implied", "Carried forward at the second-half rate of change"),
                      ("rr_gap", "Gap to the headline %")):
        label(ws, R[key], text, bold=(key == "rr_implied"))
        blank(ws, R[key], 3, "0.0%" if key == "rr_gap" else "#,##0.0")
    note(ws, R["rr"] + 4, "Do not annualise Q4. This business is seasonal and four times one "
                          "quarter is not a year. Take the rate of change and apply it.")

    title(ws, R["lev"], "WHAT IT MEANS FOR THE DEBT", 7)
    for key, text in (("netdebt", "Net debt (debt note in the 10-K, less cash)"),
                      ("lev_mgmt", "Leverage on management's adjusted EBITDA"),
                      ("lev_rr", "Leverage on the run-rate")):
        label(ws, R[key], text, bold=(key == "lev_rr"))
        blank(ws, R[key], 3, "#,##0.0" if key == "netdebt" else "0.00\"x\"")

    note(ws, R["lev"] + 5, "The two leverage figures are the same company. One of them is the "
                           "one the market is quoting and the other is the one you would take "
                           "to a committee.")
    return wb


def checks(s) -> list[Check]:
    qs = quarters(s)
    cur = [q for q in qs if q.fy == 0]
    pri = [q for q in qs if q.fy == -1]
    rr = run_rate(s)
    y = s.years[-1]
    net_debt = s.total_debt - y.cash

    def extracted(rowkey, periods, field, label_text, weight, gate=False):
        """Mark the extraction itself: the figures have to match the documents."""
        want = [getattr(p, field) for p in periods] + [sum(getattr(p, field) for p in periods)]

        def fn(G, _rk=rowkey, _want=want):
            got = [G.v(R[_rk], c) for c in CQ.values()]
            hits = sum(1 for a, b in zip(got, _want) if near(a, b, 0.012))
            if all(g is None for g in got):
                return False, "nothing extracted"
            return hits >= 4, f"{hits} of 5 periods match the filings"
        return Check(rowkey, label_text, weight, fn, gate=gate,
                     teaches="Extraction is the job. A model built on a figure that is not "
                             "in the document is wrong before it starts.")

    def q4_built(rowkeys):
        def fn(G):
            built = sum(1 for rk in rowkeys if G.built(R[rk], CQ["q4"]))
            return built >= 2, f"{built} of {len(rowkeys)} fourth-quarter cells are formulas"
        return fn

    def val(rowkey, col, want, tol=0.02, floor=0.5, shown="{:,.1f}"):
        """`floor` is near()'s absolute allowance, half a unit by default — right for $M,
        far too loose for a rate or a multiple, where half a unit is the whole answer."""
        def fn(G, _rk=rowkey, _c=col, _w=want):
            got = G.v(R[_rk], _c)
            told = "nothing" if got is None else shown.format(got)
            return near(got, _w, tol, floor), f"got {told}, expected {shown.format(_w)}"
        return fn

    cs = [
        extracted("c_rev", cur, "revenue", "Current year revenue, by quarter", 14, gate=True),
        extracted("c_ebitda", cur, "ebitda", "Current year reported EBITDA, by quarter", 14),
        extracted("c_adj", cur, "adjusted_ebitda",
                  "Current year adjusted EBITDA, by quarter", 8),
        extracted("p_rev", pri, "revenue", "Prior year revenue, by quarter", 6),
        extracted("p_ebitda", pri, "ebitda", "Prior year reported EBITDA, by quarter", 10),

        Check("q4_derived", "The fourth quarter is derived, not typed", 14,
              q4_built(["c_rev", "c_ebitda", "p_ebitda"]), gate=True,
              teaches="Nobody files a fourth quarter. It is the year less the nine months, "
                      "and typing a number there means it came from somewhere it should not."),

        Check("h2", "Second half, both years", 6,
              lambda G: (near(G.v(R["h2_cur"], 3), rr.h2_ebitda, 0.02)
                         and near(G.v(R["h2_pri"], 3), rr.h2_ebitda_ly, 0.02),
                         f'{G.v(R["h2_cur"], 3)} vs {round(rr.h2_ebitda, 1)}'),
              teaches="Half against half is the comparison that survives seasonality."),

        Check("h2_yoy", "Second half rate of change", 10,
              val("h2_yoy", 3, rr.h2_yoy / 100, 0.04, floor=0.005, shown="{:.1%}"),
              teaches="A percentage, like for like. This is the number the run-rate rests on."),

        Check("implied", "The run-rate, carried forward at that rate", 16,
              val("rr_implied", 3, rr.implied_run_rate, 0.03),
              teaches="Full-year adjusted EBITDA multiplied by one plus the rate of change. "
                      "Not four times the fourth quarter, which for a seasonal business is "
                      "wrong by a third in whichever direction the season runs."),

        Check("lev_rr", "Leverage on the run-rate", 12,
              val("lev_rr", 3, net_debt / rr.implied_run_rate if rr.implied_run_rate else 99.0,
                  0.04, floor=0.05, shown="{:.2f}x"),
              teaches="The same balance sheet against the earnings you would defend. The "
                      "difference between this and the quoted figure is the whole trade."),
    ]
    return cs


DRILL = Drill(key="ltm", name="LTM build and run-rate, from the filings", sheet=SHEET,
              blurb="Nothing is given. Open FIL on the terminal, read the annual report and "
                    "the three quarterly reports, and pull the figures out yourself. Derive "
                    "the fourth quarter — no company files one. Then work out what the "
                    "business is actually running at, and what that does to leverage.",
              build=build, checks=checks, unlocks="filings", minutes=45)
