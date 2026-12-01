"""The management call: an hour, three questions, once per name, and only public numbers.

* gated on the filings, charged an hour of the day and the week, once per name;
* a bad pick or a closed gate costs nothing;
* every figure the CFO or the filings line quotes ties to the engine's own statements;
* nothing on the call carries how a case ends, on any of the 54 names;
* the module never reads the resolution or the add-backs' legitimacy weights.
"""
from __future__ import annotations

import inspect
import re

import pytest

from career import mgmt
from career.actions import call_management, do
from career.model import Career
from situations.library import get_case


def _ready(case_id="CALD") -> Career:
    c = Career()
    s = get_case(case_id)
    do(c, case_id, s.name, "screen")
    do(c, case_id, s.name, "filings")
    return c


def test_the_filings_come_first_and_a_refusal_costs_nothing():
    c = Career()
    h = c.clock.hours_left
    r = call_management(c, "CALD", [1, 2, 3])
    assert not r.ok and "filings" in r.headline.lower()
    assert c.clock.hours_left == h and not mgmt.done(c, "CALD")


@pytest.mark.parametrize("picks", [[1, 2], [1, 1, 2], [0, 1, 2], [1, 2, 7], [1, 2, 3, 4]])
def test_three_different_questions_or_nothing(picks):
    c = _ready()
    h = c.clock.hours_left
    assert not call_management(c, "CALD", picks).ok
    assert c.clock.hours_left == h and not mgmt.done(c, "CALD")


def test_an_hour_once_per_name_and_the_transcript_reaches_the_inbox():
    c = _ready()
    h, w = c.clock.hours_left, c.week.hours_used
    r = call_management(c, "CALD", [1, 3, 5])
    assert r.ok
    assert c.clock.hours_left == pytest.approx(h - mgmt.CALL_HOURS)
    assert c.week.hours_used == pytest.approx(w + mgmt.CALL_HOURS)
    qs = mgmt.answers(get_case("CALD"))
    assert mgmt.done(c, "CALD")["asked"] == [qs[0].key, qs[2].key, qs[4].key]
    msg = c.inbox[-1]
    assert msg.sender == "Management call" and msg.case_id == "CALD"
    for q in (qs[0], qs[2], qs[4]):
        assert q.says in msg.body and q.filings in msg.body
    assert qs[1].says not in msg.body
    again = call_management(c, "CALD", [2, 4, 6])
    assert not again.ok and c.clock.hours_left == pytest.approx(h - mgmt.CALL_HOURS)


def test_short_of_an_hour_the_call_waits():
    c = _ready()
    c.clock.hours_left = mgmt.CALL_HOURS - 0.01
    assert not call_management(c, "CALD", [1, 2, 3]).ok
    assert not mgmt.done(c, "CALD")


def _money(t: str) -> list[float]:
    return [float(sgn + x.replace(",", ""))
            for sgn, x in re.findall(r"(-?)\$([\d,]+) million", t)]


@pytest.mark.parametrize("case_id", ["CALD", "PINE", "MERI", "NRTH", "HALC", "TAMA"])
def test_every_figure_on_the_call_ties_to_the_statements(case_id):
    s = get_case(case_id)
    y, prev = s.ltm, s.years[-2]
    avail = max(0.0, s.abl_commitment - s.abl_drawn)
    total_ab = sum(a for _l, a, *_ in y.addbacks)
    near = min(s.tranches, key=lambda t: t.months_to_maturity)
    allowed = {round(v) for v in (
        y.ebitda, y.adjusted_ebitda, total_ab, y.cash, avail, s.abl_commitment,
        y.cash + avail, y.fcf, near.amount, y.capex, abs(y.delta_nwc), y.factoring,
        y.rent, 8 * y.rent, s.total_debt, *(yr.capex for yr in s.years),
        prev.receivables, y.receivables, prev.inventory, y.inventory,
        prev.payables, y.payables)}
    for a in mgmt.answers(s):
        for v in _money(a.says + " " + a.filings):
            assert round(v) in allowed, (case_id, a.key, v)


def test_the_call_never_reaches_an_answer():
    src = inspect.getsource(mgmt)
    for forbidden in ("hidden", "final_prices", "honest_ebitda", "fulcrum", "waterfall",
                      "narrative", "lesson", "ev_at_resolution", "signal", "impact"):
        assert forbidden not in src, forbidden


def _shingles(t, n=6):
    w = re.sub(r"[^a-z0-9 ]+", " ", t.lower()).split()
    return {" ".join(w[i:i + n]) for i in range(max(0, len(w) - n + 1))}


def test_nobody_on_the_call_says_how_a_case_ends():
    from career.world import World
    from situations.library import register
    w = World(n_proc=48)
    register(w.case(l.case_id) for l in w.schedule())
    ids = [l.case_id for l in w.schedule()]
    assert len(ids) == 54
    for cid in ids:
        s = get_case(cid)
        h = s.hidden
        said = " ".join(f"{a.ask} {a.says} {a.filings}" for a in mgmt.answers(s))
        public = set().union(*(_shingles(f"{n.headline} {n.body}") for n in s.news),
                             _shingles(f"{s.situation} {s.business} {s.management}"))
        secret = set().union(*(_shingles(p) for p in (h.narrative, h.lesson))) - public
        assert h.path_label.lower() not in said.lower(), cid
        assert not (_shingles(said) & secret), (cid, sorted(_shingles(said) & secret)[:3])
        assert "!" not in said and "$-" not in said


def test_the_screen_and_the_command_go_through_the_action_layer():
    import web.server as S
    g = S.Game()
    c = g.career
    do(c, "CALD", "Calderon Stores", "screen")
    do(c, "CALD", "Calderon Stores", "filings")
    out = S.TERM.render(g, "MGMT", "CALD")
    assert "ASK" in str(out["blocks"])
    r = g.management("CALD", ["2", "4", "6"])
    assert r["ok"], r
    after = str(S.TERM.render(g, "MGMT", "CALD")["blocks"])
    for a in mgmt.answers(get_case("CALD"))[1::2]:
        assert a.says in after
    assert not g.management("CALD", [1, 3, 5])["ok"]
