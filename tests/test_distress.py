"""Health states, covenants and events behave sensibly. Distressed is not the same as defaulted."""
import pandas as pd

from companies.covenants import headroom, metrics


def test_all_three_health_states_occur(sim):
    states = set(sim.history()["state"])
    assert states == {"PERFORMING", "WATCHLIST", "DISTRESSED"}


def test_everyone_starts_the_simulation_performing(sim):
    h = sim.history()
    assert (h[h["month"] == 0]["state"] == "PERFORMING").all()


def test_distressed_is_not_the_same_as_defaulted(sim):
    """Some distressed companies have no past-due debt at all: they are in trouble but still paying."""
    h = sim.history()
    last = h[h["month"] == sim.month]
    dist_ids = set(last[last["state"] == "DISTRESSED"]["company_id"])
    pastdue = {co.id for co in sim.companies if any(d.past_due > 0.5 for d in co.cs.instruments)}
    assert dist_ids - pastdue


def test_stressed_archetypes_are_worse_than_healthy_ones(sim):
    cf = sim.companies_frame()
    bad = cf[cf["archetype"].isin(["highly_levered", "maturity_wall", "covenant_pressure", "declining_ebitda"])]
    good = cf[cf["archetype"] == "healthy"]
    assert (bad["state"] == "DISTRESSED").mean() > (good["state"] == "DISTRESSED").mean() + 0.2


def test_prices_of_risk_respond_to_stress_leverage_rises_with_lower_ebitda(sim):
    """For decliners, net leverage should rise over the run on average."""
    h = sim.history()
    dec = {c.id for c in sim.companies if c.archetype == "declining_ebitda"}
    start = h[(h["month"] == 0) & h["company_id"].isin(dec)]["net_leverage"].mean()
    end = h[(h["month"] == sim.month) & h["company_id"].isin(dec)]["net_leverage"].mean()
    assert end > start


def test_covenant_breach_is_logged_with_a_matching_headroom(sim):
    ev = sim.events()
    breaches = ev[ev["kind"] == "covenant_breach"]
    assert len(breaches) > 0
    h = sim.history().set_index(["month", "company_id"])
    for r in breaches.head(20).itertuples():
        assert h.loc[(r.month, r.company_id), "headroom"] < 0


def test_events_are_append_only_and_ordered(sim):
    ev = sim.events()
    assert ev["seq"].is_monotonic_increasing
    assert ev["seq"].tolist() == list(range(len(ev)))
    assert ev["month"].is_monotonic_increasing


def test_missed_maturity_leaves_past_due_debt(sim):
    ev = sim.events()
    miss = ev[ev["kind"] == "maturity_shortfall"]
    assert len(miss) > 0
    d = sim.debt_history()
    r = miss.iloc[0]
    row = d[(d["company_id"] == r.company_id) & (d["month"] == r.month)]
    assert (row["past_due"] > 0.5).any()


def test_state_changes_are_logged(sim):
    ev = sim.events()
    changes = ev[ev["kind"] == "state_change"]
    h = sim.history()
    first_distress = h[h["state"] == "DISTRESSED"].groupby("company_id")["month"].min()
    logged = changes[changes["detail"].str.contains("to DISTRESSED")].groupby("company_id")["month"].min()
    for cid, m in first_distress.head(15).items():
        assert logged[cid] == m


def test_sqlite_export_round_trips(sim, tmp_path):
    import sqlite3
    p = sim.save_sqlite(tmp_path / "run.db")
    con = sqlite3.connect(p)
    n = pd.read_sql("select count(*) n from company_monthly", con).iloc[0, 0]
    con.close()
    assert n == len(sim.history())
