"""The economy: a base interest rate, a credit cycle, and one shock series per industry.

cycle > 0 is a friendly credit market. cycle < 0 is stress: demand falls and refinancing is hard.
Every series is built once, up front, from the seed, so the whole run is reproducible.
"""
from __future__ import annotations

from dataclasses import dataclass

import numpy as np
import pandas as pd

from core.random_state import master_rng


@dataclass(frozen=True)
class Sector:
    key: str
    label: str
    icon: str
    drivers: str           # what pushes companies in this sector into distress
    growth: float          # typical annual revenue growth
    margin: tuple          # EBITDA margin range
    capex_pct: float       # capex as a share of revenue
    nwc_pct: float         # net working capital as a share of annual revenue
    da_rate: float         # depreciation, annual % of PP&E
    ppe_to_rev: float      # PP&E as a multiple of annual revenue
    ev_multiple: tuple     # EV / EBITDA range for a healthy company
    cycle_beta: float      # how hard the credit cycle hits revenue
    sector_beta: float     # how hard the industry shock hits revenue
    names: tuple           # name endings


SECTORS: dict[str, Sector] = {s.key: s for s in [
    Sector("healthcare", "Healthcare", "H", "Reimbursement cuts and regulation", 0.04, (0.12, 0.22), 0.04, 0.10, 0.10, 0.55, (8.0, 11.0), 0.5, 0.9,
           ("Health Partners", "Care Systems", "Medical Group", "Diagnostics")),
    Sector("retail", "Retail", "R", "Falling same-store sales against fixed costs", 0.02, (0.06, 0.12), 0.03, 0.14, 0.12, 0.35, (5.5, 7.5), 1.2, 1.0,
           ("Stores", "Retail Group", "Brands", "Home Goods")),
    Sector("telecom", "Telecom", "T", "Heavy capex and high leverage", 0.02, (0.28, 0.40), 0.16, 0.04, 0.09, 1.60, (6.5, 8.5), 0.4, 0.6,
           ("Telecom", "Networks", "Communications", "Wireless")),
    Sector("energy", "Energy", "E", "Commodity price swings", 0.03, (0.20, 0.34), 0.14, 0.06, 0.11, 1.30, (4.5, 7.0), 1.0, 1.8,
           ("Energy", "Resources", "Oilfield Services", "Midstream")),
    Sector("industrials", "Industrials", "I", "Cyclical demand and working capital", 0.03, (0.10, 0.18), 0.04, 0.17, 0.09, 0.50, (6.0, 8.5), 1.3, 0.8,
           ("Industrial Holdings", "Manufacturing", "Components", "Packaging")),
    Sector("real_estate", "Real estate", "P", "Refinancing and asset values", 0.03, (0.35, 0.55), 0.06, 0.02, 0.04, 3.20, (11.0, 16.0), 0.9, 0.9,
           ("Properties", "Realty Trust", "Hospitality", "Land & Housing")),
    Sector("technology", "Technology", "X", "Cash burn", 0.07, (0.15, 0.28), 0.05, 0.05, 0.15, 0.30, (9.0, 13.0), 0.7, 0.8,
           ("Systems", "Software", "Digital", "Data Services")),
    Sector("transportation", "Transportation", "L", "Fuel costs and cyclical demand", 0.03, (0.14, 0.24), 0.10, 0.07, 0.10, 0.90, (5.5, 7.5), 1.1, 1.1,
           ("Logistics", "Freight", "Airlines", "Shipping")),
]}


def build_macro(cfg: dict, seed: int) -> pd.DataFrame:
    m = cfg["macro"]
    n = cfg["horizon_months"] + 1
    rng = master_rng(seed)
    rate = np.empty(n)
    cycle = np.empty(n)
    rate[0], cycle[0] = m["rate_mean"], 0.0
    for t in range(1, n):
        rate[t] = m["rate_mean"] + m["rate_persistence"] * (rate[t - 1] - m["rate_mean"]) + m["rate_vol"] * rng.standard_normal()
        cycle[t] = m["cycle_persistence"] * cycle[t - 1] + m["cycle_vol"] * rng.standard_normal()
    rate = np.clip(rate, 0.005, 0.10)
    data = {"month": np.arange(n), "base_rate": rate, "cycle": cycle}
    for key in SECTORS:
        s = np.empty(n)
        s[0] = 0.0
        for t in range(1, n):
            s[t] = 0.92 * s[t - 1] + 0.03 * rng.standard_normal()
        data[f"sector_{key}"] = s
    return pd.DataFrame(data)


def weather(cycle: float) -> tuple[str, str]:
    """Plain-English label for the game UI."""
    if cycle > 0.06:
        return "Clear skies", "Credit is cheap and refinancing is easy."
    if cycle > -0.02:
        return "Fair weather", "Conditions are normal."
    if cycle > -0.07:
        return "Overcast", "Spreads are widening and lenders are getting picky."
    return "Storm", "Credit is tight. Weak companies struggle to refinance."
