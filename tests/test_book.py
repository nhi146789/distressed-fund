"""Trading, P&L and scoring."""
import pytest

from analysis.portfolio import Book, GROSS_LIMIT, SHORT_LIMIT, SINGLE_NAME_LIMIT, START_NAV
from analysis.scorecard import CaseWork, ebitda_band, lme_truth, overall, score_case
from situations.library import get_case


@pytest.fixture
def book():
    return Book()


def test_starts_flat_with_cash(book):
    assert book.cash == START_NAV
    assert book.nav() == pytest.approx(START_NAV)
    assert book.gross() == 0


def test_buy_then_mark(book):
    ok, msg = book.execute("NRTH", "NRTH_UN", "buy", 20)
    assert ok, msg
    pos = book.positions[("NRTH", "NRTH_UN")]
    assert pos.face == 20
    s = get_case("NRTH")
    assert pos.avg_price >= s.tranche("NRTH_UN").ask      # you pay the offer plus impact
    assert book.cash < START_NAV


def test_you_pay_the_spread_both_ways(book):
    book.execute("NRTH", "NRTH_UN", "buy", 10)
    entry = book.positions[("NRTH", "NRTH_UN")].avg_price
    ok, _ = book.execute("NRTH", "NRTH_UN", "sell", 10)
    assert ok
    assert book.nav() < START_NAV, "a round trip must cost money"
    assert entry > get_case("NRTH").tranche("NRTH_UN").bid


def test_size_moves_the_price(book):
    small = book.fill_price(get_case("PINE"), "PINE_2L", "buy", 5)
    large = book.fill_price(get_case("PINE"), "PINE_2L", "buy", 120)
    assert large > small


def test_cannot_short_what_cannot_be_borrowed(book):
    ok, msg = book.execute("MERI", "MERI_DIP", "sell", 10)
    assert not ok and "borrow" in msg.lower()


def test_gross_limit_is_enforced(book):
    ok, msg = book.execute("NRTH", "NRTH_SN", "buy", 10_000)
    assert not ok
    assert "cash" in msg.lower() or "gross" in msg.lower()


def test_single_name_limit_is_enforced(book):
    placed = 0.0
    for _ in range(12):
        ok, _ = book.execute("NRTH", "NRTH_SN", "buy", 20)
        if not ok:
            break
        placed += 20
    assert book.case_exposure("NRTH") <= SINGLE_NAME_LIMIT * book.nav() + 1e-6


def test_short_limit_is_enforced(book):
    for _ in range(20):
        ok, _ = book.execute("TAMA", "TAMA_TL", "sell", 25)
        if not ok:
            break
    assert book.short_exposure() <= SHORT_LIMIT * book.nav() + 1e-6


def test_resolution_pays_the_hidden_price(book):
    book.execute("NRTH", "NRTH_UN", "buy", 30)
    rec = book.resolve("NRTH")
    assert rec["path"] == "recovers"
    assert rec["pnl"] > 0, "buying the trough and holding to recovery should make money"
    assert book.positions[("NRTH", "NRTH_UN")].face == 0


def test_shorting_a_zero_makes_money(book):
    book.execute("CALD", "CALD_UN", "sell", 20)
    rec = book.resolve("CALD")
    assert rec["pnl"] > 0


def test_joining_the_group_changes_the_outcome():
    a, b = Book(), Book()
    a.execute("HALC", "HALC_TL", "buy", 40)
    b.execute("HALC", "HALC_TL", "buy", 40)
    a.joined_group["HALC"] = True
    ra, rb = a.resolve("HALC"), b.resolve("HALC")
    assert ra["pnl"] > rb["pnl"], "participants should do better than excluded lenders"


def test_halcyon_loses_money_long_either_way():
    """The pool is 39 cents. Buying at 72 is a loss whichever side of the group you are on."""
    for joined in (True, False):
        bk = Book()
        bk.execute("HALC", "HALC_TL", "buy", 40)
        bk.joined_group["HALC"] = joined
        assert bk.resolve("HALC")["pnl"] < 0


def test_resolving_twice_is_idempotent(book):
    book.execute("NRTH", "NRTH_SN", "buy", 10)
    first = book.resolve("NRTH")
    nav_after = book.nav()
    second = book.resolve("NRTH")
    assert first is second
    assert book.nav() == pytest.approx(nav_after)


def test_cannot_trade_a_resolved_case(book):
    book.execute("NRTH", "NRTH_SN", "buy", 10)
    book.resolve("NRTH")
    ok, msg = book.execute("NRTH", "NRTH_SN", "buy", 10)
    assert not ok and "resolved" in msg.lower()


def test_cash_and_nav_are_consistent_after_a_full_cycle(book):
    book.execute("NRTH", "NRTH_UN", "buy", 25)
    book.execute("CALD", "CALD_UN", "sell", 15)
    book.resolve("NRTH")
    book.resolve("CALD")
    assert book.nav() == pytest.approx(book.cash)


# ---------------------------------------------------------------- scoring
def test_ebitda_band_brackets_the_house_number():
    for cid in ("CALD", "HALC"):
        lo, hi = ebitda_band(cid)
        h = get_case(cid).ltm.honest_ebitda
        assert lo < h < hi
        assert get_case(cid).ltm.adjusted_ebitda > hi, "management's number should fail the band"


def test_lme_truth_matches_the_resolution_path():
    assert "uptier" in lme_truth("HALC")
    assert "dropdown" in lme_truth("CALD")
    assert "double_dip" in lme_truth("TAMA")
    assert lme_truth("NRTH") == set()


def test_score_rewards_doing_the_work(book):
    book.execute("NRTH", "NRTH_UN", "buy", 25)
    book.resolve("NRTH")
    lazy = CaseWork("NRTH")
    careful = CaseWork("NRTH", steps_done={"s1", "s2", "s3a", "s3b", "s3c", "s4", "s5", "s6", "s7"},
                       fulcrum_call="NONE", ebitda_call=get_case("NRTH").ltm.honest_ebitda,
                       lme_calls=set(), recommendation="long")
    assert score_case(book, careful).points > score_case(book, lazy).points


def test_hints_cost_points(book):
    book.execute("NRTH", "NRTH_UN", "buy", 25)
    book.resolve("NRTH")
    clean = CaseWork("NRTH", steps_done={"s1"}, recommendation="long")
    helped = CaseWork("NRTH", steps_done={"s1"}, recommendation="long", hints_used=4)
    assert score_case(book, helped).points < score_case(book, clean).points


def test_points_are_bounded(book):
    for cid in ("NRTH", "HALC"):
        book2 = Book()
        book2.execute(cid, get_case(cid).tranches[0].id, "buy", 20)
        book2.resolve(cid)
        for w in (CaseWork(cid), CaseWork(cid, steps_done={s for s in
                  ("s1", "s2", "s3a", "s3b", "s3c", "s4", "s5", "s6", "s7")},
                  fulcrum_call=get_case(cid).hidden.fulcrum_id or "NONE",
                  ebitda_call=get_case(cid).ltm.honest_ebitda,
                  lme_calls=lme_truth(cid), recommendation="long")):
            assert 0 <= score_case(book2, w).points <= 100


def test_overall_summarises_closed_cases(book):
    book.execute("NRTH", "NRTH_UN", "buy", 25)
    book.resolve("NRTH")
    works = {"NRTH": CaseWork("NRTH", steps_done={"s1", "s2"}, recommendation="long")}
    o = overall(book, works)
    assert o.cases_closed == 1
    assert o.win_rate == 1.0
    assert o.grade in "ABCDF"
    assert o.strengths or o.weaknesses


def test_overall_handles_an_empty_book(book):
    o = overall(book, {})
    assert o.cases_closed == 0
    assert o.nav == pytest.approx(START_NAV)


def test_cannot_trade_after_committing(book):
    book.execute("CALD", "CALD_TL", "buy", 20)
    book.committed["CALD"] = True
    ok, msg = book.execute("CALD", "CALD_TL", "buy", 20)
    assert not ok and "committed" in msg.lower()
