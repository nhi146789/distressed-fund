"""The arithmetic behind the seven steps.

Every function here is pure: it takes numbers and returns numbers. The workbook
and the pages call these, so what you see on screen is what the tests check.
"""
from __future__ import annotations

from dataclasses import dataclass

import pandas as pd

from situations.model import Situation, YearFigures


# --------------------------------------------------------------- Step 3(a) profitability
def income_statement(years: list[YearFigures]) -> pd.DataFrame:
    rows = {
        "Revenue": [y.revenue for y in years],
        "Cost of sales": [-y.cogs for y in years],
        "Gross profit": [y.gross_profit for y in years],
        "SG&A": [-y.sga for y in years],
        "EBITDA (reported)": [y.ebitda for y in years],
        "Depreciation & amortisation": [-y.da for y in years],
        "EBIT": [y.ebit for y in years],
        "Interest expense": [-y.interest for y in years],
        "Pre-tax income": [y.pretax for y in years],
        "Tax": [-y.tax for y in years],
        "Net income": [y.net_income for y in years],
    }
    df = pd.DataFrame(rows, index=[y.label for y in years]).T
    df.index.name = "$M"
    return df


def margin_table(years: list[YearFigures]) -> pd.DataFrame:
    rows = {
        "Revenue growth": [float("nan")] + [years[i].revenue / years[i - 1].revenue - 1 for i in range(1, len(years))],
        "Gross margin": [y.gross_profit / y.revenue for y in years],
        "SG&A % of revenue": [y.sga / y.revenue for y in years],
        "EBITDA margin (reported)": [y.ebitda / y.revenue for y in years],
        "EBITDA margin (adjusted)": [y.adjusted_ebitda / y.revenue for y in years],
    }
    df = pd.DataFrame(rows, index=[y.label for y in years]).T
    df.index.name = ""
    return df


def addback_bridge(y: YearFigures, allowed: dict[str, bool] | None = None) -> pd.DataFrame:
    """Management's bridge from reported to adjusted EBITDA.

    `allowed` lets the analyst accept or reject each add-back. The 'house view'
    column is the legitimacy weight baked into the case.
    """
    rows = [{"Item": "EBITDA as reported", "Amount $M": y.ebitda, "House view $M": y.ebitda, "Accepted": True}]
    for label, amt, legit in y.addbacks:
        acc = True if allowed is None else bool(allowed.get(label, True))
        rows.append({"Item": label, "Amount $M": amt, "House view $M": amt * legit, "Accepted": acc})
    df = pd.DataFrame(rows)
    return df


def adjusted_ebitda(y: YearFigures, allowed: dict[str, bool] | None = None) -> float:
    if allowed is None:
        return y.adjusted_ebitda
    return y.ebitda + sum(a for lbl, a, _ in y.addbacks if allowed.get(lbl, True))


# --------------------------------------------------------------- Step 3(b) cash flow and liquidity
def fcf_build(y: YearFigures) -> pd.DataFrame:
    rows = {
        "EBITDA (reported)": y.ebitda,
        "Less: cash interest": -y.interest,
        "Less: tax": -y.tax,
        "Less: capital expenditure": -y.capex,
        "Less: increase in working capital": -y.delta_nwc,
        "Free cash flow": y.ebitda - y.interest - y.tax - y.capex - y.delta_nwc,
    }
    return pd.DataFrame({"$M": rows.values()}, index=list(rows))


def liquidity_table(s: Situation) -> pd.DataFrame:
    y = s.ltm
    avail = max(0.0, s.abl_commitment - s.abl_drawn)
    burn = -min(0.0, y.fcf) / 4
    rows = {
        "Cash": y.cash,
        "Undrawn revolver": avail,
        "Total liquidity": y.cash + avail,
        "Quarterly free cash burn": -burn if burn else 0.0,
        "Quarters of runway": (y.cash + avail) / burn if burn > 0 else float("inf"),
    }
    return pd.DataFrame({"$M / quarters": rows.values()}, index=list(rows))


def maturity_ladder(s: Situation) -> pd.DataFrame:
    rows = [{"Instrument": "ABL revolver", "Amount $M": s.abl_drawn, "Matures": "Revolving",
             "Months": 0}] if s.abl_drawn else []
    for t in s.tranches:
        rows.append({"Instrument": t.name, "Amount $M": t.amount, "Matures": t.maturity,
                     "Months": t.months_to_maturity})
    return pd.DataFrame(rows).sort_values("Months")


# --------------------------------------------------------------- Step 3(c) capital structure
def capital_structure(s: Situation, ebitda: float | None = None, capitalise_leases: bool = False,
                      lease_multiple: float = 8.0, include_factoring: bool = False,
                      book=None) -> pd.DataFrame:
    """Gatto's capital structure table: cumulative leverage through each tranche.

    Pass the book and each tranche is priced at its marked mid, the price the order
    ticket fills at. Without it the authored anchor is used. CAP once called this without
    the book, so its top table printed the anchor directly above an analytics table that
    printed the mark: two prices for one tranche on one screen.
    """
    def px(t):
        if book is None:
            return t.mid
        lo, hi = book.quote(s, t.id)
        return (lo + hi) / 2

    e = ebitda if ebitda is not None else s.ltm.adjusted_ebitda
    y = s.ltm
    eff_e = e + (y.rent if capitalise_leases else 0.0)
    rows, cum = [], 0.0
    if s.abl_drawn:
        cum += s.abl_drawn
        rows.append({"Tranche": "ABL revolver", "Amount $M": s.abl_drawn, "Cumulative $M": cum,
                     "Price": 100.0, "Market value $M": s.abl_drawn,
                     "Leverage through": cum / eff_e if eff_e > 0 else 99.0})
    for t in s.tranches:
        cum += t.amount
        rows.append({"Tranche": t.name, "Amount $M": t.amount, "Cumulative $M": cum,
                     "Price": px(t), "Market value $M": t.amount * px(t) / 100,
                     "Leverage through": cum / eff_e if eff_e > 0 else 99.0})
    if capitalise_leases and y.rent:
        cum += lease_multiple * y.rent
        rows.append({"Tranche": f"Capitalised leases ({lease_multiple:.0f}x rent)", "Amount $M": lease_multiple * y.rent,
                     "Cumulative $M": cum, "Price": 100.0, "Market value $M": lease_multiple * y.rent,
                     "Leverage through": cum / eff_e if eff_e > 0 else 99.0})
    if include_factoring and y.factoring:
        cum += y.factoring
        rows.append({"Tranche": "Receivables factoring (off balance sheet)", "Amount $M": y.factoring,
                     "Cumulative $M": cum, "Price": 100.0, "Market value $M": y.factoring,
                     "Leverage through": cum / eff_e if eff_e > 0 else 99.0})
    rows.append({"Tranche": "Less: cash", "Amount $M": -y.cash, "Cumulative $M": cum - y.cash, "Price": 100.0,
                 "Market value $M": -y.cash, "Leverage through": (cum - y.cash) / eff_e if eff_e > 0 else 99.0})
    return pd.DataFrame(rows)


def credit_ratios(s: Situation, ebitda: float | None = None) -> dict[str, float]:
    e = ebitda if ebitda is not None else s.ltm.adjusted_ebitda
    y = s.ltm
    secured = s.abl_drawn + sum(t.amount for t in s.tranches if t.secured)
    return {
        "Gross leverage": (s.total_debt + s.abl_drawn) / e if e > 0 else 99.0,
        "Net leverage": (s.total_debt + s.abl_drawn - y.cash) / e if e > 0 else 99.0,
        "Secured leverage": secured / e if e > 0 else 99.0,
        "Lease-adjusted leverage": ((s.total_debt + s.abl_drawn - y.cash + 8 * y.rent) / (e + y.rent)
                                    if (e + y.rent) > 0 else 99.0),
        "Interest coverage": e / y.interest if y.interest else 99.0,
        "EBITDA less capex / interest": (e - y.capex) / y.interest if y.interest else 99.0,
        "FCF / debt": y.fcf / s.total_debt if s.total_debt else 0.0,
    }


# --------------------------------------------------------------- Step 4 forecasting
@dataclass
class ForecastAssumptions:
    years: int = 3
    revenue_growth: float = 0.0
    margin_change: float = 0.0        # change in EBITDA margin per year, percentage points as a decimal
    capex_pct: float = 0.03
    nwc_pct_of_change: float = 0.15   # working capital as a share of the revenue change
    tax_rate: float = 0.25


def forecast(s: Situation, a: ForecastAssumptions, ebitda: float | None = None) -> pd.DataFrame:
    y = s.ltm
    e0 = ebitda if ebitda is not None else y.adjusted_ebitda
    margin = e0 / y.revenue if y.revenue else 0.0
    rev, m = y.revenue, margin
    rows = []
    debt = s.total_debt + s.abl_drawn
    cash = y.cash
    for i in range(1, a.years + 1):
        prev_rev = rev
        rev = rev * (1 + a.revenue_growth)
        m = max(0.0, m + a.margin_change)
        ebit_da = rev * m
        interest = debt * (sum(t.amount * t.cash_coupon for t in s.tranches) / s.total_debt if s.total_debt else 0.08)
        tax = max(0.0, (ebit_da - y.da - interest)) * a.tax_rate
        capex = rev * a.capex_pct
        dnwc = (rev - prev_rev) * a.nwc_pct_of_change
        fcf = ebit_da - interest - tax - capex - dnwc
        cash += fcf
        rows.append({"Year": f"Y{i}", "Revenue": rev, "EBITDA": ebit_da, "Margin": m, "Interest": interest,
                     "Tax": tax, "Capex": capex, "Δ working capital": dnwc, "Free cash flow": fcf,
                     "Cash": cash, "Net debt": debt - cash,
                     "Net leverage": (debt - cash) / ebit_da if ebit_da > 0 else 99.0,
                     "Coverage": ebit_da / interest if interest else 99.0})
    return pd.DataFrame(rows)


# --------------------------------------------------------------- Step 5 valuation
def is_precedent(comp) -> bool:
    """Whether a comparable is a transaction rather than a trading multiple.

    Every case in the library names its precedents "Precedent: ...", authored and
    generated alike, which makes the name the reliable signal and the position an
    unreliable one.
    """
    return comp.name.lower().startswith("precedent")


def football_field(s: Situation, ebitda: float | None = None, book=None,
                   exclude: set[str] | None = None) -> pd.DataFrame:
    """Each valuation technique as a low-high range, Gatto's Figure 11.19.

    `ebitda` is the number the field is run on. It defaults to management's adjusted
    figure, which is what the market quotes, but the whole of Step 3(a) is about arriving
    at a different one — so the screen passes the player's own call when there is one.

    `exclude` drops comps by name. A comp set is a judgement, not a list, and a company
    with net cash and twice the scale does not belong in it however neatly it sorts.
    """
    e = ebitda if ebitda is not None else s.ltm.adjusted_ebitda
    skip = exclude or set()
    # Split on what the comp is, not where it happens to sit in the list. The positional
    # split (first three trading, the rest precedent) put a trading comp into Calderon's
    # precedent range and a precedent into the trading range on three other names — so
    # four of the six authored cases drew a "precedent transactions" bar that was partly
    # not precedents.
    live = [c for c in s.comps if c.ev_ebitda > 0 and c.name not in skip]
    trading = [c.ev_ebitda for c in live if not is_precedent(c)]
    precedent = [c.ev_ebitda for c in live if is_precedent(c)]
    liq_lo = sum(a[1] for a in s.asset_values)
    liq_hi = sum(a[2] for a in s.asset_values)
    rows = []
    if trading:
        rows.append({"Method": "Comparable companies", "Low $M": min(trading) * e, "High $M": max(trading) * e,
                     "Basis": f"{min(trading):.1f}x – {max(trading):.1f}x EBITDA"})
    if precedent:
        rows.append({"Method": "Precedent transactions", "Low $M": min(precedent) * e, "High $M": max(precedent) * e,
                     "Basis": f"{min(precedent):.1f}x – {max(precedent):.1f}x EBITDA"})
    rows.append({"Method": "Liquidation / asset value", "Low $M": liq_lo, "High $M": liq_hi,
                 "Basis": "Sum of asset appraisals"})
    mi = market_implied_ev(s, book)
    rows.append({"Method": "Market implied (current prices)", "Low $M": mi,
                 "High $M": mi, "Basis": "What the debt is pricing in today"})
    return pd.DataFrame(rows)


def market_implied_ev(s: Situation, book=None) -> float:
    """What enterprise value the current quotes imply, treating debt at market.

    Pass the book and the quotes are marked to the credit cycle, which is what the order
    ticket would actually fill at. Without it the authored anchor prices are used, which
    is the behaviour that existed before there was a cycle to mark to.
    """
    def mid(tranche_id, bid, ask):
        if book is None:
            return (bid + ask) / 2
        lo, hi = book.mark(s, bid, ask, equity=(tranche_id == "EQUITY"))
        return (lo + hi) / 2

    v = s.abl_drawn + sum(t.amount * mid(t.id, t.bid, t.ask) / 100 for t in s.tranches)
    v += s.equity.shares * mid("EQUITY", s.equity.bid, s.equity.ask)
    return v


def build_claims(s: Situation, include_dip: float = 0.0):
    """Claims in priority order for the waterfall, from a situation."""
    from credit.recovery import Claim
    claims = []
    if s.abl_drawn:
        claims.append(Claim("ABL revolver", 1, s.abl_drawn, True))
    for t in s.tranches:
        if "DIP" in t.name:
            continue
        claims.append(Claim(t.name, t.rank, t.amount, t.secured, subordinated=(t.rank >= 6)))
    if s.trade_claims:
        claims.append(Claim("Trade and other unsecured", 5, s.trade_claims, False))
    return claims


def recovery_at(s: Situation, ev: float, admin_pct: float = 0.05, dip: float = 0.0) -> pd.DataFrame:
    from credit.recovery import waterfall
    dip_in_stack = sum(t.amount for t in s.tranches if "DIP" in t.name)
    return waterfall(ev, max(s.ltm.cash, 0.0), build_claims(s),
                     admin_costs=admin_pct * ev + dip + dip_in_stack)


def breakeven_ev(s: Situation, tranche_id: str, admin_pct: float = 0.05, dip: float = 0.0) -> float:
    """The enterprise value at which this tranche is just paid in full."""
    lo, hi = 0.0, 40000.0
    for _ in range(60):
        mid = (lo + hi) / 2
        wf = recovery_at(s, mid, admin_pct, dip).set_index("claim")
        name = s.tranche(tranche_id).name
        rec = wf.loc[name, "recovery_pct"] if name in wf.index else 0.0
        if rec >= 99.95:
            hi = mid
        else:
            lo = mid
    return hi
