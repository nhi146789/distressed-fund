"""Same seed and config must give identical results. A different seed must give a different world."""
import pandas as pd

from core.simulation import Simulation


def _run(cfg, seed, n=30, months=24):
    c = dict(cfg)
    c.update(seed=seed, n_companies=n)
    return Simulation(c).run(months)


def test_same_seed_is_identical(cfg):
    a, b = _run(cfg, 7), _run(cfg, 7)
    pd.testing.assert_frame_equal(a.history(), b.history())
    pd.testing.assert_frame_equal(a.debt_history(), b.debt_history())
    pd.testing.assert_frame_equal(a.events(), b.events())


def test_different_seed_is_different(cfg):
    a, b = _run(cfg, 7), _run(cfg, 8)
    assert not a.history()["ebitda"].equals(b.history()["ebitda"])


def test_stepping_one_month_at_a_time_equals_running_all_at_once(cfg):
    a = _run(cfg, 11, months=18)
    c = dict(cfg)
    c.update(seed=11, n_companies=30)
    b = Simulation(c)
    for _ in range(18):
        b.step()
    pd.testing.assert_frame_equal(a.history(), b.history())


def test_a_company_does_not_depend_on_the_other_companies(cfg):
    """Company #5 is built from its own random stream, so it is the same whatever else is in the universe."""
    from companies.generator import build_company
    a = build_company(5, "cyclical", 3, cfg, 0.04)
    b = build_company(5, "cyclical", 3, cfg, 0.04)
    assert a.name == b.name
    assert a.cs.total_debt() == b.cs.total_debt()
    assert [d.balance for d in a.cs.instruments] == [d.balance for d in b.cs.instruments]
    other = build_company(6, "cyclical", 3, cfg, 0.04)
    assert other.cs.total_debt() != a.cs.total_debt()
