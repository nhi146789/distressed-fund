"""The trade as a pitch writes it: a long leg, a short leg, a target on each.

Vinh's own pitch (reference/text/six-flags-pitch.txt, p. 1-2) is short one class against
long another, with an entry mark and a price target on each leg; Gatto's committee memo
carries a Relative Value Analysis (ch. 13, p. 386). What is held here:

1. A leg's entry is the mark the book quotes when it is called, never the anchor.
2. The committee's coherence check reads only the player's own inputs: the legs, the
   marks and a waterfall at the player's own range. It argues with a target on the
   wrong side of its mark, a target your own value cannot pay, and a view the legs
   contradict. It never reads the resolution.
3. At resolution the pair's points are marked from the recorded marks to where each leg
   ended, and each target is marked reached or not; a leg the book held is marked at
   the price the book got for it.
4. Once committed, the memo is closed.
"""
from __future__ import annotations

import copy

import pytest

from career.judgement import Calls, leg_finals, mark, review
from situations.library import get_case
from situations.macro import at_week

CID = "CALD"          # Term Loan B (line 1), 7.25% Senior Notes (line 2)


def _game():
    import web.server as S
    return S.Game()


def _base(**kw) -> Calls:
    """A coherent memo on Calderon, without a trade."""
    s = get_case(CID)
    d = dict(fulcrum=s.tranches[1].id, ebitda=None, ev_low=650.0, ev_high=850.0,
             ev_conf=80, lme=["dropdown"], direction="pair", conviction=3)
    d.update(kw)
    return Calls(**d)


def _pair(long_target=95.0, short_target=20.0, long_entry=85.25, short_entry=42.5, **kw):
    s = get_case(CID)
    c = _base(**kw)
    assert c.set_leg("long", s.tranches[0].id, long_entry, long_target) == ""
    assert c.set_leg("short", s.tranches[1].id, short_entry, short_target) == ""
    return c


def _trade(calls):
    f = next(x for x in review(get_case(CID), calls, lambda *_: True)[0] if x.key == "trade")
    return f


# ------------------------------------------------------------------ 1. the calls
def test_a_pair_names_two_different_classes_with_a_target_each():
    s = get_case(CID)
    c = _base()
    assert "trade" in c.missing()
    assert c.set_leg("long", s.tranches[0].id, 85.0, 95.0) == ""
    assert "trade" in c.missing(), "a pair with one leg is not a trade"
    assert c.set_leg("short", s.tranches[0].id, 85.0, 70.0), "the same class on both legs"
    assert c.set_leg("short", s.tranches[1].id, 42.0, None), "a leg without a target"
    assert c.set_leg("short", s.tranches[1].id, 42.0, 20.0) == ""
    assert "trade" not in c.missing()
    back = Calls.from_dict(c.to_dict())
    assert back.legs() == c.legs()
    c.set_leg("long", None)
    assert c.long_leg is c.long_entry is c.long_target is None


def test_a_memo_written_before_legs_existed_still_loads():
    old = {"fulcrum": "CALD_UN", "ebitda": 120.0, "ev_low": 650.0, "ev_high": 850.0,
           "lme": [], "direction": "long", "conviction": 2, "day": 3}
    c = Calls.from_dict(old)
    assert c.legs() == [] and c.missing() == []


def test_one_leg_alone_is_a_trade_too():
    s = get_case(CID)
    c = _base(direction="short")
    c.set_leg("short", s.tranches[1].id, 42.5, 20.0)
    assert "trade" not in c.missing()
    assert _trade(c).ok is True


# ------------------------------------------------------------- 2. the entry is the mark
def test_the_entry_recorded_is_the_mark_at_a_nonzero_cycle():
    g = _game()
    g.career.book.macro = at_week(100)
    s = get_case(CID)
    bid, ask = g.career.book.quote(s, s.tranches[0].id)
    t = s.tranches[0]
    assert (bid, ask) != (t.bid, t.ask), "the cycle must move the mark for this to test it"
    r = g.call(CID, "long", ["1", "95"])
    assert r["ok"], r
    c = Calls.from_dict(g.career.calls[CID])
    assert c.long_entry == round((bid + ask) / 2, 2)
    assert c.long_target == 95.0
    out = g.view("MEMO", CID)
    flat = repr(out)
    assert f"in {(bid + ask) / 2:.1f}" in flat
    assert f"in {(t.bid + t.ask) / 2:.1f}" not in flat


def test_a_leg_call_is_refused_cleanly_without_a_target_or_on_a_bad_line():
    g = _game()
    assert not g.call(CID, "long", ["1"])["ok"]
    assert not g.call(CID, "long", ["9", "90"])["ok"]
    assert g.call(CID, "long", ["1", "95"])["ok"]
    assert not g.call(CID, "short", ["1", "70"])["ok"], "the same class twice"
    assert g.call(CID, "long", ["NONE"])["ok"]
    assert Calls.from_dict(g.career.calls[CID]).long_leg is None


# --------------------------------------------------------------- 3. the committee
def test_a_coherent_pair_holds_and_states_its_points_at_target():
    f = _trade(_pair())
    assert f.ok is True, f.detail
    # (95 - 85.25) + (42.5 - 20) = 32.25
    assert "+32.2 points" in f.detail or "+32.3 points" in f.detail


@pytest.mark.parametrize("kw, words", [
    (dict(long_target=80.0), "expects to lose"),          # long target under its mark
    (dict(short_target=50.0), "expects to lose"),         # short target over its mark
])
def test_a_target_on_the_wrong_side_of_its_mark_is_argued(kw, words):
    f = _trade(_pair(**kw))
    assert f.ok is False and words in f.detail


def test_a_long_target_your_own_high_value_cannot_pay_is_argued():
    # At a high of 850 the notes get about 56; a long on the notes to 70 needs more value.
    s = get_case(CID)
    c = _base(direction="long", lme=[])
    c.set_leg("long", s.tranches[1].id, 42.5, 70.0)
    f = _trade(c)
    assert f.ok is False and "high value" in f.detail
    c.set_leg("long", s.tranches[1].id, 42.5, 58.0)      # inside the room
    assert _trade(c).ok is True


def test_a_short_target_under_your_own_low_value_needs_a_liability_management_call():
    # At a low of 650 the notes get 12.5; a short to 1 needs them to get less than that.
    s = get_case(CID)
    c = _base(direction="short", lme=[])
    c.set_leg("short", s.tranches[1].id, 42.5, 1.0)
    f = _trade(c)
    assert f.ok is False and "low value" in f.detail
    c.lme = ["dropdown"]
    assert _trade(c).ok is True, "an LME can take a class under its waterfall"


@pytest.mark.parametrize("direction, legs, words", [
    ("pass", ("long",), "said pass"),
    ("pair", ("long",), "named one"),
    ("long", ("short",), "you said long"),
    ("pair", (), "a pair needs"),
])
def test_a_view_the_legs_contradict_is_argued(direction, legs, words):
    s = get_case(CID)
    c = _base(direction=direction)
    if "long" in legs:
        c.set_leg("long", s.tranches[0].id, 85.25, 95.0)
    if "short" in legs:
        c.set_leg("short", s.tranches[1].id, 42.5, 20.0)
    f = _trade(c)
    assert f.ok is False and words in f.detail, f.detail


def test_the_coherence_check_never_reads_the_resolution():
    class Sealed:
        def __getattr__(self, k):
            raise AssertionError(f"review read hidden.{k}")
    s = copy.copy(get_case(CID))
    s.hidden = Sealed()
    for c in (_pair(), _pair(long_target=80.0), _base()):
        review(s, c, lambda *_: True)


# --------------------------------------------------------------- 4. at resolution
def test_the_pair_is_marked_from_the_recorded_marks_to_where_each_leg_ended():
    s = get_case(CID)
    h = s.hidden
    c = _pair()
    found = {f.key: f for f in mark(s, c, pnl=1.0)[0]}
    long_f, short_f = h.final_prices[s.tranches[0].id], h.final_prices[s.tranches[1].id]
    pts = (long_f - 85.25) + (42.5 - short_f)
    assert f"{pts:+.1f} points" in found["dir"].detail
    assert found["dir"].ok is (pts > 0)
    assert found["target_long"].ok is (long_f >= 95.0)
    assert found["target_short"].ok is (short_f <= 20.0)
    # Move each target across where the leg ended and the verdict must flip with it.
    flipped = {f.key: f for f in mark(s, _pair(long_target=long_f - 0.5,
                                                 short_target=short_f + 0.5,
                                                 long_entry=long_f - 1.0,
                                                 short_entry=short_f + 1.0), 1.0)[0]}
    assert flipped["target_long"].ok is True and flipped["target_short"].ok is True


def test_a_leg_the_book_held_is_marked_at_the_price_the_book_got():
    s = get_case(CID)
    rec = {"legs": [{"tranche": s.tranches[0].name, "face": 5.0, "final": 99.0}]}
    finals = leg_finals(s, rec)
    assert finals[s.tranches[0].id] == 99.0
    assert finals[s.tranches[1].id] == s.hidden.final_prices[s.tranches[1].id]
    found = {f.key: f for f in mark(s, _pair(), 1.0, rec)[0]}
    assert found["target_long"].ok is True, "99 reaches a target of 95"


def test_a_resolved_pair_carries_both_targets_into_the_verdict():
    g = _game()
    c = g.career
    s = get_case(CID)
    c.calls[CID] = _pair(ebitda=120.0).to_dict()
    c.book.committed[CID] = True
    c.commitments[CID] = c.clock.world_day
    g.world.resolve_due(c)
    v = c.verdicts[CID]
    keys = {f["key"] for f in v["findings"]}
    assert {"dir", "target_long", "target_short"} <= keys


# --------------------------------------------------------------- 5. the memo closes
def test_once_committed_the_memo_is_closed():
    g = _game()
    assert g.call(CID, "view", ["pair", "3"])["ok"]
    g.career.book.committed[CID] = True
    r = g.call(CID, "short", ["2", "20"])
    assert not r["ok"] and "closed" in r["msg"]
    assert Calls.from_dict(g.career.calls[CID]).short_leg is None


# --------------------------------------------------------------- 6. the guided case
def test_in_practice_a_leg_is_answered_with_the_committees_trade_finding():
    from career import guided
    g = _game()
    g.enter_practice()
    assert g.practice
    g.call(CID, "view", ["pair", "3"])
    assert not guided.met(g.career, "call:view"), "a pair with no legs is not yet a view"
    r = g.call(CID, "long", ["1", "80"])          # under its mark: argued at once
    assert r["ok"] and r["feedback_ok"] is False and "expects to lose" in r["feedback"]
    g.call(CID, "long", ["1", "95"])
    g.call(CID, "short", ["2", "20"])
    assert guided.met(g.career, "call:view")
