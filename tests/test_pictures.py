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
        for k in ("capstruct", "docs", "filings"):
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
