"""The pictures on the screens draw the engine's numbers, and only public ones.

One test per drawn block, each anchored to `analysis`/`credit` rather than to the block's
own arithmetic: MAT's wall to `maturity_ladder` and `Situation.liquidity`, CAP's stack to
`capital_structure` and `market_implied_ev` at a non-zero cycle, COV's shading to the
covenant schedule's own verdicts, NEWS's line to `mark_mid` with only items already out,
DOCS's group to the document's flags. And every block a screen emits has a renderer.
"""
from __future__ import annotations

import re
from pathlib import Path

import pytest

from analysis.covenants import summary
from analysis.metrics import capital_structure, market_implied_ev, maturity_ladder
from analysis.paths import mark_mid
from situations.library import CASES, get_case
from situations.macro import path as macro_path
from tests.test_density import walk

ROOT = Path(__file__).resolve().parents[1]
IDS = [s.id for s in CASES]


@pytest.fixture(scope="module")
def g():
    from web import server
    game = server.Game()
    for cid in IDS:
        for k in ("capstruct", "docs", "filings", "model"):
            game.career.knowledge.unlock(cid, k)
    return game


@pytest.fixture
def stressed(g):
    """The book marked to the most stressed week on the path, so a mark is not an anchor."""
    old = g.career.book.macro
    weeks = macro_path(g.world.seed)._weeks
    g.career.book.macro = min(weeks, key=lambda m: m.cycle)
    assert g.career.book.macro.cycle < -0.2
    yield g
    g.career.book.macro = old


def _blocks(g, screen, cid, kind):
    from web.terminal import render
    return [b for b in walk(render(g, screen, cid)["blocks"]) if b["type"] == kind]


# ------------------------------------------------------------------------------ MAT
@pytest.mark.parametrize("cid", IDS)
def test_the_maturity_wall_is_the_ladder_by_year_against_liquidity(g, cid):
    s = get_case(cid)
    (b,) = _blocks(g, "MAT", cid, "chart")
    ml = maturity_ladder(s)
    bars = b["series"][0]
    drawn = {x: v for x, v in zip(b["x"], bars["v"]) if v is not None}
    assert sum(drawn.values()) == pytest.approx(float(ml["Amount $M"].sum()))
    for _, r in ml.iterrows():
        m = str(r["Matures"])
        x = m[-4:] if m[-4:].isdigit() else ("Revolver" if m == "Revolving" else "Now")
        assert x in drawn, (cid, m)
    assert b["refs"][0]["v"] == pytest.approx(s.liquidity)
    # red only where it means something: due inside eighteen months and more than liquidity
    for x, v, c in zip(b["x"], bars["v"], bars["c"]):
        if c == "r" and x != "Now":
            soon = ml[[str(m).endswith(x) for m in ml["Matures"]]]["Months"].min()
            assert soon < 18 and v > s.liquidity, (cid, x)


# ------------------------------------------------------------------------------ CAP
@pytest.mark.parametrize("cid", IDS)
def test_the_stack_is_the_capital_structure_at_the_mark(stressed, cid):
    g, s = stressed, get_case(cid)
    (b,) = _blocks(g, "CAP", cid, "stack")
    cs = capital_structure(s, book=g.career.book)
    cs = cs[~cs["Tranche"].astype(str).str.startswith("Less")]
    assert [c["name"] for c in b["claims"]] == list(cs["Tranche"].astype(str))
    assert [c["face"] for c in b["claims"]] == pytest.approx(list(cs["Amount $M"]), abs=0.05)
    for c in b["claims"]:
        t = next((t for t in s.tranches if t.name == c["name"]), None)
        if t is None:
            assert c["mark"] is None
            continue
        bid, ask = g.career.book.quote(s, t.id)
        assert c["mark"] == pytest.approx((bid + ask) / 2, abs=0.006), (cid, t.id)
        assert c["mark"] != pytest.approx(t.mid, abs=0.006) or t.mid >= 99.9, \
            "the stack printed the anchor, not the mark"
    assert b["ev"]["v"] == pytest.approx(market_implied_ev(s, g.career.book), abs=0.06)


# ------------------------------------------------------------------------------ COV
@pytest.mark.parametrize("cid", IDS)
def test_the_headroom_shading_is_the_schedules_own_verdict(g, cid):
    s = get_case(cid)
    paths = _blocks(g, "COV", cid, "covpath")
    covs = [x for x in summary(s)
            if x.covenant.kind in ("maintenance", "springing") and x.covenant.key != "default"]
    if not covs:
        assert not paths
        return
    p, rows = paths[0], covs[0].rows
    reported = [pt for pt in p["points"] if pt["solid"]]
    assert [pt["status"] for pt in reported] == [r.status for r in rows]
    for pt in p["points"]:
        if pt["solid"]:
            continue
        lv = next(q["v"] for q in p["levels"] if q["x"] == pt["x"])
        failed = pt["v"] > lv if covs[0].covenant.direction == "max" else pt["v"] < lv
        assert (pt["status"] == "fail") == failed, (cid, pt["label"])


# ------------------------------------------------------------------------------ NEWS
@pytest.mark.parametrize("cid", IDS)
def test_the_news_chart_is_the_mark_with_only_what_is_out(g, cid):
    s = get_case(cid)
    old = g.career.clock.world_day
    g.career.clock.world_day = 60
    try:
        (b,) = _blocks(g, "NEWS", cid, "linechart")
    finally:
        g.career.clock.world_day = old
    arr = next(l.arrival_day for l in g.world.schedule() if l.case_id == cid)
    tid = next(t.id for t in s.tranches if t.name.startswith(b["series"][0]["label"]))
    for d, v in zip(b["days"], b["series"][0]["s"]):
        assert v == pytest.approx(mark_mid(s, tid, d, g.world.seed)), (cid, d)
    assert b["days"][-1] == 60
    out = {arr + n.day for n in s.news if 0 <= arr + n.day <= 60}
    assert {m["d"] for m in b["marks"]} == out
    assert all(m["d"] <= 60 for m in b["marks"]), "an item not yet out is on the chart"


# ------------------------------------------------------------------------------ DOCS
@pytest.mark.parametrize("cid", IDS)
def test_the_group_is_the_documents_own_flags(g, cid):
    s = get_case(cid)
    (b,) = _blocks(g, "DOCS", cid, "org")
    d = s.docs
    link = {(l["a"], l["b"]): l for l in b["links"]}
    trap = link[("r", "u")]
    assert (trap["c"] == "r") == bool(d.trapdoor)
    basket = link[("g", "u")]
    assert (basket["c"] == "r") == (d.unrestricted_basket > 0)
    if d.unrestricted_basket > 0:
        assert f"${d.unrestricted_basket:,.0f}M" in basket["label"]
    g_node = next(n for n in b["nodes"] if n["id"] == "g")
    assert (g_node["foot_c"] == "r") == (d.guarantor_release == "ceases_to_be_wholly_owned")


def test_the_group_is_not_drawn_before_the_document_is_read(g):
    from web.terminal import render
    saved = dict(g.career.knowledge.unlocked)
    g.career.knowledge.unlocked = {}
    try:
        out = render(g, "DOCS", "CALD")
    finally:
        g.career.knowledge.unlocked = saved
    assert not [b for b in walk(out["blocks"]) if b["type"] in ("org", "lmeview")]


# ------------------------------------------------------------------------------ all
def test_every_block_any_screen_emits_has_a_renderer(g):
    from web.terminal import SCREENS, render
    html = (ROOT / "web" / "index.html").read_text()
    drawable = set(re.findall(r"b\.type\s*===\s*'(\w+)'", html))
    seen = set()
    for key in SCREENS:
        for cid in ("CALD", "HALC"):
            try:
                out = render(g, key, cid)
            except Exception:
                continue
            seen |= {b["type"] for b in walk(out.get("blocks", []))}
    assert {"chart", "stack", "org", "covpath"} <= seen
    assert seen <= drawable, f"no renderer for {seen - drawable}"


# ------------------------------------------------------------------------------ CF
def _chart(g, screen, cid, title_part):
    return next(b for b in _blocks(g, screen, cid, "chart") if title_part in b["title"])


@pytest.mark.parametrize("cid", IDS)
def test_the_cash_bridge_is_fcf_build_step_by_step(g, cid):
    from analysis.metrics import fcf_build
    s = get_case(cid)
    b = _chart(g, "CF", cid, "FREE CASH FLOW")
    fb = [float(v) for v in fcf_build(s.years[-1])["$M"]]
    sr = b["series"][0]
    assert sr["v"] == pytest.approx(fb)
    # each step starts where the last one left off, and the walk lands on free cash flow
    run = sr["v"][0]
    for i in range(1, len(fb) - 1):
        assert sr["base"][i] == pytest.approx(run)
        run += sr["v"][i]
    assert run == pytest.approx(fb[-1], abs=0.05)
    assert sr["c"][-1] == ("g" if fb[-1] >= 0 else "r")


@pytest.mark.parametrize("cid", IDS)
def test_the_runway_spends_liquidity_at_the_tables_burn(g, cid):
    from analysis.metrics import liquidity_table
    s = get_case(cid)
    vals = liquidity_table(s)["$M / quarters"]
    burn = -float(vals["Quarterly free cash burn"])
    runs = [b for b in _blocks(g, "CF", cid, "chart") if "RUNWAY" in b["title"]]
    if burn <= 0:
        assert not runs
        return
    line = runs[0]["series"][0]["v"]
    assert line[0] == pytest.approx(float(vals["Total liquidity"]))
    assert line[1] == pytest.approx(max(0.0, line[0] - burn))


# ------------------------------------------------------------------------------ FA, QTR
@pytest.mark.parametrize("cid", IDS)
def test_the_fa_chart_is_the_three_years(g, cid):
    s = get_case(cid)
    b = _chart(g, "FA", cid, "EBITDA")
    rep, adj, mg = (sr["v"] for sr in b["series"])
    assert rep == pytest.approx([y.ebitda for y in s.years])
    assert adj == pytest.approx([y.adjusted_ebitda for y in s.years])
    assert mg == pytest.approx([100 * y.ebitda / y.revenue for y in s.years], abs=0.01)
    assert b["series"][2]["axis"] == 2


@pytest.mark.parametrize("cid", IDS)
def test_the_qtr_chart_is_the_eight_quarters(g, cid):
    from situations.reporting import quarters
    s = get_case(cid)
    b = _chart(g, "QTR", cid, "QUARTERS")
    qs = quarters(s)
    assert b["x"] == [q.label for q in qs]
    assert b["series"][0]["v"] == pytest.approx([q.revenue for q in qs])
    assert b["series"][1]["v"] == pytest.approx([q.margin * 100 for q in qs], abs=0.01)


# ------------------------------------------------------------------------------ FCST
@pytest.mark.parametrize("cid", IDS)
def test_the_forecast_chart_is_the_forecast_tables(g, cid):
    from analysis.metrics import ForecastAssumptions, forecast
    s = get_case(cid)
    b = _chart(g, "FCST", cid, "LEVERAGE")
    base = forecast(s, ForecastAssumptions(years=3, revenue_growth=-0.01, margin_change=0.0))
    down = forecast(s, ForecastAssumptions(years=3, revenue_growth=-0.07, margin_change=-0.02))
    assert b["series"][0]["v"] == pytest.approx(list(base["Net leverage"]))
    assert b["series"][1]["v"] == pytest.approx(list(down["Net leverage"]))
    sch = next((x for x in summary(s) if x.covenant.kind in ("maintenance", "springing")
                and x.covenant.metric == "total_net_leverage" and x.rows), None)
    if sch:
        assert b["refs"][0]["v"] == pytest.approx(sch.rows[-1].level)
    else:
        assert not b["refs"]


# ------------------------------------------------------------------------------ WEEK
@pytest.mark.parametrize("used,late,penalty", [(0, 0, 0), (13, 0, 0), (41, 1, 0),
                                               (48, 2, 0), (22, 0, 4)])
def test_the_week_grid_is_the_hours_spent_in_order(g, used, late, penalty):
    from career.week import BASE_WEEK_HOURS, HALF_DAY, LATE_NIGHT_HOURS
    w = g.career.week
    old = (w.hours_used, w.late_nights, w.penalty_hours)
    w.hours_used, w.late_nights, w.penalty_hours = float(used), late, float(penalty)
    try:
        (b,) = _blocks(g, "WEEK", None, "days")
    finally:
        w.hours_used, w.late_nights, w.penalty_hours = old
    cells = b["cells"]
    days = [c for c in cells if c["kind"] in ("day", "lost")]
    assert len(days) == BASE_WEEK_HOURS / HALF_DAY
    assert sum(c["kind"] == "lost" for c in cells) == penalty / HALF_DAY
    assert sum(c["kind"] == "late" for c in cells) == late
    spent = sum(c["used"] * (LATE_NIGHT_HOURS if c["kind"] == "late" else HALF_DAY)
                for c in cells)
    assert spent == pytest.approx(used, abs=0.01)
    # filled in order: no cell is touched while an earlier one still has room
    open_ = [c for c in cells if c["kind"] in ("day", "late")]
    for a, nxt in zip(open_, open_[1:]):
        if nxt["used"] > 0:
            assert a["used"] == pytest.approx(1.0)


# ------------------------------------------------------------------------------ DBRF
def _closed(cid, calls=None):
    import web.server as S
    from analysis.portfolio import Book
    from career.judgement import Calls
    game = S.Game()
    game.career._book = Book()
    s = get_case(cid)
    game.career.book.resolve(cid, day=500)
    game.career.clock.world_day = 500
    # Set either way: another test may have left calls on this case in the sandbox save.
    if calls is None:
        game.career.calls.pop(cid, None)
    else:
        game.career.calls[cid] = Calls(**calls).to_dict()
    return game, s


@pytest.mark.parametrize("cid", ["CALD", "HALC", "NRTH"])
@pytest.mark.parametrize("right", [True, False])
def test_the_debrief_draws_your_calls_on_the_stack_against_the_outcome(cid, right):
    s = get_case(cid)
    h = s.hidden
    other = next((t.id for t in s.tranches if t.id != h.fulcrum_id), "NONE")
    if right and not h.fulcrum_id:
        right_call = "NONE"                 # nothing broke (NRTH recovers)
    else:
        right_call = h.fulcrum_id
    ev = h.ev_at_resolution
    calls = dict(fulcrum=right_call if right else other,
                 ev_low=ev * 0.9 if right else ev * 1.2,
                 ev_high=ev * 1.1 if right else ev * 1.4)
    game, s = _closed(cid, calls)
    (b,) = _blocks(game, "DBRF", cid, "stack")
    cs = capital_structure(s)
    names = [str(n) for n in cs["Tranche"] if not str(n).startswith("Less")]
    assert [c["name"] for c in b["claims"]] == names
    by = {t.name: t for t in s.tranches}
    for c in b["claims"]:
        t = by.get(c["name"])
        want = h.final_prices.get(t.id) if t else None
        assert c["mark"] == (None if want is None else pytest.approx(want, abs=0.005))
    assert b["ev"]["v"] == pytest.approx(ev, abs=0.05)
    tagged = {c["name"]: {t["t"]: t["c"] for t in c["tags"]} for c in b["claims"]}
    fulc = [n for n, t in tagged.items() if "FULCRUM" in t]
    assert fulc == ([s.tranche(h.fulcrum_id).name] if h.fulcrum_id else [])
    mine = [n for n, t in tagged.items() if "YOUR CALL" in t]
    if calls["fulcrum"] == "NONE":
        assert not mine and "called nothing breaking" in b["note"]
    else:
        assert mine == [s.tranche(calls["fulcrum"]).name]
        assert tagged[mine[0]]["YOUR CALL"] == ("g" if right else "r")
    assert (b["band"]["lo"], b["band"]["hi"]) == pytest.approx((calls["ev_low"],
                                                                calls["ev_high"]))
    assert b["band"]["c"] == ("g" if right else "r")


def test_the_debrief_stack_without_a_memo_draws_no_calls():
    game, _s = _closed("CALD")
    (b,) = _blocks(game, "DBRF", "CALD", "stack")
    assert b["band"] is None
    assert not any(t["t"] == "YOUR CALL" for c in b["claims"] for t in c["tags"])
    assert "never called" in b["note"]


# ------------------------------------------------------------------------------ MACRO
@pytest.fixture
def midcycle(g):
    """A week deep enough in that the cycle and the policy rate have both moved."""
    old = g.career.clock.world_day
    g.career.clock.world_day = 90 * 7
    yield g
    g.career.clock.world_day = old


def test_the_cycle_chart_is_the_path_week_by_week(midcycle):
    g = midcycle
    hist = macro_path(g.world.seed).history(g.career.clock.week_index, 52)
    assert len({round(x.cycle, 2) for x in hist}) > 5
    b = _chart(g, "MACRO", None, "CYCLE")
    cyc, pol = b["series"]
    assert cyc["v"] == pytest.approx([x.cycle for x in hist], abs=1e-3)
    assert cyc["c"] == [x.weather[2] for x in hist]
    assert pol["v"] == pytest.approx([x.policy * 100 for x in hist], abs=1e-3)
    assert pol["axis"] == 2
    assert b["x"][-1] == "now"
    # the lines sit where Macro.weather changes its word, and nowhere else
    from situations.macro import Macro
    for r in b["refs"]:
        above, below = Macro(0, 0.04, r["v"] + 1e-6), Macro(0, 0.04, r["v"] - 1e-6)
        assert above.weather[0] != below.weather[0], r


def test_the_curve_chart_is_now_against_a_year_ago(midcycle):
    g = midcycle
    m = g.world.macro(g.career)
    then = macro_path(g.world.seed).history(g.career.clock.week_index, 52)[0]
    b = _chart(g, "MACRO", None, "GOVERNMENT CURVE")
    assert b["x"] == [lab for lab, _ in m.curve()]
    assert b["series"][0]["v"] == pytest.approx([y * 100 for _, y in m.curve()], abs=1e-3)
    assert b["series"][1]["v"] == pytest.approx([y * 100 for _, y in then.curve()], abs=1e-3)
    assert b["fit"], "a curve drawn from zero is a flat line"


def test_a_fitted_scale_never_carries_bars(midcycle):
    """A bar's height is its figure; starting the axis above zero would lie about it."""
    from web.terminal import SCREENS, render
    g = midcycle
    for key in SCREENS:
        for cid in (None, "CALD", "HALC"):
            try:
                out = render(g, key, cid)
            except Exception:
                continue
            for b in walk(out.get("blocks", [])):
                if b["type"] != "chart":
                    continue
                for sr in b["series"]:
                    if sr["kind"] == "bar":
                        assert not (b["fit"] if sr["axis"] == 1 else b["fit2"]), (key, b["title"])


def test_the_spread_ladder_is_the_grid_with_the_screen_counted(midcycle):
    from situations.macro import RATINGS, rating_of
    g = midcycle
    m = g.world.macro(g.career)
    then = macro_path(g.world.seed).history(g.career.clock.week_index, 52)[0]
    b = _chart(g, "MACRO", None, "SPREAD BY RATING")
    assert b["series"][0]["v"] == pytest.approx([m.spread(r) for r in RATINGS], abs=0.05)
    assert b["series"][1]["v"] == pytest.approx([then.spread(r) for r in RATINGS], abs=0.05)
    counts = {}
    for row in g.state()["screen"]:
        r = rating_of(g.world.case(row["id"]))
        counts[r] = counts.get(r, 0) + 1
    assert sum(counts.values()) > 0
    for x, r in zip(b["x"], RATINGS):
        assert x == (f"{r}·{counts[r]}" if counts.get(r) else r)


# ------------------------------------------------------------------------------ CAP
def test_a_note_that_pays_in_kind_shows_no_cash_yield(g):
    """CURR is coupon over price, a cash yield. A PIK note pays in more paper, so it reads
    PIK there; every cash-pay class keeps its percentage."""
    from web.terminal import render
    names = [get_case(l.case_id) for l in g.world.schedule()]
    pik = [s for s in names if any("PIK" in str(t.coupon).upper() for t in s.tranches)]
    assert pik, "no name in the universe carries a PIK note to check"
    for s in pik[:5]:
        g.career.knowledge.unlock(s.id, "capstruct")
        tables = [b for b in walk(render(g, "CAP", s.id)["blocks"])
                  if b["type"] == "table" and "CURR" in [c["label"] for c in b["cols"]]]
        (an,) = tables
        curr = [c["label"] for c in an["cols"]].index("CURR")
        for row in an["rows"]:
            t = next(t for t in s.tranches if t.name.startswith(row[0][0]))
            if "PIK" in str(t.coupon).upper():
                assert row[curr][0] == "PIK", (s.id, t.name)
            else:
                assert row[curr][0].endswith("%") or row[curr][0] == "flat", (s.id, t.name)


# ----------------------------------------------------------------------------- PORT
def _port_game():
    """A book with a long and a short open, dated, marked at a non-zero cycle."""
    import web.server as server
    from analysis.portfolio import Book
    from situations.macro import at_week
    game = server.Game()
    b = Book()
    b.macro = at_week(0)
    assert b.execute("NRTH", "NRTH_UN", "buy", 20, day=0)[0]
    assert b.execute("CALD", "CALD_TL", "sell", 10, day=60)[0]
    assert b.execute("NRTH", "NRTH_UN", "sell", 5, day=120)[0]
    game.career._book = b
    game.career.clock.world_day = 300
    b.macro = at_week(60)
    assert abs(b.macro.cycle) > 0.05
    return game


def test_port_draws_nav_against_the_benchmark_from_the_book_path():
    from analysis.paths import book_path
    from analysis.portfolio import START_NAV
    g = _port_game()
    (ch,) = [c for c in _blocks(g, "PORT", None, "chart") if "BENCHMARK" in c["title"]]
    you, idx = ch["series"]
    p = book_path(g.career.book, 300, g.world.seed)
    assert you["v"] == pytest.approx([START_NAV + v for v in p["you"]], abs=0.006)
    assert idx["v"] == pytest.approx([START_NAV + v for v in p["index"]], abs=0.006)
    assert you["v"] != idx["v"], "the index line is not a copy of yours"
    assert ch["fit"] and all(s["kind"] == "line" for s in ch["series"])


def test_port_sizes_each_position_at_the_mark():
    g = _port_game()
    b = g.career.book
    (ch,) = [c for c in _blocks(g, "PORT", None, "chart") if "SIZE" in c["title"]]
    (bars,) = ch["series"]
    want = []
    for (cid, tid), pos in sorted(b.positions.items()):
        if pos.face == 0:
            continue
        bid, ask = b.quote(get_case(cid), tid)
        mid = (bid + ask) / 2
        want.append((pos.face * mid / 100, "g" if pos.face * (mid - pos.avg_price) >= 0 else "r"))
    assert bars["v"] == pytest.approx([w[0] for w in want], abs=0.006)
    assert bars["c"] == [w[1] for w in want]
    assert any(v < 0 for v in bars["v"]), "the short hangs below the line"
    assert len(ch["x"]) == len(want) == 2


def test_port_with_no_book_draws_no_pictures(g):
    assert not [c for c in _blocks(g, "PORT", None, "chart")
                if "BENCHMARK" in c["title"] or "SIZE" in c["title"]]


# -------------------------------------------------------------- short holds, not annualised
def _held(days):
    """NRTH bought on day 0 and resolved `days` later, in a game at a non-zero cycle."""
    import web.server as server
    from analysis.portfolio import Book
    from situations.macro import at_week
    game = server.Game()
    b = Book()
    b.macro = at_week(0)
    assert b.execute("NRTH", "NRTH_UN", "buy", 20, day=0)[0]
    b.macro = at_week(days // 5)
    rec = b.resolve("NRTH", day=days)
    game.career._book = b
    game.career.clock.world_day = days
    return game, rec


def _kv(screen):
    out = {}
    for blk in walk(screen["blocks"]):
        if blk["type"] == "kv":
            out.update({k: v for k, v in blk["rows"]})
    return out


def test_a_21_day_hold_shows_its_holding_return_not_an_annual_rate():
    """A 21-day short printed +248,382% once: a few weeks compounded over a year."""
    from analysis.benchmark import case_compare
    from web.terminal import render
    g, rec = _held(21)
    res = case_compare(g.career.book, "NRTH", g.world.seed)
    kv = _kv(render(g, "DBRF", "NRTH"))
    assert "IRR" not in kv and "YOUR IRR" not in kv
    hp = kv["HPR, 21 DAYS"][0]
    assert hp == f"{rec['hpr']:+.1%} HPR"
    assert rec["hpr"] == pytest.approx(rec["moic"] - 1)
    assert kv["YOUR HPR, 21 DAYS"][0] == f"{res['hpr']:+.1%}"
    assert kv["INDEX, SAME DATES"][0] == f"{res['index_hpr']:+.1%}"
    assert kv["DIFFERENCE"][0] == f"{res['hpr_gap'] * 100:+.1f}pts"
    assert f"{rec['irr']:+.1%}" not in str(kv), "the annualised figure is still printed"
    screen = render(g, "DBRF", "NRTH")
    notes = [b["text"] for b in walk(screen["blocks"]) if b["type"] == "note"]
    assert sum(n.startswith("HPR = holding-period return") for n in notes) == 1
    port = render(g, "PORT", None)
    assert sum(b["text"].startswith("HPR = holding-period return")
               for b in walk(port["blocks"]) if b["type"] == "note") == 1
    assert any(f"{rec['hpr']:+.1%} HPR" == c[0] for blk in walk(port["blocks"])
               if blk["type"] == "table" for row in blk["rows"] for c in row)


def test_a_120_day_hold_still_shows_its_irr():
    from analysis.benchmark import case_compare
    from web.terminal import render
    g, rec = _held(120)
    res = case_compare(g.career.book, "NRTH", g.world.seed)
    kv = _kv(render(g, "DBRF", "NRTH"))
    assert kv["IRR"][0] == f"{rec['irr']:+.1%}"
    assert kv["YOUR IRR"][0] == f"{res['irr']:+.1%}"
    assert not any(k.startswith(("HPR", "YOUR HPR")) for k in kv)


def test_a_short_hold_with_no_irr_still_shows_its_hpr_and_the_index():
    """Found in the browser pass: a 21-day NRTH short lost half its money, so its rate
    annualises past -99.99% and has no IRR. DBRF printed "HPR, 21 DAYS —" and dropped
    the index comparison, because both waited on the IRR a short hold does not use."""
    import web.server as server
    from analysis.benchmark import case_compare
    from analysis.portfolio import Book
    from situations.macro import at_week
    from web.terminal import render
    g = server.Game()
    b = Book()
    b.macro = at_week(0)
    assert b.execute("NRTH", "NRTH_UN", "sell", 10, day=100)[0]
    rec = b.resolve("NRTH", day=121)
    g.career._book = b
    g.career.clock.world_day = 130
    assert rec["irr"] is None and rec["hpr"] is not None
    res = case_compare(b, "NRTH", g.world.seed)
    assert res and res["hpr"] == pytest.approx(rec["hpr"])
    kv = _kv(render(g, "DBRF", "NRTH"))
    assert kv["HPR, 21 DAYS"][0] == f"{rec['hpr']:+.1%} HPR"
    assert kv["YOUR HPR, 21 DAYS"][0] == f"{res['hpr']:+.1%}"
    assert kv["FULCRUM"][0], "nothing broke, and the screen says so rather than a blank"


# ------------------------------------------------------------------- Gatto companion
@pytest.mark.parametrize("fn,key", sorted(__import__("web.terminal", fromlist=["STEP_OF"]).STEP_OF.items()))
@pytest.mark.parametrize("cid", ["CALD", "NRTH"])
def test_every_step_screen_ends_on_its_read_line(g, fn, key, cid):
    """The step's own reading and try-this from analysis.steps, not a copy in web/."""
    from analysis.steps import READING, TRY_THIS
    from web.terminal import render
    notes = [b["text"] for b in walk(render(g, fn, cid)["blocks"]) if b["type"] == "note"]
    reads = [n for n in notes if n.startswith("READ")]
    assert len(reads) == 1, (fn, cid)
    assert READING[key] in reads[0]
    assert ", ".join(TRY_THIS[key]) in reads[0]


def test_the_library_indexes_the_book_chapter_by_chapter(g):
    from analysis.steps import book_index
    from web.terminal import render
    (t,) = [b for b in walk(render(g, "EDU", None)["blocks"])
            if b["type"] == "table" and b["cols"][0]["label"] == "CH"]
    idx = book_index()
    assert [r[0][0] for r in t["rows"]] == [f"ch. {r['chapter']}" for r in idx]
    assert [r[2][0] for r in t["rows"]] == [f"pp. {r['pages']}" for r in idx]
    for row, r in zip(t["rows"], idx):
        for u in r["used_by"]:
            assert u["label"] in row[3][0]
