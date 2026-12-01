"""Carry and time value in the book.

For most of this project's life `analysis/portfolio.py` promised "positions, execution,
carry and resolution" and delivered three of the four. P&L was exit price less entry
price, so a long held for a year earned exactly what a long held for a day earned, and a
short cost nothing to hold. That teaches the one thing a credit desk spends most of its
time un-teaching: a cheap bond you hold is paid to wait, and a short is a position you
pay to keep open (Gatto, ch. 19, the cost-of-carry tables on pp. 534 and 558).

These tests hold the four pieces of that: longs earn the cash coupon, shorts pay it and a
borrow fee, defaulted or in-court paper pays nothing, and a closed case reports an IRR and
a MOIC on the definitions in Gatto ch. 3 (p. 111).
"""
import pytest

from analysis.portfolio import (BORROW_BP, DAY_COUNT, Book, START_NAV, case_irr,
                                pays_cash, pays_pik)
from situations.library import get_case


def _bought(cid, tid, size, day=0):
    b = Book()
    ok, msg = b.execute(cid, tid, "buy", size, day=day)
    assert ok, msg
    return b


# --------------------------------------------------------------------------- longs
def test_a_long_held_longer_earns_more():
    """The whole bug in one assertion: before this, holding period did not matter."""
    short_hold = _bought("NRTH", "NRTH_UN", 20, day=0)
    long_hold = _bought("NRTH", "NRTH_UN", 20, day=0)
    a = short_hold.resolve("NRTH", day=10)["pnl"]
    b = long_hold.resolve("NRTH", day=370)["pnl"]
    assert b > a, "a year of an 8% coupon must be worth something"


def test_a_long_earns_the_cash_coupon_on_face_by_days_held():
    b = _bought("NRTH", "NRTH_UN", 20, day=0)
    cash = b.cash
    b.accrue(90)
    t = get_case("NRTH").tranche("NRTH_UN")
    want = 20 * t.cash_coupon * 90 / DAY_COUNT
    assert b.cash - cash == pytest.approx(want)
    assert want == pytest.approx(0.4)               # 8% on $20M for a quarter


def test_accrual_is_path_independent():
    """Accruing daily and accruing once at the end must give the same money."""
    a = _bought("CALD", "CALD_TL", 30, day=5)
    b = _bought("CALD", "CALD_TL", 30, day=5)
    for d in range(6, 206):
        a.accrue(d)
    b.accrue(205)
    assert a.cash == pytest.approx(b.cash)


# --------------------------------------------------------------------------- shorts
def test_a_short_pays_the_coupon_and_the_borrow():
    b = Book()
    ok, msg = b.execute("CALD", "CALD_UN", "sell", 10, day=0)
    assert ok, msg
    pos = b.positions[("CALD", "CALD_UN")]
    cash = b.cash
    b.accrue(360)
    t = get_case("CALD").tranche("CALD_UN")
    coupon = 10 * t.cash_coupon
    borrow = 10 * pos.avg_price / 100 * BORROW_BP / 10_000
    assert cash - b.cash == pytest.approx(coupon + borrow)
    assert borrow > 0


def test_a_short_held_longer_costs_more():
    a, b = Book(), Book()
    a.execute("CALD", "CALD_UN", "sell", 10, day=0)
    b.execute("CALD", "CALD_UN", "sell", 10, day=0)
    assert a.resolve("CALD", day=30)["pnl"] > b.resolve("CALD", day=400)["pnl"]


def test_the_borrow_cost_is_modest():
    """Cited in situations/CLAUDE.md, Calibration: Asquith, Au, Covert and Pathak (2013) find a mean of 33bp
    across ratings, higher for lower-rated bonds. Anything over a couple of hundred basis
    points would be an invention."""
    assert 25 <= BORROW_BP <= 200


# --------------------------------------------------------------------------- what pays
def test_defaulted_paper_pays_nothing():
    s = get_case("MERI")
    assert not pays_cash(s, s.tranche("MERI_1L")), "a defaulted loan does not pay"
    assert not pays_cash(s, s.tranche("MERI_UN"))
    b = _bought("MERI", "MERI_1L", 20, day=0)
    cash = b.cash
    b.accrue(200)
    assert b.cash == pytest.approx(cash)


def test_in_court_only_the_dip_pays():
    s = get_case("MERI")
    assert pays_cash(s, s.tranche("MERI_DIP")), "the DIP is the one claim paid in court"
    from career.world import World
    w = World()
    in_court = [w.case(l.case_id) for l in w.schedule()]
    in_court = [x for x in in_court if x.stage == "In Chapter 11"]
    assert len(in_court) >= 3, "the generated universe has names in court"
    for p in in_court:
        for t in p.tranches:
            assert pays_cash(p, t) == ("DIP" in t.name.upper()), (p.id, t.name)


def test_performing_paper_pays():
    for cid in ("CALD", "PINE", "NRTH", "HALC"):
        s = get_case(cid)
        for t in s.tranches:
            assert pays_cash(s, t), (cid, t.id)


def test_pik_accretes_rather_than_paying_cash():
    s = get_case("NRTH")
    t = s.tranche("NRTH_UN")
    import dataclasses
    pik = dataclasses.replace(t, coupon="8.00% PIK")
    assert pays_pik(s, pik) and not pays_cash(s, pik)
    assert not pays_pik(s, t)


# --------------------------------------------------------------------------- what it must not break
def test_no_day_is_the_old_book_exactly():
    """A caller that passes no day gets the book that existed before carry did."""
    b = Book()
    b.execute("NRTH", "NRTH_UN", "buy", 20)
    b.accrue(500)
    rec = b.resolve("NRTH")
    final = get_case("NRTH").hidden.final_prices["NRTH_UN"]
    entry = rec["legs"][0]["entry"]
    assert rec["pnl"] == pytest.approx(20 * (final - entry) / 100)
    assert rec["irr"] is None


def test_resolution_prices_are_unchanged():
    b = _bought("HALC", "HALC_TL", 20, day=0)
    rec = b.resolve("HALC", day=200)
    h = get_case("HALC").hidden
    assert rec["legs"][0]["final"] == h.excluded_penalty["HALC_TL"]


def test_cash_and_nav_tie_out_with_carry():
    b = Book()
    b.execute("NRTH", "NRTH_UN", "buy", 25, day=0)
    b.execute("CALD", "CALD_UN", "sell", 15, day=3)
    b.accrue(100)
    r1 = b.resolve("NRTH", day=150)
    r2 = b.resolve("CALD", day=220)
    assert b.nav() == pytest.approx(b.cash)
    assert b.cash - START_NAV == pytest.approx(r1["pnl"] + r2["pnl"])


def test_carry_survives_a_save():
    b = _bought("NRTH", "NRTH_UN", 20, day=0)
    b.accrue(40)
    b2 = Book.from_dict(b.to_dict())
    b2.accrue(90)
    b.accrue(90)
    assert b2.cash == pytest.approx(b.cash)
    assert b2.resolve("NRTH", day=100)["pnl"] == pytest.approx(b.resolve("NRTH", day=100)["pnl"])


def test_an_old_save_still_loads():
    d = Book().to_dict()
    d.pop("flows", None)
    d.pop("undated", None)
    d["positions"] = [{"case_id": "NRTH", "tranche_id": "NRTH_UN", "face": 10.0,
                       "avg_price": 70.0, "realised": 0.0}]
    b = Book.from_dict(d)
    b.accrue(100)                                   # no start day: nothing accrues
    assert b.cash == pytest.approx(START_NAV)


# --------------------------------------------------------------------------- IRR and MOIC
def test_irr_and_moic_on_a_single_long():
    b = _bought("NRTH", "NRTH_UN", 20, day=0)
    rec = b.resolve("NRTH", day=365)
    assert rec["days"] == 365
    assert rec["moic"] == pytest.approx(1 + rec["pnl"] / rec["invested"])
    # one year, one outlay: the IRR is the holding-period return
    assert rec["irr"] == pytest.approx(rec["moic"] - 1, abs=0.02)


def test_flows_sum_to_the_pnl():
    b = Book()
    b.execute("CALD", "CALD_TL", "buy", 20, day=0)
    b.execute("CALD", "CALD_UN", "sell", 10, day=10)
    b.execute("CALD", "CALD_TL", "sell", 5, day=60)
    rec = b.resolve("CALD", day=300)
    assert sum(a for _d, a in b.flows["CALD"]) == pytest.approx(rec["pnl"])


def test_the_same_money_faster_is_a_higher_irr():
    a = _bought("NRTH", "NRTH_UN", 20, day=0)
    b = _bought("NRTH", "NRTH_UN", 20, day=0)
    fast, slow = a.resolve("NRTH", day=120), b.resolve("NRTH", day=700)
    assert fast["irr"] > slow["irr"]


def test_irr_solves_npv_to_zero():
    flows = [(0, -100.0), (180, 4.0), (365, 106.0)]
    r = case_irr(flows)
    npv = sum(a / (1 + r) ** (d / 365) for d, a in flows)
    assert abs(npv) < 1e-6
    assert case_irr([(0, -100.0)]) is None
    assert case_irr([(0, -100.0), (0, 110.0)]) is None, "no time elapsed, no rate"


def test_a_losing_short_still_has_a_defined_irr():
    b = Book()
    b.execute("NRTH", "NRTH_UN", "sell", 10, day=0)
    rec = b.resolve("NRTH", day=200)
    assert rec["moic"] is not None and rec["irr"] is not None


# --------------------------------------------------------------------------- wiring
def test_the_world_tells_the_book_the_day():
    """`Book.accrue` existing is not the fix; the clock reaching it is."""
    from datetime import date
    from career.model import Career
    from career.world import World
    c = Career()
    c.clock.ensure_started(date(2027, 1, 11))
    ok, msg = c.book.execute("NRTH", "NRTH_UN", "buy", 20, day=c.clock.world_day)
    assert ok, msg
    cash = c.book.cash
    World().advance(c, 45)
    t = get_case("NRTH").tranche("NRTH_UN")
    assert c.book.cash - cash == pytest.approx(20 * t.cash_coupon * 45 / DAY_COUNT)


def test_a_committed_case_resolves_with_its_carry_and_an_irr():
    from datetime import date
    from career.model import Career
    from career.world import World
    c, w = Career(), World()
    c.clock.ensure_started(date(2027, 1, 11))
    c.book.execute("NRTH", "NRTH_UN", "buy", 20, day=c.clock.world_day)
    w.commit(c, "NRTH")
    w.advance(c, 365)
    rec = c.book.closed["NRTH"]
    assert rec["carry"] > 0 and rec["irr"] is not None and rec["moic"] is not None


def test_dbrf_and_port_show_irr_and_moic():
    import json

    import web.server as S
    from web.terminal import render
    g = S.Game()
    g.career._book = Book()
    g.career.book.execute("NRTH", "NRTH_UN", "buy", 20, day=0)
    rec = g.career.book.resolve("NRTH", day=300)
    want_irr, want_moic = f"{rec['irr']:+.1%}", f"{rec['moic']:.2f}x"
    for fn, cid in (("DBRF", "NRTH"), ("PORT", None)):
        text = json.dumps(render(g, fn, cid), ensure_ascii=False)
        assert "IRR" in text and "MOIC" in text, fn
        assert want_irr in text and want_moic in text, f"{fn} must print the case's own figures"


def test_defaulted_paper_pays_nothing_outside_court_too():
    """The tranche's own state decides, not only the stage: a loan whose maturity reads
    Defaulted pays nothing even before anyone files."""
    import dataclasses
    s = dataclasses.replace(get_case("MERI"), stage="Post-LME")
    assert not pays_cash(s, s.tranche("MERI_1L"))
    assert pays_cash(s, s.tranche("MERI_DIP"))


def test_adding_to_a_position_accrues_the_old_size_first():
    b = _bought("NRTH", "NRTH_UN", 20, day=0)
    cash0 = b.cash
    ok, msg = b.execute("NRTH", "NRTH_UN", "buy", 20, day=100)
    assert ok, msg
    b.accrue(200)
    r = get_case("NRTH").tranche("NRTH_UN").cash_coupon
    carry = b.cash - cash0 - b.fills[-1].cash         # everything but the purchase
    assert carry == pytest.approx((20 * 100 + 40 * 100) * r / DAY_COUNT)
