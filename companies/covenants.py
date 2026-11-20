"""Covenant tests and health states.

A covenant is a promise to the lenders, such as "net leverage stays below 5.5x".
Headroom is how far the company is from breaking it: 0.20 means a 20% cushion.
Health states are not defaults. A company can be on the watchlist for years.
"""
from __future__ import annotations

from companies.company import Company


def metrics(co: Company) -> dict:
    ebitda = co.ltm_ebitda
    interest = co.ltm_interest
    debt = co.cs.total_debt() + sum(d.past_due for d in co.cs.instruments)
    net_lev = (debt - co.cash) / ebitda if ebitda > 1e-9 else 99.0
    cov = ebitda / interest if interest > 1e-9 else 99.0
    return {"ebitda": ebitda, "net_leverage": net_lev, "coverage": cov, "debt": debt}


def headroom(cov, m: dict) -> float:
    if cov.kind == "max_net_leverage":
        return (cov.threshold - m["net_leverage"]) / cov.threshold
    return (m["coverage"] - cov.threshold) / cov.threshold


def tightest_headroom(co: Company) -> float:
    m = metrics(co)
    return min(headroom(cv, m) for cv in co.covenants)


def test_covenants(co: Company, month: int, log) -> float:
    """Quarterly test. Logs breaches and cures. Returns the tightest headroom."""
    m = metrics(co)
    tightest = 1.0
    for cv in co.covenants:
        h = headroom(cv, m)
        tightest = min(tightest, h)
        if h < 0 and not cv.breached:
            cv.breached = True
            log.add(month, co.id, "covenant_breach",
                    f"{co.name} breached its {cv.kind.replace('_', ' ')} covenant "
                    f"(limit {cv.threshold:.2f}, actual {m['net_leverage'] if cv.kind == 'max_net_leverage' else m['coverage']:.2f})",
                    severity=3)
        elif h >= 0 and cv.breached:
            cv.breached = False
            log.add(month, co.id, "covenant_cured", f"{co.name} is back inside its {cv.kind.replace('_', ' ')} covenant", severity=1)
    return tightest


def classify(co: Company, tightest_headroom: float, runway_months: float, cfg: dict) -> str:
    h = cfg["health"]
    m = metrics(co)
    if (any(c.breached for c in co.covenants) or m["coverage"] < h["distress_coverage"]
            or runway_months < h["distress_liquidity_months"] or co.funding_gap
            or any(d.past_due > 1e-9 for d in co.cs.instruments)):
        return "DISTRESSED"
    if tightest_headroom < h["watchlist_headroom"] or m["coverage"] < 1.7:
        return "WATCHLIST"
    return "PERFORMING"
