"""The charts: a trade, the book and the index, day by day.

A line on a chart is a claim about every day it crosses, so each one is tied back to the
engine: a closed case ends at exactly the P&L the book booked, an open one at what the
book would mark it at today, every mark is `Book.quote`'s, and the duel facts are worked
by hand.
"""
import ast
import inspect
import json

import pytest

import analysis.paths as P
from analysis.benchmark import DAYS_PER_WEEK, ks_pme, leg_value, level
from analysis.paths import book_path, case_path, duel, mark_history, mark_mid
from analysis.portfolio import Book
from situations.library import get_case
from situations.macro import at_week


def _book():
    b = Book()
    b.macro = at_week(0)
    assert b.execute("NRTH", "NRTH_UN", "buy", 20, day=0)[0]
    assert b.execute("CALD", "CALD_TL", "sell", 10, day=60)[0]
    assert b.execute("NRTH", "NRTH_UN", "sell", 5, day=120)[0]
    return b


def test_a_closed_case_ends_at_exactly_its_pnl():
    b = _book()
    rec = b.resolve("NRTH", day=300)
    p = case_path(b, "NRTH", today=500)
    assert p["days"][0] == 0 and p["days"][-1] == 300
    assert p["you"][-1] == pytest.approx(rec["pnl"])


def test_an_open_case_ends_at_what_the_book_marks_it_at_today():
    b = _book()
    today = 500
    b.macro = at_week(today // DAYS_PER_WEEK)
    assert abs(b.macro.cycle) > 0.1
    p = case_path(b, "CALD", today=today)
    pos = b.positions[("CALD", "CALD_TL")]
    bid, ask = b.quote(get_case("CALD"), "CALD_TL")
    cash = sum(a for _d, a in b.flows["CALD"])
    assert p["days"][-1] == today
    assert p["you"][-1] == pytest.approx(cash + leg_value("CALD_TL", pos.face, pos.avg_price,
                                                          (bid + ask) / 2))
    # a short gets the price move back: the mark falling must raise the line
    assert pos.face < 0


def test_every_mark_is_the_books_quote_at_that_week():
    s = get_case("CALD")
    for day in (0, 137, 500, 1210):
        b = Book()
        b.macro = at_week(day // DAYS_PER_WEEK)
        bid, ask = b.quote(s, "CALD_TL")
        assert mark_mid(s, "CALD_TL", day) == pytest.approx((bid + ask) / 2)
    h = mark_history(s, "CALD_TL", 503)
    assert h[-1][0] == 503 and len(h) == 27
    assert len({round(m, 4) for _d, m in h}) > 3, "a non-zero cycle moves the mark"


def test_the_index_line_ends_behind_you_exactly_when_pme_says_you_won():
    b = _book()
    b.resolve("NRTH", day=300)
    p = case_path(b, "NRTH", today=500)
    flows = b.flows["NRTH"]
    pme = ks_pme(flows, level)
    gap = p["you"][-1] - p["index"][-1]
    end = level(300)
    assert gap == pytest.approx(sum(a * end / level(d) for d, a in flows))
    assert (gap > 0) == (pme > 1)


def test_the_book_line_is_the_sum_of_its_cases():
    b = _book()
    b.resolve("NRTH", day=300)
    bp = book_path(b, 500)
    n, c = case_path(b, "NRTH", today=500), case_path(b, "CALD", today=500)
    assert bp["you"][-1] == pytest.approx(n["you"][-1] + c["you"][-1])
    assert bp["index"][-1] == pytest.approx(n["index"][-1] + c["index"][-1])
    assert bp["left_out"] == 0


def test_a_case_traded_before_the_trail_is_not_drawn():
    b = _book()
    b.trail.pop("CALD")
    assert case_path(b, "CALD", today=500) is None
    assert book_path(b, 500)["left_out"] == 1
    u = Book()
    u.execute("NRTH", "NRTH_UN", "buy", 20)
    assert case_path(u, "NRTH", today=10) is None


def test_the_trail_survives_a_save():
    b = _book()
    r = Book.from_dict(json.loads(json.dumps(b.to_dict())))
    assert r.trail == b.trail
    assert case_path(r, "CALD", today=400) == case_path(b, "CALD", today=400)


def test_a_long_series_is_thinned_but_keeps_every_trade_day():
    b = _book()
    p = case_path(b, "CALD", today=1500)
    assert len(p["days"]) <= P.MAX_POINTS + 5
    assert 60 in p["days"] and p["days"][-1] == 1500


def test_duel_facts_on_a_hand_worked_race():
    p = {"days": [0, 1, 2, 3, 4], "you": [0, -2, 1, 3, -1], "index": [0, 0, 0, 1, 0]}
    d = duel(p)
    assert d["ahead"] == -1
    assert d["lead_changes"] == 2                 # behind on day 1, ahead on 2, behind on 4
    assert d["worst"] == (1, -2) and d["best"] == (3, 3)
    assert d["widest"] == (3, 2) and d["deepest"] == (1, -2)


def test_the_paths_read_public_inputs_only():
    tree = ast.parse(inspect.getsource(P))
    names = {n.attr for n in ast.walk(tree) if isinstance(n, ast.Attribute)}
    names |= {n.id for n in ast.walk(tree) if isinstance(n, ast.Name)}
    for banned in ("hidden", "final_prices", "participated_bonus", "excluded_penalty",
                   "equity_final", "fulcrum_id"):
        assert banned not in names, banned


# --------------------------------------------------------------------------- the screens
def _game():
    import web.server as S
    g = S.Game()
    g.career._book = _book()
    g.career.book.resolve("NRTH", day=300)
    g.career.clock.world_day = 500
    g.career.book.macro = at_week(100)
    return g


def _charts(screen):
    return [b for b in screen["blocks"] if b["type"] == "linechart"]


def test_dbrf_and_perf_draw_you_against_the_index():
    from web.terminal import render
    g = _game()
    for fn, cid, want in (("DBRF", "NRTH", case_path(g.career.book, "NRTH", today=500)),
                          ("PERF", None, book_path(g.career.book, 500))):
        ch = _charts(render(g, fn, cid))
        assert len(ch) == 1, fn
        you, idx = ch[0]["series"]
        assert (you["label"], idx["label"]) == ("YOU", "INDEX")
        assert you["s"][-1] == pytest.approx(want["you"][-1])
        assert idx["s"][-1] == pytest.approx(want["index"][-1])
    marks = _charts(render(g, "DBRF", "NRTH"))[0]["marks"]
    assert [m["label"] for m in marks] == ["B", "S"]


def test_the_tape_on_trad_ends_at_the_price_on_the_ticket():
    from web.terminal import _pxmid, render
    g = _game()
    s = g.world.case("CALD")
    ch = _charts(render(g, "TRAD", "CALD"))
    assert len(ch) == 1
    first = ch[0]["series"][0]
    assert first["s"][-1] == pytest.approx(_pxmid(g, s, "CALD_TL"))
    assert ch[0]["ref"]["v"] == pytest.approx(g.career.book.positions[("CALD", "CALD_TL")].avg_price)


def test_between_trades_the_line_holds_what_you_held_then():
    """After selling 5 of 20 on day 120, day 200 is cash so far plus 15 at that day's mark."""
    b = _book()
    p = case_path(b, "NRTH", today=200)
    assert p["days"][-1] == 200
    cash = sum(a for d, a in b.flows["NRTH"] if d <= 200)
    pos = b.positions[("NRTH", "NRTH_UN")]
    assert pos.face == pytest.approx(15)
    want = cash + leg_value("NRTH_UN", 15, pos.avg_price, mark_mid(get_case("NRTH"), "NRTH_UN", 200))
    assert p["you"][-1] == pytest.approx(want)


def test_a_thinned_grid_still_lands_on_every_trade():
    b = _book()
    p = case_path(b, "NRTH", today=1500)
    assert 120 in p["days"]


def test_a_trail_that_starts_after_the_first_trade_is_not_drawn():
    b = _book()
    b.trail["NRTH"] = b.trail["NRTH"][1:]
    assert case_path(b, "NRTH", today=500) is None


def test_a_case_adds_nothing_to_the_book_before_its_first_trade():
    b = _book()
    bp = book_path(b, 500)
    n = P._Case(b, "NRTH", 20270111, 500)
    early = [(d, y) for d, y in zip(bp["days"], bp["you"]) if 0 < d < 60]
    assert early
    for d, y in early:
        assert y == pytest.approx(n.at(d)[0])
