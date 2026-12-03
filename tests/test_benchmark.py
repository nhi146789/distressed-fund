"""The benchmark: each trade, and the book, against a distressed index over the same dates.

A rally makes every long look good. Gatto calls the return above the benchmark alpha
(ch. 3, p. 120) and judges his own HCA bond against the high yield index over its holding
period (ch. 13, p. 414). These tests hold the index to the public macro path, the
comparison to a hand-worked example, and the screens to the book's own flows.
"""
import ast
import inspect
import json

import pytest

import analysis.benchmark as B
from analysis.benchmark import (DAYS_PER_WEEK, INDEX_SECTOR, book_compare, book_flows,
                                case_compare, compare, index_flows, ks_pme, level,
                                step_return)
from analysis.portfolio import Book, _value
from situations.library import get_case
from situations.macro import Macro, at_week, path


# --------------------------------------------------------------------------- the index
def test_a_flat_week_returns_carry_only():
    """CCC at cycle zero: policy 3.95% + 0.60% x ln6/ln31 of term premium + 950bp."""
    m0 = Macro(0, 0.0395, 0.0)
    m1 = Macro(1, 0.0395, 0.0)
    want_yield = 0.0395 + 0.0060 * 0.521766 + 0.0950
    assert want_yield == pytest.approx(0.137631, abs=1e-6)
    assert step_return(m0, m1, 5) == pytest.approx(want_yield * 5 / 365)
    # the same at a stressed cycle: the cycle not moving means no price move
    s0, s1 = Macro(0, 0.05, -0.6), Macro(1, 0.03, -0.6)
    assert step_return(s0, s1, 5) == pytest.approx(s0.all_in("CCC", 5.0) * 5 / 365)


def test_a_widening_week_loses_price_and_a_tightening_one_gains():
    calm, stress = Macro(0, 0.0395, 0.0), Macro(1, 0.0395, -0.5)
    assert step_return(calm, stress, 0) == pytest.approx(
        stress.price_factor(INDEX_SECTOR) / calm.price_factor(INDEX_SECTOR) - 1)
    assert step_return(calm, stress, 0) < 0 < step_return(stress, calm, 0)


def test_the_index_ties_to_the_macro_path_at_a_non_zero_cycle():
    """Rebuilt week by week from the path: five days of carry, then the cycle's mark."""
    p = path()
    weeks = 100
    assert abs(p.at(weeks).cycle) > 0.1, "pick a horizon where the cycle has moved"
    want = 1.0
    for w in range(weeks):
        m0, m1 = p.at(w), p.at(w + 1)
        want *= (1 + m0.all_in("CCC", 5.0) / 365) ** 5
        want *= m1.price_factor("") / m0.price_factor("")
    assert level(weeks * DAYS_PER_WEEK) == pytest.approx(want, rel=2e-3)


def test_the_index_moves_with_the_book_not_four_times_as_hard():
    """The price leg is the book's own mark: no week moves it more than the cycle moves a name."""
    p = path()
    for d in range(0, 2000, DAYS_PER_WEEK):
        m0, m1 = p.at(d // DAYS_PER_WEEK), p.at(d // DAYS_PER_WEEK + 1)
        r = level(d + DAYS_PER_WEEK) / level(d) - 1
        mark = m1.price_factor("") / m0.price_factor("") - 1
        assert abs(r - mark) < 0.004          # five days of a ~14% yield is 0.19%


def test_a_world_day_is_the_same_week_the_book_marks_against():
    from career.model import Clock
    c = Clock()
    for d in (0, 4, 5, 9, 10, 364, 500):
        c.world_day = d
        assert c.week_index == d // DAYS_PER_WEEK


def test_the_benchmark_reads_public_inputs_only():
    """No resolution, recovery or fulcrum: the code may not touch a case's hidden record."""
    tree = ast.parse(inspect.getsource(B))
    names = {n.attr for n in ast.walk(tree) if isinstance(n, ast.Attribute)}
    names |= {n.id for n in ast.walk(tree) if isinstance(n, ast.Name)}
    for banned in ("hidden", "final_prices", "participated_bonus", "excluded_penalty",
                   "equity_final", "fulcrum_id"):
        assert banned not in names, banned


# --------------------------------------------------------------------------- the comparison
def test_pme_and_index_irr_on_a_hand_worked_example():
    """Index 1.00 -> 1.10 -> 1.21 at days 0, 100, 200. In 100 then 50, out 180.

    KS-PME = 180 / (100 x 1.21 + 50 x 1.10) = 180 / 176. The index account ends with 176,
    and an index compounding 10% every 100 days returns 1.1^3.65 - 1 a year to anyone in it.
    """
    lv = {0: 1.00, 100: 1.10, 200: 1.21}.__getitem__
    flows = [(0, -100.0), (100, -50.0), (200, 180.0)]
    assert ks_pme(flows, lv) == pytest.approx(180 / 176)
    assert index_flows(flows, lv) == [(0, -100.0), (100, -50.0), (200, pytest.approx(176.0))]
    from analysis.portfolio import case_irr
    assert case_irr(index_flows(flows, lv)) == pytest.approx(1.1 ** 3.65 - 1, abs=1e-6)


def test_an_early_distribution_is_grown_at_the_index_too():
    """In 100, out 55 at day 100 and 66 at day 200: (55 x 1.21/1.10 + 66) / (100 x 1.21)."""
    lv = {0: 1.00, 100: 1.10, 200: 1.21}.__getitem__
    flows = [(0, -100.0), (100, 55.0), (200, 66.0)]
    assert ks_pme(flows, lv) == pytest.approx(126.5 / 121)


def test_one_in_one_out_is_the_index_annualised_between_the_dates():
    res = compare([(20, -100.0), (520, 120.0)])
    want = (level(520) / level(20)) ** (365 / 500) - 1
    assert res["index_irr"] == pytest.approx(want, abs=1e-6)
    assert res["irr"] == pytest.approx(1.2 ** (365 / 500) - 1, abs=1e-6)
    assert res["gap"] == pytest.approx(res["irr"] - res["index_irr"])


@pytest.mark.parametrize("flows", [
    [(0, -100.0), (300, 140.0)],
    [(0, -100.0), (300, 95.0)],
    [(10, -60.0), (60, 2.0), (200, -40.0), (450, 118.0)],
    [(5, -80.0), (100, 30.0), (400, 30.0), (600, 50.0)],
])
def test_beating_the_index_means_the_same_thing_both_ways(flows):
    res = compare(flows)
    assert (res["pme"] > 1) == (res["gap"] > 0)


def test_no_dated_flows_means_no_comparison():
    assert compare([]) is None
    assert compare([(0, -100.0), (0, 101.0)]) is None
    b = Book()
    b.execute("NRTH", "NRTH_UN", "buy", 20)          # undated
    b.resolve("NRTH")
    assert case_compare(b, "NRTH") is None


# --------------------------------------------------------------------------- the book
def test_a_closed_case_compares_its_own_irr_with_the_index():
    b = Book()
    b.macro = at_week(0)
    assert b.execute("NRTH", "NRTH_UN", "buy", 20, day=0)[0]
    rec = b.resolve("NRTH", day=500)
    res = case_compare(b, "NRTH")
    assert res["irr"] == pytest.approx(rec["irr"])
    want = (level(500) / level(0)) ** (365 / 500) - 1
    assert res["index_irr"] == pytest.approx(want, abs=1e-6)


def test_the_book_line_marks_what_is_still_open_at_the_mark():
    b = Book()
    b.macro = at_week(0)
    assert b.execute("NRTH", "NRTH_UN", "buy", 20, day=0)[0]
    assert b.execute("CALD", "CALD_TL", "sell", 10, day=50)[0]
    b.macro = at_week(100)                            # a non-zero cycle moves the mark
    fl = book_flows(b, 500)
    terminal = sorted(a for d, a in fl if d == 500)
    s, c = get_case("NRTH"), get_case("CALD")
    nb, na = b.quote(s, "NRTH_UN")
    cb, ca = b.quote(c, "CALD_TL")
    short = b.positions[("CALD", "CALD_TL")]
    want = sorted([_value("NRTH_UN", 20, (nb + na) / 2),
                   _value("CALD_TL", -short.face, 2 * short.avg_price - (cb + ca) / 2)])
    assert terminal == pytest.approx(want)
    assert (nb + na) / 2 != pytest.approx((s.tranche("NRTH_UN").bid + s.tranche("NRTH_UN").ask) / 2)
    res = book_compare(b, 500)
    assert res["since"] == 0 and res["index_irr"] is not None


# --------------------------------------------------------------------------- the screens
def _game_with_a_closed_case():
    import web.server as S
    g = S.Game()
    g.career._book = Book()
    g.career.book.macro = at_week(0)
    g.career.book.execute("NRTH", "NRTH_UN", "buy", 20, day=0)
    g.career.book.resolve("NRTH", day=500)
    g.career.clock.world_day = 500
    return g


def test_dbrf_shows_your_irr_the_index_and_the_gap():
    from web.terminal import render
    g = _game_with_a_closed_case()
    res = case_compare(g.career.book, "NRTH")
    text = json.dumps(render(g, "DBRF", "NRTH"), ensure_ascii=False)
    assert "INDEX, SAME DATES" in text
    assert f"{res['index_irr']:+.1%}" in text
    assert f"{res['gap'] * 100:+.1f}pts" in text


def test_the_record_shows_the_book_against_the_index():
    from web.terminal import render
    g = _game_with_a_closed_case()
    res = book_compare(g.career.book, 500)
    text = json.dumps(render(g, "PERF", None), ensure_ascii=False)
    assert "AGAINST THE INDEX" in text
    assert f"{res['irr']:+.1%}" in text and f"{res['index_irr']:+.1%}" in text
