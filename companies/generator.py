"""Builds the company universe: operating profile, balance sheet, debt stack and covenants.

Everything is drawn from the company's own random stream, so company #17 is always the
same company for a given seed, no matter how many others are generated.
"""
from __future__ import annotations

from collections import deque

import numpy as np

from companies.company import Company, Covenant
from core.random_state import child_rng
from credit.instruments import CapitalStructure, Debt
from economy.macro_model import SECTORS

PREFIXES = ["Atlas", "Meridian", "Harbor", "Ironwood", "Summit", "Cobalt", "Redwood", "Beacon", "Falcon", "Granite",
            "Juniper", "Keystone", "Lakeshore", "Northgate", "Orion", "Pinnacle", "Quarry", "Ridgeway", "Sterling",
            "Tidewater", "Union", "Vantage", "Westfield", "Yardley", "Zenith", "Argent", "Bellwether", "Copperline",
            "Driftwood", "Evergreen", "Foxhall", "Greystone", "Halcyon", "Ivory", "Kestrel", "Lumen", "Marlowe",
            "Nautilus", "Oakmont", "Prairie"]

# Per-archetype settings. leverage = total debt / EBITDA at the start of the simulation.
ARCH = {
    "healthy":            dict(lev=(2.5, 4.0), mu_shift=0.01,  drift=0.0,   headroom=(0.30, 0.45), cash_pct=(0.06, 0.10), rev_draw=(0.00, 0.20), maturity=(30, 90),  m_adj=1.0),
    "cyclical":           dict(lev=(3.5, 5.0), mu_shift=0.00,  drift=0.0,   headroom=(0.20, 0.30), cash_pct=(0.04, 0.07), rev_draw=(0.10, 0.35), maturity=(30, 84),  m_adj=1.0, cyc=1.6),
    "highly_levered":     dict(lev=(6.0, 8.0), mu_shift=0.00,  drift=0.0,   headroom=(0.12, 0.22), cash_pct=(0.03, 0.05), rev_draw=(0.20, 0.50), maturity=(36, 84),  m_adj=0.85),
    "declining_ebitda":   dict(lev=(4.5, 6.0), mu_shift=-0.07, drift=-0.04, headroom=(0.15, 0.25), cash_pct=(0.03, 0.06), rev_draw=(0.20, 0.45), maturity=(30, 84),  m_adj=0.80),
    "maturity_wall":      dict(lev=(5.0, 6.5), mu_shift=-0.01, drift=0.0,   headroom=(0.15, 0.25), cash_pct=(0.03, 0.05), rev_draw=(0.20, 0.40), maturity=(9, 20),   m_adj=0.85),
    "covenant_pressure":  dict(lev=(5.0, 6.0), mu_shift=-0.02, drift=-0.01, headroom=(0.04, 0.09), cash_pct=(0.03, 0.05), rev_draw=(0.25, 0.50), maturity=(30, 84),  m_adj=0.85),
    "liquidity_problems": dict(lev=(5.0, 7.0), mu_shift=-0.03, drift=-0.02, headroom=(0.10, 0.18), cash_pct=(0.01, 0.025), rev_draw=(0.75, 0.95), maturity=(24, 72), m_adj=0.80),
}


def _pick_archetypes(n: int, mix: dict, rng: np.random.Generator) -> list[str]:
    keys = list(mix)
    probs = np.array([mix[k] for k in keys], dtype=float)
    probs = probs / probs.sum()
    return [keys[i] for i in rng.choice(len(keys), size=n, p=probs)]


def build_company(idx: int, archetype: str, seed: int, cfg: dict, base_rate: float) -> Company:
    rng = child_rng(seed, idx)
    a = ARCH[archetype]
    sector = list(SECTORS.values())[int(rng.integers(len(SECTORS)))]
    name = f"{PREFIXES[int(rng.integers(len(PREFIXES)))]} {sector.names[int(rng.integers(len(sector.names)))]}"
    cid = f"C{idx:03d}"
    name = f"{name}"

    annual_rev = float(np.clip(rng.lognormal(np.log(450), 0.55), 90, 2500))
    margin = float(rng.uniform(*sector.margin)) * (0.88 if archetype in ("declining_ebitda", "liquidity_problems") else 1.0)
    ebitda = annual_rev * margin
    mu = sector.growth + a["mu_shift"] + float(rng.normal(0, 0.01))
    cyc_beta = sector.cycle_beta * a.get("cyc", 1.0)
    ev_mult = float(rng.uniform(*sector.ev_multiple)) * a["m_adj"]

    # Capital structure
    lev = float(rng.uniform(*a["lev"]))
    total_debt = ebitda * lev
    revolver_commit = max(15.0, 0.55 * ebitda + 0.04 * annual_rev)
    rev_draw = float(rng.uniform(*a["rev_draw"]))
    revolver_bal = min(revolver_commit * rev_draw, total_debt * 0.5)
    funded = max(0.0, total_debt - revolver_bal)

    has_sec_notes = rng.random() < 0.5
    has_sub = rng.random() < 0.45
    w = {"term_loan": rng.uniform(0.38, 0.52),
         "secured_notes": rng.uniform(0.10, 0.22) if has_sec_notes else 0.0,
         "unsecured_notes": rng.uniform(0.22, 0.34),
         "sub_notes": rng.uniform(0.08, 0.16) if has_sub else 0.0}
    s = sum(w.values())
    mlo, mhi = a["maturity"]

    def mat(lo_shift=0, hi_shift=0):
        lo, hi = max(6, mlo + lo_shift), max(8, mhi + hi_shift)
        return int(rng.integers(lo, hi + 1))

    instruments: list[Debt] = []
    instruments.append(Debt(f"{cid}-RCF", cid, "revolver", 1, True, revolver_commit, revolver_bal,
                            float(rng.uniform(0.025, 0.035)), True, mat(6, -6) if archetype != "maturity_wall" else mat(2, 2)))
    for kind, rank, secured, rng_spread, floating, amort in [
        ("term_loan", 2, True, (0.035, 0.050), True, 0.01),
        ("secured_notes", 3, True, (0.075, 0.090), False, 0.0),
        ("unsecured_notes", 4, False, (0.085, 0.105), False, 0.0),
        ("sub_notes", 5, False, (0.110, 0.130), False, 0.0),
    ]:
        if w[kind] <= 0:
            continue
        bal = funded * w[kind] / s
        pik = kind == "sub_notes" and archetype in ("liquidity_problems", "highly_levered") and rng.random() < 0.5
        shift = 12 if kind == "sub_notes" else 0
        instruments.append(Debt(f"{cid}-{kind[:3].upper()}", cid, kind, rank, secured, bal, bal,
                                float(rng.uniform(*rng_spread)), floating, mat(shift, shift), amort, pik))
    cs = CapitalStructure(cid, instruments)

    # Balance sheet
    cash = max(2.0, annual_rev * float(rng.uniform(*a["cash_pct"])))
    ppe = annual_rev * sector.ppe_to_rev
    nwc = annual_rev * sector.nwc_pct
    other = max(0.0, annual_rev * 0.20)             # goodwill and other assets, held constant
    equity = cash + ppe + nwc + other - cs.total_debt()

    co = Company(id=cid, name=name, sector=sector.key, archetype=archetype, mu=mu, margin=margin, target_margin=margin,
                 margin_drift=a["drift"], cycle_beta=cyc_beta, sector_beta=sector.sector_beta, capex_pct=sector.capex_pct,
                 nwc_pct=sector.nwc_pct, da_rate=sector.da_rate, ev_multiple=ev_mult, revenue_m=annual_rev / 12,
                 cash=cash, ppe=ppe, nwc=nwc, equity=equity, cs=cs)
    co.other_assets = other  # type: ignore[attr-defined]

    # Pre-fill 12 months of history so LTM figures work on day one
    mo_interest = sum(d.balance * d.coupon(base_rate) / 12 for d in cs.instruments)
    for _ in range(12):
        co.h_ebitda.append(ebitda / 12)
        co.h_revenue.append(annual_rev / 12)
        co.h_interest.append(mo_interest)

    # Covenants, set with headroom so that the archetype decides how close to the edge it starts
    net_lev0 = (cs.total_debt() - cash) / ebitda
    cov0 = ebitda / (mo_interest * 12)
    h_lev = float(rng.uniform(*a["headroom"]))
    h_cov = float(rng.uniform(*a["headroom"]))
    co.covenants = [Covenant("max_net_leverage", net_lev0 * (1 + h_lev)),
                    Covenant("min_interest_coverage", cov0 * (1 - h_cov))]
    return co


def build_universe(cfg: dict, base_rate: float) -> list[Company]:
    seed = cfg["seed"]
    rng = child_rng(seed, 99999)
    archs = _pick_archetypes(cfg["n_companies"], cfg["archetype_mix"], rng)
    out = []
    seen: dict[str, int] = {}
    for i, a in enumerate(archs):
        co = build_company(i, a, seed, cfg, base_rate)
        seen[co.name] = seen.get(co.name, 0) + 1
        if seen[co.name] > 1:
            co.name = f"{co.name} {['', 'II', 'III', 'IV', 'V'][min(seen[co.name] - 1, 4)]}"
        out.append(co)
    return out
