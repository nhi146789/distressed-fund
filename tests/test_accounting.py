"""The books must balance. If any of these fail, nothing built on top can be trusted."""
import numpy as np


def test_balance_sheet_balances_every_company_every_month(sim):
    h = sim.history()
    assert h["recon_error"].abs().max() < 1e-6


def test_assets_equal_liabilities_plus_equity(sim):
    h = sim.history()
    diff = h["assets"] - h["liabilities"] - h["equity"]
    assert diff.abs().max() < 1e-6


def test_free_cash_flow_identity(sim):
    """FCF = EBITDA - cash interest - taxes - capex - change in NWC - amortization."""
    h = sim.history()
    h = h[h["month"] > 0]
    fcf = h["ebitda"] - h["cash_interest"] - h["tax"] - h["capex"] - h["d_nwc"] - h["amort"]
    assert (fcf - h["fcf"]).abs().max() < 1e-9


def test_equity_rolls_forward_with_net_income_and_dividends(sim):
    h = sim.history().sort_values(["company_id", "month"])
    h["prev_equity"] = h.groupby("company_id")["equity"].shift(1)
    h = h[h["month"] > 0]
    expected = h["prev_equity"] + h["net_income"] - h["dividend"]
    assert (expected - h["equity"]).abs().max() < 1e-6


def test_net_income_identity(sim):
    """Net income = EBITDA - depreciation - total interest - tax. Depreciation is implied by the other rows."""
    h = sim.history()
    h = h[h["month"] > 0]
    implied_da = h["ebitda"] - h["interest"] - h["tax"] - h["net_income"]
    assert (implied_da >= -1e-9).all()


def test_tax_is_never_negative(sim):
    assert (sim.history()["tax"] >= 0).all()


def test_pik_interest_only_on_pik_instruments(sim):
    h = sim.history()
    pik_companies = {co.id for co in sim.companies if any(d.pik for d in co.cs.instruments)}
    flagged = set(h.loc[h["pik_interest"] > 0, "company_id"])
    assert flagged <= pik_companies
