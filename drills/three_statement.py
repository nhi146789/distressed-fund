"""Drill three: reported to adjusted EBITDA, the cash flow build, and a balance sheet
that balances.

The foundation the other two sit on. The interesting part is not the arithmetic but the
add-back bridge: management hands you an adjusted figure and some of it is real. You have
to decide how much, and then defend the number you used everywhere else.
"""
from __future__ import annotations

from openpyxl import Workbook

from drills.core import Check, Drill, blank, given, label, layout, near, note, title

SHEET = "Three statement"
C = 3
R = {"is": 4, "revenue": 5, "cogs": 6, "gross": 7, "sga": 8, "ebitda": 9, "da": 10,
     "ebit": 11, "interest": 12, "pretax": 13, "tax": 14, "ni": 15,
     "bridge": 18, "rep": 19, "first_add": 20}


def build(s) -> Workbook:
    wb = Workbook()
    ws = wb.active
    ws.title = SHEET
    layout(ws, {1: 44, 2: 2, 3: 14, 4: 12})
    y = s.years[-1]
    adds = list(y.addbacks)
    n = len(adds)
    r_adj = R["first_add"] + n
    r_cf, r_ni2, r_da2, r_nwc, r_cfo, r_capex, r_fcf = (r_adj + 3, r_adj + 4, r_adj + 5,
                                                        r_adj + 6, r_adj + 7, r_adj + 8,
                                                        r_adj + 9)
    r_bs = r_fcf + 2
    r_cashb, r_ar, r_inv, r_ppe, r_int, r_assets = (r_bs + 1, r_bs + 2, r_bs + 3, r_bs + 4,
                                                    r_bs + 5, r_bs + 6)
    r_ap, r_debt, r_lease, r_liab, r_eq, r_check = (r_assets + 2, r_assets + 3, r_assets + 4,
                                                    r_assets + 5, r_assets + 6, r_assets + 8)

    title(ws, 1, f"{s.name.upper()} — {y.label} FINANCIALS", 4)
    note(ws, 2, "All figures $M. Blue is given, yellow is yours. Build with formulas.")

    title(ws, R["is"], "INCOME STATEMENT", 4)
    for key, text, val in [("revenue", "Revenue", y.revenue), ("cogs", "Cost of sales", -y.cogs),
                           ("gross", "Gross profit", None), ("sga", "SG&A", -y.sga),
                           ("ebitda", "EBITDA", None), ("da", "Depreciation and amortisation", -y.da),
                           ("ebit", "EBIT", None), ("interest", "Interest", -y.interest),
                           ("pretax", "Profit before tax", None),
                           ("tax", "Tax", -y.tax), ("ni", "Net income", None)]:
        label(ws, R[key], text, bold=key in ("gross", "ebitda", "ebit", "ni"))
        if val is None:
            blank(ws, R[key], C, "#,##0.0")
        else:
            given(ws, R[key], C, round(float(val), 1), "#,##0.0")

    title(ws, R["bridge"], "ADD-BACK BRIDGE", 4)
    label(ws, R["rep"], "Reported EBITDA")
    blank(ws, R["rep"], C, "#,##0.0")
    ws.cell(row=R["bridge"], column=4, value="TAKE IT?")
    for i, (name, size, _legit) in enumerate(adds):
        r = R["first_add"] + i
        label(ws, r, name, 1)
        given(ws, r, C, float(size), "#,##0.0")
        blank(ws, r, 4, "0%")
    label(ws, r_adj, "Your defensible EBITDA", bold=True)
    blank(ws, r_adj, C, "#,##0.0")
    note(ws, r_adj + 1, "Management reports every one of these as an add-back. Put the share "
                        "of each you would actually take in the right-hand column, then build "
                        "the EBITDA you would defend in a memo.")

    title(ws, r_cf, "CASH FLOW", 4)
    for r, text, val in [(r_ni2, "Net income", None),
                         (r_da2, "Add back depreciation and amortisation", None),
                         # A cash flow statement lists cash effects and you sum the
                         # column, which is how the company's own 10-K prints this line:
                         # a working capital build is negative. The grader adds this cell,
                         # so giving it as a positive build asked for a cash flow $58M
                         # above the one in the filing.
                         (r_nwc, "Changes in operating assets and liabilities",
                          round(float(-y.delta_nwc), 1)),
                         (r_cfo, "Cash from operations", None),
                         (r_capex, "Capex", round(float(-y.capex), 1)),
                         (r_fcf, "Free cash flow", None)]:
        label(ws, r, text, bold=r in (r_cfo, r_fcf))
        if val is None:
            blank(ws, r, C, "#,##0.0")
        else:
            given(ws, r, C, val, "#,##0.0")

    title(ws, r_bs, "BALANCE SHEET", 4)
    for r, text, val in [(r_cashb, "Cash", round(float(y.cash), 1)),
                         (r_ar, "Receivables", round(float(y.receivables), 1)),
                         (r_inv, "Inventory", round(float(y.inventory), 1)),
                         (r_ppe, "Property, plant and equipment", round(float(y.ppe), 1)),
                         (r_int, "Intangibles and goodwill", round(float(y.intangibles), 1)),
                         (r_assets, "Total assets", None),
                         (r_ap, "Payables", round(float(y.payables), 1)),
                         (r_debt, "Debt", round(float(s.total_debt + s.abl_drawn), 1)),
                         (r_lease, "Lease liabilities", round(float(y.lease_liability), 1)),
                         (r_liab, "Total liabilities", None),
                         (r_eq, "Equity (the balancing figure)", None)]:
        label(ws, r, text, bold=r in (r_assets, r_liab, r_eq))
        if val is None:
            blank(ws, r, C, "#,##0.0")
        else:
            given(ws, r, C, val, "#,##0.0")
    label(ws, r_check, "Check: assets less liabilities less equity", bold=True)
    blank(ws, r_check, C, "#,##0.0")
    note(ws, r_check + 1, "That check cell is the one a reviewer looks at first. It is zero "
                          "or the model is wrong.")

    wb._rows = dict(adj=r_adj, ni2=r_ni2, da2=r_da2, nwc=r_nwc, cfo=r_cfo, capex=r_capex,
                    fcf=r_fcf, assets=r_assets, liab=r_liab, eq=r_eq, check=r_check,
                    cash=r_cashb, first_add=R["first_add"], n_adds=n)
    return wb


def _rows(s):
    n = len(s.years[-1].addbacks)
    r_adj = R["first_add"] + n
    return dict(n=n, adj=r_adj, ni2=r_adj + 4, da2=r_adj + 5, nwc=r_adj + 6, cfo=r_adj + 7,
                capex=r_adj + 8, fcf=r_adj + 9, assets=r_adj + 17, liab=r_adj + 22,
                eq=r_adj + 23, check=r_adj + 25)


def checks(s) -> list[Check]:
    y = s.years[-1]
    L = _rows(s)

    def chain(g):
        steps = [("gross", "revenue", "cogs"), ("ebitda", "gross", "sga"),
                 ("ebit", "ebitda", "da"), ("pretax", "ebit", "interest"),
                 ("ni", "pretax", "tax")]
        bad = []
        for out, a, b in steps:
            v, va, vb = g.v(R[out], C), g.v(R[a], C), g.v(R[b], C)
            if v is None:
                bad.append(out); continue
            if not near(v, (va or 0) + (vb or 0), 0.005, 0.2):
                bad.append(out)
        return (not bad, "the income statement chains" if not bad
                else "breaks at " + ", ".join(bad))

    def reported(g):
        v = g.v(R["rep"], C)
        return (near(v, y.ebitda, 0.01, 0.5) if v is not None else False,
                "reported EBITDA carried through" if v is not None and near(v, y.ebitda, 0.01, 0.5)
                else f"expected {y.ebitda:,.1f}")

    def bridge(g):
        """Your EBITDA is reported plus the share of each add-back you said you would take."""
        rep = g.v(R["rep"], C)
        adj = g.v(L["adj"], C)
        if rep is None or adj is None:
            return False, "the bridge is empty"
        taken = 0.0
        for i, (_n, size, _l) in enumerate(y.addbacks):
            share = g.v(R["first_add"] + i, 4)
            if share is None:
                return False, "no view taken on every add-back"
            taken += float(size) * float(share)
        return near(adj, rep + taken, 0.01, 0.5), (
            "your EBITDA ties to the shares you took" if near(adj, rep + taken, 0.01, 0.5)
            else f"expected {rep + taken:,.1f} from the shares entered")

    def judgement(g):
        """Not whether you matched a number, but whether you took the obviously soft ones.

        Run-rate savings that have never appeared in reported earnings are the classic,
        and taking them in full is the mistake the drill exists to catch.
        """
        soft, hard = [], []
        for i, (name, _size, legit) in enumerate(y.addbacks):
            share = g.v(R["first_add"] + i, 4)
            if share is None:
                return False, "no view taken on every add-back"
            if legit <= 0.35 and share > 0.5:
                soft.append(name)
            if legit >= 0.75 and share < 0.3:
                hard.append(name)
        if soft:
            return False, "took most of " + "; ".join(soft[:2]) + " — these rarely arrive"
        if hard:
            return False, "wrote off " + "; ".join(hard[:2]) + " — these are genuinely one-off"
        return True, "the soft add-backs were discounted and the real ones taken"

    def band(g):
        """Inside the honest band the engine computes for this case."""
        from analysis.scorecard import ebitda_band
        adj = g.v(L["adj"], C)
        if adj is None:
            return False, "no EBITDA built"
        lo, hi = ebitda_band(s.id)
        return (lo <= adj <= hi, f"{adj:,.1f} is defensible" if lo <= adj <= hi
                else f"{adj:,.1f} is outside {lo:,.0f}–{hi:,.0f}, the band you could defend")

    def cashflow(g):
        ni, ni2 = g.v(R["ni"], C), g.v(L["ni2"], C)
        da2, nwc = g.v(L["da2"], C), g.v(L["nwc"], C)
        cfo, capex, fcf = g.v(L["cfo"], C), g.v(L["capex"], C), g.v(L["fcf"], C)
        if None in (ni2, da2, cfo, fcf):
            return False, "the cash flow is not built"
        bad = []
        if ni is not None and not near(ni2, ni, 0.005, 0.2):
            bad.append("net income does not carry from the income statement")
        if not near(da2, abs(y.da), 0.01, 0.5):
            bad.append("depreciation is not added back")
        if not near(cfo, ni2 + da2 + (nwc or 0), 0.01, 0.5):
            bad.append("cash from operations does not add up")
        if capex is not None and not near(fcf, cfo + capex, 0.01, 0.5):
            bad.append("free cash flow does not tie")
        return (not bad, "the cash flow ties" if not bad else bad[0])

    def balances(g):
        chk = g.v(L["check"], C)
        a, li, eq = g.v(L["assets"], C), g.v(L["liab"], C), g.v(L["eq"], C)
        if chk is None:
            return False, "the check cell is empty"
        if abs(chk) > 0.5:
            return False, f"off by {chk:,.1f}"
        if None not in (a, li, eq) and not near(a, li + eq, 0.005, 0.5):
            return False, "the check cell says zero but the statement does not balance"
        return True, "it balances"

    def formulas(g):
        cells = [(R[k], C) for k in ("gross", "ebitda", "ebit", "pretax", "ni", "rep")]
        cells += [(L[k], C) for k in ("adj", "ni2", "da2", "cfo", "fcf", "assets", "liab",
                                      "eq", "check")]
        hit = sum(1 for r, c in cells if g.built(r, c))
        return (hit / len(cells) >= 0.85,
                f"{hit} of {len(cells)} build cells hold formulas")

    return [
        Check("chain", "The income statement chains", 12, chain),
        Check("rep", "Reported EBITDA is carried, not invented", 6, reported),
        Check("bridge", "The bridge ties to the shares you took", 12, bridge,
              "Whatever view you take, the arithmetic has to follow it."),
        Check("judge", "The soft add-backs were discounted", 18, judgement,
              "Run-rate savings that have never shown up in reported earnings, and "
              "perpetual transformation costs, are not one-off. Taking them in full is "
              "how you end up underwriting management's number instead of your own."),
        Check("band", "Your EBITDA is defensible", 14, band,
              "There is a band you could argue for in front of a committee. Outside it "
              "you are either taking management's word or being contrarian for its own sake."),
        Check("cf", "The cash flow ties", 16, cashflow,
              "Net income, add back non-cash, move working capital, then capex."),
        Check("bal", "The balance sheet balances", 14, balances,
              "The check cell is the first thing a reviewer looks at. Zero or the model "
              "is wrong."),
        Check("built", "It was built, not typed", 18, formulas,
              "The formulas are the model.", gate=True),
    ]


DRILL = Drill(
    key="fin", name="Three statement and the add-back bridge", sheet=SHEET,
    blurb="Chain the income statement, take a view on every add-back management reports, "
          "build the cash flow, and make the balance sheet balance. The judgement is in "
          "the bridge: decide how much of each add-back you would actually defend.",
    build=build, checks=checks, unlocks="filings", minutes=30)
