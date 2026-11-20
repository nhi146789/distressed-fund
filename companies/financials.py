"""One month of life for one company.

The cash flow follows the spec:
    FCF = EBITDA - cash interest - taxes - capex - change in NWC - amortization
and the balance sheet is kept in balance with real double-entry movements:
    cash, NWC, PP&E  (assets)   |   debt  (liabilities)   |   equity += net income
The check `recon_error` must stay at zero every month. The tests enforce it.
"""
from __future__ import annotations

import numpy as np

from companies.company import Company
from companies.covenants import classify, metrics, test_covenants, tightest_headroom


def step_company(co: Company, month: int, macro: dict, cfg: dict, rng: np.random.Generator, log) -> tuple[dict, list[dict]]:
    base = macro["base_rate"]
    cycle = macro["cycle"]
    sector_shock = macro[f"sector_{co.sector}"]
    cs = co.cs

    assets_before = co.cash + co.ppe + co.nwc + co.other_assets
    liab_before = cs.total_debt() + sum(d.past_due for d in cs.instruments)
    equity_before = co.equity

    # 1. Revenue and margin
    g = (co.mu + co.cycle_beta * cycle + co.sector_beta * sector_shock) / 12 + 0.006 * rng.standard_normal()
    prev_rev = co.revenue_m
    co.revenue_m = prev_rev * (1 + g)
    co.target_margin *= (1 + co.margin_drift / 12)
    co.margin = float(np.clip(co.margin + 0.04 * (co.target_margin - co.margin) + 0.25 * (g - co.mu / 12)
                              + 0.002 * rng.standard_normal(), 0.02, 0.55))
    ebitda = co.revenue_m * co.margin

    # 2. Interest. PIK interest grows the principal instead of paying cash.
    cash_int = pik_int = 0.0
    for d in cs.instruments:
        i = (d.balance + d.past_due) * d.coupon(base) / 12
        if d.pik and d.balance > 0:
            d.balance += i
            pik_int += i
        else:
            cash_int += i
    total_int = cash_int + pik_int

    # 3. Depreciation, tax, capex, working capital, scheduled amortization
    da = co.ppe * co.da_rate / 12
    tax = cfg["tax_rate"] * max(0.0, ebitda - da - total_int)
    capex = co.capex_pct * co.revenue_m
    d_nwc = co.nwc_pct * 12 * (co.revenue_m - prev_rev)
    amort = 0.0
    for d in cs.instruments:
        if d.amort_pct and d.balance > 0:
            a = min(d.balance, d.original * d.amort_pct / 12)
            d.balance -= a
            amort += a

    fcf = ebitda - cash_int - tax - capex - d_nwc - amort
    co.cash += fcf
    net_income = ebitda - da - total_int - tax
    co.equity += net_income
    co.ppe += capex - da
    co.nwc += d_nwc

    # 4. Maturities: refinance if the market and the company allow it, otherwise pay what cash allows
    events = []
    for d in cs.instruments:
        if d.maturity_month != month or (d.balance + d.past_due) <= 1e-9:
            continue
        m = metrics(co)
        # Lenders refinance companies with decent coverage and manageable leverage. A storm makes them pickier.
        storm_ok = cycle > -0.09 or m["net_leverage"] < 4.0
        can_refi = (co.state != "DISTRESSED" and m["coverage"] >= 1.5 and m["net_leverage"] < 7.0 and storm_ok) \
            or (d.kind == "revolver" and co.state == "PERFORMING")
        due = d.balance + d.past_due
        if can_refi:
            d.maturity_month = month + 60
            d.spread += 0.005
            log.add(month, co.id, "refinanced", f"{co.name} refinanced its {d.label} ({due:.0f}M) for 5 more years at a higher spread", severity=1)
        else:
            paid = min(due, max(0.0, co.cash))
            co.cash -= paid
            d.balance = 0.0
            d.past_due = due - paid
            if d.past_due > 0.5:
                log.add(month, co.id, "maturity_shortfall",
                        f"{co.name} could not repay {d.label}: {d.past_due:.0f}M of {due:.0f}M is past due", severity=4)
            else:
                log.add(month, co.id, "repaid", f"{co.name} repaid its {d.label} from cash", severity=1)

    # 5. Liquidity management: draw the revolver to hold minimum cash, repay when cash is plentiful
    min_cash = cfg["min_cash_pct_revenue"] * co.ltm_revenue
    rcf = cs.revolver
    if rcf and co.cash < min_cash:
        draw = min(min_cash - co.cash, cs.revolver_availability())
        if draw > 1e-9:
            rcf.balance += draw
            co.cash += draw
            log.add(month, co.id, "revolver_draw", f"{co.name} drew {draw:.1f}M on its revolver", severity=2)
    elif rcf and rcf.balance > 0 and co.cash > cfg["revolver_repay_cash_multiple"] * min_cash:
        rep = min(rcf.balance, co.cash - cfg["revolver_repay_cash_multiple"] * min_cash)
        rcf.balance -= rep
        co.cash -= rep
    # Healthy companies distribute excess cash to shareholders instead of hoarding it
    dividend = 0.0
    if co.state == "PERFORMING" and (not rcf or rcf.balance <= 1e-9) and co.cash > 4 * min_cash:
        dividend = 0.5 * (co.cash - 4 * min_cash)
        co.cash -= dividend
        co.equity -= dividend
    gap_before = co.funding_gap
    co.funding_gap = co.cash < -1e-6
    if co.funding_gap and not gap_before:
        log.add(month, co.id, "funding_gap", f"{co.name} cannot fund its obligations: cash is {co.cash:.1f}M and the revolver is full", severity=4)

    # 6. Update histories (so LTM numbers are correct)
    co.h_ebitda.append(ebitda)
    co.h_revenue.append(co.revenue_m)
    co.h_interest.append(total_int)

    # 7. Reconcile the balance sheet
    assets = co.cash + co.ppe + co.nwc + co.other_assets
    liab = cs.total_debt() + sum(d.past_due for d in cs.instruments)
    recon_error = (assets - liab - co.equity)

    # 8. Covenants (quarterly) and health state
    tightest = test_covenants(co, month, log) if month % 3 == 0 else tightest_headroom(co)
    liquidity = co.cash + cs.revolver_availability()
    runway = liquidity / max(-fcf, 1e-9) if fcf < 0 else 99.0
    runway = min(99.0, runway)
    new_state = classify(co, tightest, runway, cfg)
    if new_state != co.state:
        sev = {"PERFORMING": 1, "WATCHLIST": 2, "DISTRESSED": 3}[new_state]
        log.add(month, co.id, "state_change", f"{co.name} moved from {co.state} to {new_state}", severity=sev)
        co.state = new_state

    mt = metrics(co)
    ev = mt["ebitda"] * co.ev_multiple * float(np.exp(0.8 * cycle))
    row = {"month": month, "company_id": co.id, "revenue": co.revenue_m, "ebitda": ebitda, "margin": co.margin,
           "interest": total_int, "cash_interest": cash_int, "pik_interest": pik_int, "tax": tax, "capex": capex,
           "d_nwc": d_nwc, "amort": amort, "dividend": dividend, "fcf": fcf, "net_income": net_income, "cash": co.cash,
           "debt": mt["debt"], "equity": co.equity, "ltm_ebitda": mt["ebitda"], "net_leverage": mt["net_leverage"],
           "coverage": mt["coverage"], "liquidity": liquidity, "runway_months": runway, "headroom": tightest,
           "ev": ev, "state": co.state, "recon_error": recon_error,
           "assets": assets, "liabilities": liab}
    debt_rows = [{"month": month, "company_id": co.id, "instrument_id": d.id, "label": d.label, "rank": d.rank,
                  "balance": d.balance, "past_due": d.past_due, "coupon": d.coupon(base)} for d in cs.instruments]
    return row, debt_rows
