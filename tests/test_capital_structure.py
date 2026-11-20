"""Capital structures must reconcile to the company's reported debt."""
from credit.instruments import CapitalStructure, Debt


def test_universe_size_and_ids_unique(sim, cfg):
    assert len(sim.companies) == cfg["n_companies"]
    assert len({c.id for c in sim.companies}) == cfg["n_companies"]
    assert len({c.name for c in sim.companies}) == cfg["n_companies"]


def test_every_company_has_a_revolver_and_term_loan(sim):
    for co in sim.companies:
        kinds = {d.kind for d in co.cs.instruments}
        assert {"revolver", "term_loan"} <= kinds


def test_instrument_balances_sum_to_reported_debt_each_month(sim):
    d = sim.debt_history()
    h = sim.history()
    per = d.assign(total=d["balance"] + d["past_due"]).groupby(["month", "company_id"])["total"].sum().reset_index()
    merged = h.merge(per, on=["month", "company_id"])
    assert (merged["debt"] - merged["total"]).abs().max() < 1e-6


def test_no_negative_balances(sim):
    d = sim.debt_history()
    assert (d["balance"] >= -1e-9).all()
    assert (d["past_due"] >= -1e-9).all()


def test_revolver_never_exceeds_commitment(sim):
    for co in sim.companies:
        r = co.cs.revolver
        assert r.balance <= r.original + 1e-6


def test_seniority_ranks_are_consistent(sim):
    for co in sim.companies:
        for d in co.cs.instruments:
            if d.rank <= 3:
                assert d.secured
            else:
                assert not d.secured


def test_starting_leverage_matches_archetype_range(sim):
    h = sim.history()
    start = h[h["month"] == 0].set_index("company_id")
    arch = {c.id: c.archetype for c in sim.companies}
    hl = [cid for cid, a in arch.items() if a == "highly_levered"]
    healthy = [cid for cid, a in arch.items() if a == "healthy"]
    assert start.loc[hl, "debt"].div(start.loc[hl, "ltm_ebitda"]).min() > 5.5
    assert start.loc[healthy, "debt"].div(start.loc[healthy, "ltm_ebitda"]).max() < 4.5


def test_capital_structure_helpers():
    cs = CapitalStructure("X", [
        Debt("X-1", "X", "revolver", 1, True, 50, 20, 0.03, True, 36),
        Debt("X-2", "X", "term_loan", 2, True, 100, 100, 0.04, True, 48),
        Debt("X-3", "X", "unsecured_notes", 4, False, 80, 80, 0.09, False, 60),
    ])
    assert cs.total_debt() == 200
    assert cs.secured_debt() == 120
    assert cs.revolver_availability() == 30
    assert [d.rank for d in cs.by_rank()] == [1, 2, 4]
