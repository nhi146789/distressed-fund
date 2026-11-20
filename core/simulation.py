"""The simulation runner. Holds the whole world and moves it forward one month at a time.

    sim = Simulation.from_config("config/simulation.yaml")
    sim.run(24)                  # advance 24 months
    sim.companies_frame()        # who is where right now
    sim.save_sqlite("data/run.db")

Same seed + same config = identical results (see tests/test_reproducibility.py).
"""
from __future__ import annotations

import sqlite3
from pathlib import Path

import pandas as pd
import yaml

from companies.financials import step_company
from companies.generator import build_universe
from core.event_log import EventLog
from core.random_state import child_rng
from economy.macro_model import SECTORS, build_macro


def load_config(path: str | Path = "config/simulation.yaml", **overrides) -> dict:
    with open(path) as f:
        cfg = yaml.safe_load(f)
    cfg.update(overrides)
    cfg.setdefault("theme", "war-room")
    total = sum(cfg["archetype_mix"].values())
    assert abs(total - 1.0) < 1e-6, f"archetype_mix must add up to 1.0, got {total}"
    return cfg


class Simulation:
    def __init__(self, cfg: dict):
        self.cfg = cfg
        self.macro = build_macro(cfg, cfg["seed"])
        self.macro_rows = self.macro.to_dict("records")
        self.companies = build_universe(cfg, self.macro_rows[0]["base_rate"])
        self.rngs = {co.id: child_rng(cfg["seed"], 5000 + i) for i, co in enumerate(self.companies)}
        self.log = EventLog()
        self.month = 0
        self._rows: list[dict] = []
        self._debt_rows: list[dict] = []
        self._record_start()

    @classmethod
    def from_config(cls, path: str | Path = "config/simulation.yaml", **overrides) -> "Simulation":
        return cls(load_config(path, **overrides))

    def _record_start(self) -> None:
        from companies.covenants import metrics, tightest_headroom
        base = self.macro_rows[0]["base_rate"]
        for co in self.companies:
            m = metrics(co)
            th = tightest_headroom(co)
            liquidity = co.cash + co.cs.revolver_availability()
            assets = co.cash + co.ppe + co.nwc + co.other_assets
            liab = co.cs.total_debt()
            self._rows.append({"month": 0, "company_id": co.id, "revenue": co.revenue_m, "ebitda": co.ltm_ebitda / 12,
                               "margin": co.margin, "interest": co.ltm_interest / 12, "cash_interest": co.ltm_interest / 12,
                               "pik_interest": 0.0, "tax": 0.0, "capex": 0.0, "d_nwc": 0.0, "amort": 0.0, "dividend": 0.0, "fcf": 0.0,
                               "net_income": 0.0, "cash": co.cash, "debt": m["debt"], "equity": co.equity,
                               "ltm_ebitda": m["ebitda"], "net_leverage": m["net_leverage"], "coverage": m["coverage"],
                               "liquidity": liquidity, "runway_months": 99.0, "headroom": th,
                               "ev": m["ebitda"] * co.ev_multiple, "state": co.state,
                               "recon_error": assets - liab - co.equity, "assets": assets, "liabilities": liab})
            for d in co.cs.instruments:
                self._debt_rows.append({"month": 0, "company_id": co.id, "instrument_id": d.id, "label": d.label,
                                        "rank": d.rank, "balance": d.balance, "past_due": 0.0, "coupon": d.coupon(base)})

    # ---- time -------------------------------------------------------------------
    @property
    def horizon(self) -> int:
        return self.cfg["horizon_months"]

    def step(self) -> None:
        if self.month >= self.horizon:
            return
        self.month += 1
        macro = self.macro_rows[self.month]
        for co in self.companies:
            row, drows = step_company(co, self.month, macro, self.cfg, self.rngs[co.id], self.log)
            self._rows.append(row)
            self._debt_rows.extend(drows)

    def run(self, months: int | None = None) -> "Simulation":
        target = self.horizon if months is None else min(self.horizon, self.month + months)
        while self.month < target:
            self.step()
        return self

    # ---- views ------------------------------------------------------------------
    def history(self) -> pd.DataFrame:
        return pd.DataFrame(self._rows)

    def debt_history(self) -> pd.DataFrame:
        return pd.DataFrame(self._debt_rows)

    def events(self) -> pd.DataFrame:
        return self.log.to_frame()

    def company(self, cid: str):
        return next(c for c in self.companies if c.id == cid)

    def companies_frame(self) -> pd.DataFrame:
        """Latest snapshot, one row per company."""
        h = self.history()
        latest = h[h["month"] == self.month].set_index("company_id")
        rows = []
        for co in self.companies:
            r = latest.loc[co.id]
            rows.append({"id": co.id, "name": co.name, "sector": SECTORS[co.sector].label, "archetype": co.archetype,
                         "state": co.state, "ltm_ebitda": r["ltm_ebitda"], "debt": r["debt"], "net_leverage": r["net_leverage"],
                         "coverage": r["coverage"], "liquidity": r["liquidity"], "runway_months": r["runway_months"],
                         "headroom": r["headroom"], "ev": r["ev"], "tranches": len(co.cs.instruments)})
        return pd.DataFrame(rows)

    def save_sqlite(self, path: str | Path = "data/run.db") -> Path:
        path = Path(path)
        path.parent.mkdir(parents=True, exist_ok=True)
        con = sqlite3.connect(path)
        try:
            self.history().to_sql("company_monthly", con, if_exists="replace", index=False)
            self.debt_history().to_sql("debt_monthly", con, if_exists="replace", index=False)
            self.events().to_sql("events", con, if_exists="replace", index=False)
            self.macro.to_sql("macro", con, if_exists="replace", index=False)
            pd.DataFrame([{"seed": self.cfg["seed"], "n_companies": self.cfg["n_companies"], "months": self.month}]
                         ).to_sql("simulation_run", con, if_exists="replace", index=False)
        finally:
            con.close()
        return path
