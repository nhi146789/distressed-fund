"""A company: its operating state, balance sheet, capital structure and covenants."""
from __future__ import annotations

from collections import deque
from dataclasses import dataclass, field

from credit.instruments import CapitalStructure

STATES = ("PERFORMING", "WATCHLIST", "DISTRESSED")


@dataclass
class Covenant:
    kind: str          # max_net_leverage | min_interest_coverage
    threshold: float
    breached: bool = False


@dataclass
class Company:
    id: str
    name: str
    sector: str
    archetype: str
    # Operating drivers
    mu: float                    # annual revenue growth trend
    margin: float                # current EBITDA margin
    target_margin: float
    margin_drift: float          # annual drift in the target margin (negative for decliners)
    cycle_beta: float
    sector_beta: float
    capex_pct: float
    nwc_pct: float
    da_rate: float
    ev_multiple: float
    # Monthly flow state
    revenue_m: float             # this month's revenue, $M
    # Balance sheet, $M
    cash: float
    ppe: float
    nwc: float
    equity: float
    cs: CapitalStructure
    covenants: list[Covenant] = field(default_factory=list)
    state: str = "PERFORMING"
    funding_gap: bool = False
    # Rolling 12-month histories for LTM figures
    h_ebitda: deque = field(default_factory=lambda: deque(maxlen=12))
    h_revenue: deque = field(default_factory=lambda: deque(maxlen=12))
    h_interest: deque = field(default_factory=lambda: deque(maxlen=12))

    @property
    def ltm_ebitda(self) -> float:
        return float(sum(self.h_ebitda))

    @property
    def ltm_revenue(self) -> float:
        return float(sum(self.h_revenue))

    @property
    def ltm_interest(self) -> float:
        return float(sum(self.h_interest))
