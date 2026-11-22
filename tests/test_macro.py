"""The weather, as rules.

Two properties matter more than the rest and the file is arranged around them.

The first is that **cycle zero is exactly the game that existed before there was a
cycle**. The macro layer was added to fifty-four cases whose prices were written by hand,
and if it moved any of them on day one it would have silently rewritten every case in the
library. Every adjustment is multiplicative around zero, and the tests below hold that.

The second is that it is **derived, never stored**. A campaign five months old has a full
macro history the moment it loads, because the state is a pure function of the week and
the seed. Nothing is migrated and nothing can drift out of sync with the save.
"""
from __future__ import annotations

import json

import pytest

from situations.library import case_ids, get_case
from situations.macro import (BASE_SPREADS, CYCLE_BETA, DISTRESSED, RATINGS, Macro,
                              MacroPath, at_week, cycle_beta, path, rating_for, rating_of)
from situations.procedural import universe

ALL_CASES = [get_case(c) for c in case_ids()] + list(universe(20270111, 48))


# ----------------------------------------------------------- cycle zero changes nothing
def test_week_zero_is_exactly_neutral():
    """The campaign opens on a flat market, so nothing a case author wrote is overridden."""
    assert at_week(0).cycle == 0.0


def test_a_flat_cycle_leaves_every_price_where_the_author_put_it():
    from analysis.portfolio import Book
    b = Book()
    b.macro = at_week(0)
    for s in ALL_CASES[:16]:
        for t in s.tranches:
            assert b.quote(s, t.id) == (t.bid, t.ask), f"{s.id} {t.id} moved at cycle zero"


def test_a_book_with_no_macro_at_all_is_the_old_behaviour():
    """Every test written before this layer existed constructs a Book with no cycle."""
    from analysis.portfolio import Book
    b = Book()
    assert b.macro is None
    s = ALL_CASES[0]
    assert b.quote(s, s.tranches[0].id) == (s.tranches[0].bid, s.tranches[0].ask)


def test_the_curve_at_cycle_zero_matches_the_table_the_game_always_used():
    """bondmath's static TREASURY is what every displayed spread was measured against."""
    from credit.bondmath import treasury_yield
    m = at_week(0)
    for years in (2, 5, 10, 30):
        assert m.yield_at(years) == pytest.approx(treasury_yield(years), abs=0.0007), years


# --------------------------------------------------------------------- prices now move
def test_a_shut_market_marks_paper_down_and_a_wide_one_marks_it_up():
    from analysis.portfolio import Book
    s = get_case("CALD")
    t = s.tranches[1]
    b = Book()
    b.macro = Macro(0, 0.0395, -0.70)
    shut = b.quote(s, t.id)
    b.macro = Macro(0, 0.0395, 0.70)
    wide = b.quote(s, t.id)
    assert shut[0] < t.bid < wide[0]
    # And by an amount that is a move rather than a rounding step.
    assert t.bid - shut[0] > 4.0


def test_the_bid_ask_widens_as_the_market_shuts():
    """Waiting for a better level in a bad market costs you twice."""
    from analysis.portfolio import Book
    s = get_case("CALD")
    t = s.tranches[1]
    b = Book()
    b.macro = Macro(0, 0.0395, 0.0)
    calm = b.quote(s, t.id)
    b.macro = Macro(0, 0.0395, -0.70)
    stressed = b.quote(s, t.id)
    assert (stressed[1] - stressed[0]) > (calm[1] - calm[0]) * 1.5


def test_a_cyclical_name_moves_more_than_a_defensive_one():
    assert cycle_beta("Oil and gas production") > cycle_beta("Healthcare services")
    m = Macro(0, 0.0395, -0.5)
    assert m.price_factor("Oil and gas production") < m.price_factor("Healthcare services")


def test_every_sector_in_the_universe_has_a_beta():
    """A sector that falls through to the default is a sector nobody calibrated."""
    missing = {s.sector for s in ALL_CASES} - set(CYCLE_BETA)
    assert not missing, f"no cycle beta for {sorted(missing)}"


def test_debt_is_never_marked_above_par():
    from analysis.portfolio import Book
    b = Book()
    b.macro = Macro(0, 0.0395, 1.2)
    for s in ALL_CASES[:20]:
        for t in s.tranches:
            assert b.quote(s, t.id)[1] <= 100.0, f"{s.id} {t.id} marked over par"


# --------------------------------------------------------------------- the path
def test_the_same_seed_gives_the_same_weather():
    a, b = MacroPath(99), MacroPath(99)
    assert [x.cycle for x in a.history(300, 300)] == [x.cycle for x in b.history(300, 300)]
    assert MacroPath(100).at(200).cycle != a.at(200).cycle


def test_the_path_is_a_cycle_and_not_a_drift():
    """It has to spend real time in both states, or it is weather that never changes."""
    import statistics
    cy = [path().at(w).cycle for w in range(521)]
    assert min(cy) < -0.4, "the market never shuts"
    assert max(cy) > 0.4, "the market is never wide open"
    assert abs(statistics.fmean(cy)) < 0.25, "it drifts rather than cycling"


def test_every_state_of_the_market_is_reachable():
    seen = {path().at(w).weather[0] for w in range(521)}
    assert {"Shut", "Tightening", "Normal", "Open", "Wide open"} <= seen


def test_reading_past_the_end_of_the_path_does_not_explode():
    assert at_week(10_000).cycle == at_week(1040).cycle
    assert at_week(-5).cycle == at_week(0).cycle


def test_nothing_about_the_macro_is_written_to_the_save():
    """Derived, so an old campaign gets a history for free and none of it can drift."""
    from career.model import Career
    d = Career().to_dict()
    blob = str(d).lower()
    for word in ("macro", "cycle", "policy", "spread_grid"):
        assert word not in blob, f"the save carries {word}"


# --------------------------------------------------------------------- spreads
def test_spreads_widen_down_the_stack():
    m = at_week(0)
    grid = [m.spread(r) for r in RATINGS]
    assert grid == sorted(grid), "a better rating pays more than a worse one"


def test_high_yield_is_more_cycle_sensitive_than_investment_grade():
    """CCC gaps in a drawdown while AA barely notices. A flat multiplier would miss that."""
    calm, bad = Macro(0, 0.0395, 0.0), Macro(0, 0.0395, -0.6)
    ig = bad.spread("AA") / calm.spread("AA")
    hy = bad.spread("CCC") / calm.spread("CCC")
    assert hy > ig * 1.5


def test_a_tight_market_never_implies_credit_risk_has_stopped_existing():
    best = Macro(0, 0.0395, 1.2)
    for r in RATINGS:
        assert best.spread(r) >= BASE_SPREADS[r] * 0.34


# --------------------------------------------------------------------- ratings
def test_the_rating_actually_discriminates_across_this_universe():
    """The point of the recalibration. On the published agency scale 51 of 54 were CCC,
    which is true and useless: a grid that cannot tell the names apart is decoration."""
    import collections
    got = collections.Counter(rating_of(s) for s in ALL_CASES)
    assert len(got) >= 5, f"only {len(got)} distinct ratings across 54 names"
    assert max(got.values()) <= len(ALL_CASES) * 0.4, "one bucket holds most of the screen"


def test_every_name_lands_on_the_distressed_part_of_the_scale():
    """Nothing in this universe is investment grade, and the screen should not pretend."""
    for s in ALL_CASES:
        assert rating_of(s) in DISTRESSED, f"{s.id} rated {rating_of(s)}"


def test_more_leverage_is_never_a_better_rating():
    order = {r: i for i, r in enumerate(RATINGS)}
    prev = -1
    for lev in (6.0, 7.0, 8.0, 10.0, 13.0, 16.0, 22.0):
        i = order[rating_for(lev, 1.2)]
        assert i >= prev, f"{lev}x rated better than the turn below it"
        prev = i


def test_thin_cover_notches_down_and_good_cover_notches_up():
    order = {r: i for i, r in enumerate(RATINGS)}
    assert order[rating_for(10.0, 0.5)] > order[rating_for(10.0, 1.2)]
    assert order[rating_for(10.0, 2.0)] < order[rating_for(10.0, 1.2)]


# --------------------------------------------------------------------- the line
def test_the_macro_knows_nothing_about_any_resolution():
    """Same rule as everywhere else: public market data, never the answer."""
    import ast
    import pathlib
    src = pathlib.Path("situations/macro.py").read_text()
    tree = ast.parse(src)
    for node in ast.walk(tree):
        if isinstance(node, (ast.Module, ast.FunctionDef, ast.ClassDef)):
            if (node.body and isinstance(node.body[0], ast.Expr)
                    and isinstance(node.body[0].value, ast.Constant)
                    and isinstance(node.body[0].value.value, str)):
                node.body.pop(0)
    code = ast.unparse(tree).lower()
    for word in ("fulcrum", "hidden", "recovery", "resolution", "waterfall", "lme"):
        assert word not in code, f"the macro layer computes with {word}"


def test_the_screen_never_shows_the_cohort_as_an_answer():
    import json
    import web.server as S
    from web.terminal import render
    g = S.Game()
    for cid in ("CALD", "PINE", "HALC"):
        g.career.knowledge.unlocked = {cid: ["screened"]}
        blob = json.dumps(render(g, "DES", cid)).lower()
        for secret in ("fulcrum", "uptier", "drop-down", "recovers at"):
            assert secret not in blob, f"{cid}: the cohort block leaks {secret}"


# ------------------------------------------------- the screen and the fill must agree
#
# The test this file should have had from the start. The macro layer marked prices for
# the book — fills, NAV, P&L — while every screen went on printing the case author's
# anchor, so in an ordinary friendly market TRAD showed 41.00 and the book filled at
# 43.64. The suite passed throughout, because the screens were only ever exercised at a
# flat cycle, which is exactly the one case where anchor and mark agree by construction.
# A test count is not coverage. Every test below runs at a cycle that is not zero.
def _at_cycle(cycle):
    import web.server as S
    from situations.macro import Macro
    g = S.Game()
    g.career.knowledge.unlocked = {"CALD": ["screened", "filings", "capstruct", "comps"]}
    g.career.book.macro = Macro(0, 0.0395, cycle)
    return g


def _rows(screen, kind="table"):
    return [b for b in screen["blocks"] if b["type"] == kind]


@pytest.mark.parametrize("cycle", [-0.70, -0.25, 0.30, 0.65])
def test_the_order_ticket_prints_the_price_the_book_fills_at(cycle):
    from web.terminal import render
    g = _at_cycle(cycle)
    s = g.world.case("CALD")
    ticket = _rows(render(g, "TRAD", "CALD"))[0]
    by_name = {str(r[1][0]): (str(r[2][0]), str(r[3][0])) for r in ticket["rows"]}
    for t in s.tranches:
        shown = by_name.get(t.name[:30])
        assert shown, f"{t.name} missing from the ticket"
        bid, ask = g.career.book.quote(s, t.id)
        assert (float(shown[0]), float(shown[1])) == (bid, ask), (
            f"at cycle {cycle} the ticket shows {shown} and the book fills at {bid}/{ask}")


@pytest.mark.parametrize("cycle", [-0.55, 0.45])
def test_the_screening_card_quotes_the_same_price_as_the_ticket(cycle):
    from web.terminal import _cheapest, _px, render
    g = _at_cycle(cycle)
    s = g.world.case("CALD")
    cheap = _cheapest(g, s)
    bid, ask = _px(g, s, cheap.id)
    blob = json.dumps(render(g, "DES", "CALD"))
    assert f"{bid:.1f} / {ask:.1f}" in blob, (
        f"the screening card does not quote {bid:.1f}/{ask:.1f} at cycle {cycle}")


@pytest.mark.parametrize("cycle", [-0.6, 0.5])
def test_the_capital_structure_analytics_run_off_the_marked_price(cycle):
    """A yield computed on a price nobody can trade at is arithmetic, not analysis."""
    from credit.bondmath import tranche_analytics
    from web.terminal import _px, render
    g = _at_cycle(cycle)
    s = g.world.case("CALD")
    blob = json.dumps(render(g, "CAP", "CALD"))
    for t in s.tranches:
        bid, ask = _px(g, s, t.id)
        assert f"{bid:.2f}/{ask:.2f}" in blob, f"{t.name} not quoted at the mark"
        a = tranche_analytics(t, price=(bid + ask) / 2, macro=g.career.book.macro)
        if a.spread_bp and a.spread_bp < 2000:
            assert f"{a.spread_bp:.0f}" in blob


@pytest.mark.parametrize("cycle", [-0.5, 0.4])
def test_market_implied_value_moves_with_the_market(cycle):
    """It is the one row on the football field that is supposed to be today's price."""
    from analysis.metrics import market_implied_ev
    g = _at_cycle(cycle)
    s = g.world.case("CALD")
    anchored = market_implied_ev(s)
    marked = market_implied_ev(s, g.career.book)
    assert marked != pytest.approx(anchored, rel=0.01)
    blob = json.dumps(render_val(g))
    assert f"{marked:,.0f}" in blob, "VAL still values against yesterday's prices"


def render_val(g):
    from web.terminal import render
    return render(g, "VAL", "CALD")


def test_the_cheapest_paper_is_cheapest_at_today_s_price():
    """In a shut market the cheapest thing on the screen is whatever the cycle hit hardest."""
    from web.terminal import _cheapest, _px
    g = _at_cycle(-0.8)
    s = g.world.case("CALD")
    cheap = _cheapest(g, s)
    assert _px(g, s, cheap.id)[0] == min(_px(g, s, t.id)[0] for t in s.tranches)


# ------------------------------------------- every price on a screen, not just one of them
#
# The CAP test above asserts the marked price appears *somewhere* on the screen. The
# analytics table satisfied it, while the table directly above it printed the author's
# anchor for the same tranche: at a cycle of +0.37 CALD's term loan read 85.2 in one table
# and 90.98/92.48 in the next. A test for presence cannot catch a second copy. These
# assert that every printed price is the mark, which is the property that matters.
@pytest.mark.parametrize("cycle", [-0.6, 0.5])
def test_every_price_on_the_capital_structure_is_the_marked_price(cycle):
    from web.terminal import _pxmid, render
    g = _at_cycle(cycle)
    s = g.world.case("CALD")
    top = _rows(render(g, "CAP", "CALD"))[0]
    by_name = {str(r[0][0]): r for r in top["rows"]}
    for t in s.tranches:
        row = by_name[t.name[:30]]
        mid = _pxmid(g, s, t.id)
        assert float(row[3][0]) == pytest.approx(mid, abs=0.051), (
            f"{t.name}: CAP prints {row[3][0]} and the book marks {mid:.2f}")
        assert float(row[4][0].replace(",", "")) == pytest.approx(
            t.amount * mid / 100, abs=0.51), f"{t.name}: market value off the anchor"


@pytest.mark.parametrize("cycle", [-0.6, 0.5])
def test_the_office_board_quotes_the_marked_price(cycle):
    from web.terminal import _pxmid
    g = _at_cycle(cycle)
    for row in g.state()["screen"]:
        s = g.world.case(row["id"])
        want = min(_pxmid(g, s, t.id) for t in s.tranches)
        assert row["px"] == pytest.approx(round(want, 1), abs=0.051), (
            f"{row['id']}: the board shows {row['px']}, the book marks {want:.2f}")


@pytest.mark.parametrize("cycle", [0.3, 0.5])
def test_the_cohort_spread_is_what_the_quoted_price_pays(cycle):
    """'THIS PAPER PAYS' sat two rows below a marked price and was computed on the anchor."""
    from credit.bondmath import tranche_analytics, yield_is_meaningful
    from web.terminal import _cheapest, _pxmid, render
    g = _at_cycle(cycle)
    hits = 0
    for cid in ("NRTH", "HALC", "CALD", "PINE"):
        g.career.knowledge.unlock(cid, "screened")
        s = g.world.case(cid)
        cheap = _cheapest(g, s)
        m = g.career.book.macro
        marked = tranche_analytics(cheap, price=_pxmid(g, s, cheap.id), macro=m)
        anchor = tranche_analytics(cheap, macro=m)
        if not yield_is_meaningful(marked) or abs(marked.spread_bp - anchor.spread_bp) < 5:
            continue
        hits += 1
        from tests.test_density import walk
        cards = [c for b in walk(render(g, "DES", cid)["blocks"]) if b["type"] == "readout"
                 for c in b["cards"]]
        pays = next(c for c in cards if c["label"] == "THIS PAPER PAYS")
        assert pays["value"] == f"{marked.spread_bp:,.0f}bp", (
            f"{cid}: card says {pays['value']}, the quoted price pays {marked.spread_bp:,.0f}bp")
    assert hits, "no case where the anchor and the mark give different spreads; widen the cycle"


# ------------------------------------------------------------------- the view outside
#
# The office window drew one fixed night for the life of the project while the market
# under the names went through whole cycles. The sky now carries the cycle: the same five
# words MACRO prints, each with one sky, from one property, so the window and the screen
# cannot describe two different markets.
def test_every_state_of_the_market_has_one_sky_and_they_order_with_the_cycle():
    from situations.macro import SKIES, Macro
    order = ["clear", "fair", "cloud", "rain", "storm"]
    assert set(SKIES.values()) == set(order)
    seen = []
    for c in (0.9, 0.3, 0.0, -0.3, -0.9):
        m = Macro(0, 0.0395, c)
        assert m.sky == SKIES[m.weather[0]]
        seen.append(order.index(m.sky))
    assert seen == sorted(seen) and len(set(seen)) == 5, "a worse market is never a better sky"


@pytest.mark.parametrize("week", [0, 40, 90, 160])
def test_the_office_window_and_macro_describe_the_same_market(week):
    """Moved the way the game moves it: the calendar, then the book re-marked."""
    import web.server as S
    from web.terminal import render
    g = S.Game()
    g.career.clock.world_day = week * 7
    g.world.mark_book(g.career)
    st = g.state()
    m = g.world.macro(g.career)
    assert st["market"]["word"] == m.weather[0] and st["market"]["sky"] == m.sky
    assert m.weather[0] in json.dumps(render(g, "MACRO", None))


def test_the_sky_actually_changes_over_a_campaign():
    """A window that shows one sky for ten years is the bug this replaced."""
    from situations.macro import at_week
    assert len({at_week(w).sky for w in range(0, 520)}) >= 4
