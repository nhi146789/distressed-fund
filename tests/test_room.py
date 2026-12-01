"""The room around the analyst: the floor's mood, the shelf, Tom's bets and the intern.

Same rules as the rest of the career layer. The mood comes from the cycle and nothing
else. The shelf holds only what has already resolved. Tom's view is made from the price,
and who was right is settled by the world on resolution day, never guessed earlier. The
intern's questions are general credit knowledge, graded, and touch no price.
"""
from __future__ import annotations

import inspect
import re
from dataclasses import replace

import pytest

from career import floor, intern
from career.actions import talk
from career.model import Career
from career.world import World
from situations.library import get_case
from situations.macro import Macro


def _at(cycle: float) -> Career:
    c = Career()
    c.book.macro = Macro(0, 0.0395, cycle)
    return c


# ----------------------------------------------------------------------------- the mood
def test_the_mood_is_the_cycle_and_the_window_word_in_one_place():
    for cyc, want in ((0.8, "easy"), (0.3, "easy"), (0.0, "steady"),
                      (-0.3, "tense"), (-0.8, "panic")):
        c = _at(cyc)
        assert floor.mood(c) == want == floor.MOODS[c.book.macro.weather[0]], cyc
    assert floor.mood(Career()) == "steady"          # no macro: the old floor exactly


def test_a_shut_market_sounds_different_and_still_names_nothing():
    calm, shut = floor.view(_at(0.0)), floor.view(_at(-0.8))
    assert calm["marcus"]["chatter"] != shut["marcus"]["chatter"]
    assert floor.beat(_at(0.0), "marcus").lines != floor.beat(_at(-0.8), "marcus").lines
    for cyc in (0.8, 0.0, -0.3, -0.8):
        for who, v in floor.view(_at(cyc)).items():
            for line in v["chatter"]:
                assert not re.search(r"\d\.\d|\d bid|\$", line), (cyc, who, line)
                assert line == line.upper() and len(line) <= 16 and "!" not in line


# ----------------------------------------------------------------------------- the shelf
def _resolve(case_id: str, tranche: str, side: str, size: float = 5.0):
    w, c = World(), Career()
    w.open_campaign(c)
    ok, _ = c.book.execute(case_id, tranche, side, size)
    assert ok
    day = w.commit(c, case_id)["resolves"]
    c.clock.world_day = day
    w.resolve_due(c)
    return w, c


def test_the_shelf_is_empty_until_something_resolves():
    w, c = World(), Career()
    w.open_campaign(c)
    c.book.execute("CALD", "CALD_TL", "buy", 5.0)
    w.commit(c, "CALD")
    assert floor.shelf(c) == []                      # committed is not resolved


@pytest.mark.parametrize("case_id,tranche", [("NRTH", "NRTH_SN"), ("CALD", "CALD_TL")])
def test_a_resolved_case_gets_a_toy_and_a_loss_gets_a_cracked_one(case_id, tranche):
    _w, c = _resolve(case_id, tranche, "buy")
    toys = floor.shelf(c)
    assert len(toys) == 1
    t, rec = toys[0], c.book.closed[case_id]
    assert t["id"] == case_id and t["pnl"] == pytest.approx(rec["pnl"])
    assert t["cracked"] == (rec["pnl"] < 0)
    assert t["day"] == c.clock.world_day
    assert floor.room(c)["shelf"] == toys


# ----------------------------------------------------------------------------- Tom
def test_tom_sees_only_the_price():
    """Change everything about how a case ends and Tom's view does not move."""
    c = Career()
    s = get_case("CALD")
    before = floor.tom_view(c, "CALD")
    h = s.hidden
    try:
        s.hidden = replace(h, final_prices={k: 100.0 - v for k, v in h.final_prices.items()})
        assert floor.tom_view(c, "CALD") == before
    finally:
        s.hidden = h
    src = inspect.getsource(floor.tom_view) + inspect.getsource(floor.on_commit)
    assert "hidden" not in src and "final" not in src


def test_flat_means_no_bet_and_no_message():
    w, c = World(), Career()
    w.open_campaign(c)
    n = len(c.inbox)
    w.commit(c, "CALD")
    assert "CALD" not in floor.state(c).get("rivals", {})
    assert not [m for m in c.inbox[n:] if m.sender == "Tom"]


@pytest.mark.parametrize("side", ["buy", "sell"])
def test_tom_takes_a_side_and_resolution_settles_it(side):
    w, c = World(), Career()
    w.open_campaign(c)
    c.book.execute("NRTH", "NRTH_SN", side, 5.0)
    w.commit(c, "NRTH")
    r = floor.state(c)["rivals"]["NRTH"]
    assert r["you"] == ("long" if side == "buy" else "short")
    assert r["tom"] == floor.tom_view(c, "NRTH") and r["tom_right"] is None
    said = [m for m in c.inbox if m.sender == "Tom" and m.case_id == "NRTH"]
    assert len(said) == 1 and r["tom"] in said[0].body

    c.clock.world_day = c.commitments["NRTH"]
    w.resolve_due(c)
    s = get_case("NRTH")
    went_up = s.hidden.final_prices[s.tranches[0].id] > r["mark"]
    assert r["tom_right"] == ((r["tom"] == "long") == went_up)
    assert r["you_right"] == (c.book.closed["NRTH"]["pnl"] > 0)

    you, tom = floor.tally(c)
    if r["tom"] != r["you"]:
        assert (you, tom) == (int(r["you_right"]), int(r["tom_right"]))
        lines = " ".join(floor.beat(c, "tom").lines)
        assert s.name in lines
        want = (f"{you}-{tom} to you" if you > tom else f"{tom}-{you} to me" if tom > you
                else f"level at {you}-{tom}")
        assert want in lines, lines
    else:
        assert (you, tom) == (0, 0)


def test_tom_brings_up_an_open_disagreement_and_lets_it_go_after_a_week():
    w, c = World(), Career()
    w.open_campaign(c)
    view = floor.tom_view(c, "NRTH")
    c.book.execute("NRTH", "NRTH_SN", "sell" if view == "long" else "buy", 5.0)
    w.commit(c, "NRTH")
    assert get_case("NRTH").name in floor.beat(c, "tom").lines[0]
    c.clock.world_day = c.commitments["NRTH"]
    w.resolve_due(c)
    assert "came in" in floor.beat(c, "tom").lines[0]
    c.clock.world_day += 8
    assert "came in" not in " ".join(floor.beat(c, "tom").lines)


# ----------------------------------------------------------------------------- the intern
def _month(c: Career, month: int) -> Career:
    while c.clock.world_date().month != month:
        c.clock.world_day += 1
    return c


def test_the_intern_is_in_for_the_seasons_and_not_otherwise():
    for m in (1, 2, 6, 7, 8):
        assert floor.present(_month(Career(), m), "intern"), m
    c = _month(Career(), 4)
    assert not floor.present(c, "intern")
    h = c.clock.hours_left
    r = talk(c, "intern", 0)
    assert not r.ok and c.clock.hours_left == h
    for who in floor.COLLEAGUES:
        if who != "intern":
            assert floor.present(c, who)


def _answer(c: Career, right: bool) -> int:
    b = floor.beat(c, "intern")
    return next(i for i, ch in enumerate(b.choices) if ch.right is right)


def test_a_right_answer_is_learnt_and_rewarded_a_wrong_one_is_corrected():
    c = Career()
    q = intern.question(c)
    xp = c.character.xp
    r = talk(c, "intern", _answer(c, True))
    assert r.ok and c.character.xp == xp + intern.XP_RIGHT
    assert intern.record(c) == {"asked": 1, "right": 1, "learnt": [q.key]}
    assert c.clock.hours_left == pytest.approx(8.0 - floor.TALK_HOURS)

    c.clock.world_day += 1
    q2 = intern.question(c)
    assert q2.key != q.key                           # learnt questions are not asked again
    xp = c.character.xp
    r = talk(c, "intern", _answer(c, False))
    assert r.ok and c.character.xp == xp
    assert intern.record(c)["asked"] == 2 and intern.record(c)["right"] == 1
    assert "Ade" in r.detail and q2.why in r.detail
    assert floor.room(c)["mentored"] == [1, 2]


def test_the_intern_never_touches_a_price_or_a_stat_but_xp():
    c = Career()
    before = (c.character.standing, c.character.street, c.character.credibility,
              c.book.cash, dict(floor.state(c)["rapport"]))
    talk(c, "intern", _answer(c, True))
    assert before == (c.character.standing, c.character.street, c.character.credibility,
                      c.book.cash, dict(floor.state(c)["rapport"]))


def test_every_question_has_one_right_answer_and_reads_in_house_style():
    keys = set()
    for q in intern.QUESTIONS:
        assert q.key not in keys
        keys.add(q.key)
        opts = [q.right, *q.wrong]
        assert len(set(opts)) == 3
        for t in (q.ask, q.right, *q.wrong, q.why):
            assert "!" not in t and t.strip() == t
    c = Career()
    for day in range(40):
        c.clock.world_day = day
        b = floor.beat(c, "intern")
        assert sum(1 for ch in b.choices if ch.right) == 1
        assert sum(1 for ch in b.choices if ch.right is False) == 2
    # the right answer is not always in the same place
    places = set()
    for day in range(40):
        c.clock.world_day = day
        places.add(_answer(c, True))
    assert places == {0, 1, 2}


def test_the_floor_never_reaches_an_answer_including_the_intern():
    src = inspect.getsource(intern)
    for forbidden in ("final_prices", "waterfall", "ev_at_resolution", ".hidden",
                      ".narrative", ".lesson", "get_case"):
        assert forbidden not in src, forbidden


def test_the_score_is_told_the_right_way_round():
    c = Career()
    rivals = floor.state(c).setdefault("rivals", {})
    rivals["NRTH"] = {"tom": "short", "you": "long", "mark": 80.0, "day": 0,
                      "tom_right": False, "you_right": True, "settled": 0}
    assert "1-0 to you" in " ".join(floor.beat(c, "tom").lines)
    rivals["CALD"] = {"tom": "short", "you": "long", "mark": 85.0, "day": 0,
                      "tom_right": True, "you_right": False, "settled": 1}
    c.clock.world_day = 1
    assert "level at 1-1" in " ".join(floor.beat(c, "tom").lines)
    rivals["PINE"] = {"tom": "long", "you": "short", "mark": 60.0, "day": 0,
                      "tom_right": True, "you_right": False, "settled": 2}
    c.clock.world_day = 2
    assert "2-1 to me" in " ".join(floor.beat(c, "tom").lines)


def test_agreeing_with_tom_scores_nothing():
    c = Career()
    floor.state(c)["rivals"] = {
        "NRTH": {"tom": "long", "you": "long", "mark": 80.0, "day": 0,
                 "tom_right": True, "you_right": True, "settled": 0}}
    assert floor.tally(c) == (0, 0)


def test_the_intern_works_through_what_they_have_not_learnt():
    c = Career()
    rest = [q.key for q in intern.QUESTIONS]
    intern.record(c)["learnt"] = rest[:-1]
    for day in range(30):
        c.clock.world_day = day
        assert intern.question(c).key == rest[-1]
    intern.record(c)["learnt"] = rest               # all learnt: start again, never stop
    assert intern.question(c).key in rest
