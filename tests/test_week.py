"""The week, as rules rather than as documentation.

The hour budget stopped you doing more today and did nothing about grinding a month flat,
which was the strategy the whole design was trying to prevent. These tests hold the thing
that replaced it: a week you can exceed only through late nights, late nights that cost
more than the hours they buy, and a pace that cannot be kept up indefinitely.

The one line that matters most is the last test. Burnout decides how much work you can do.
It must never touch whether any of it is right.
"""
from __future__ import annotations

import pytest

from career.model import Career
from career.week import (BASE_WEEK_HOURS, HALF_DAY, LATE_NIGHTS_PER_WEEK, SPENT, TIRED,
                         Week, burnout_change, label, settle)
from career.world import World, roll_day


# --------------------------------------------------------------------------- the budget
def test_a_fresh_week_is_ten_half_days():
    w = Week()
    assert w.allowance == BASE_WEEK_HOURS
    assert w.half_days_total == 10
    assert w.half_days_left == 10
    assert w.late_nights_left == LATE_NIGHTS_PER_WEEK


def test_a_late_night_raises_the_total_not_just_the_remainder():
    """Otherwise the screen reads 12 half-days left of 10, which is nonsense on its face."""
    w = Week()
    w.work_late(day=1)
    assert w.half_days_total == 11
    assert w.half_days_left == 11


def test_the_week_cannot_be_exceeded_without_a_late_night():
    w = Week()
    w.spend(BASE_WEEK_HOURS)
    assert w.hours_left == 0
    assert not w.can_spend(0.5)
    ok, _ = w.work_late(day=1)
    assert ok
    assert w.hours_left == 4.0
    assert w.can_spend(3.5)


def test_one_late_night_a_night_and_two_a_week():
    w = Week()
    assert w.work_late(day=3)[0]
    ok, msg = w.work_late(day=3)
    assert not ok and "another night" in msg
    assert w.work_late(day=4)[0]
    ok, msg = w.work_late(day=5)
    assert not ok and "not a third" in msg


def test_nobody_works_while_signed_off():
    w = Week(on_leave=True)
    assert w.allowance == 0
    assert not w.can_spend(0.5)
    assert not w.work_late(day=1)[0]


# --------------------------------------------------------------------------- the pace
def test_a_full_week_is_the_job_not_an_injury():
    """Forty hours should barely move the meter, or the game is punishing ordinary work."""
    assert 0 < burnout_change(BASE_WEEK_HOURS, 0) <= 5


def test_late_nights_are_what_actually_hurt():
    plain = burnout_change(BASE_WEEK_HOURS, 0)
    with_nights = burnout_change(BASE_WEEK_HOURS, 2)
    assert with_nights > plain + 15


def test_a_quiet_week_heals():
    assert burnout_change(20.0, 0) < -5
    assert burnout_change(10.0, 0) < burnout_change(20.0, 0)


def test_sprinting_cannot_be_kept_up():
    """Two late nights every week should reach the ceiling, and not instantly."""
    w = Week()
    weeks_to_ceiling = None
    for i in range(1, 12):
        w.hours_used, w.late_nights = BASE_WEEK_HOURS, 2
        w, _ = settle(w)
        if w.burnout >= SPENT and weeks_to_ceiling is None:
            weeks_to_ceiling = i
    assert weeks_to_ceiling is not None, "a sprint that never ends is not a constraint"
    assert 4 <= weeks_to_ceiling <= 7, f"reached the ceiling in {weeks_to_ceiling} weeks"


def test_a_tired_week_is_shorter_at_every_level():
    """The worst state must not be the least penalised, which it was at first."""
    for burnout in (TIRED + 1, 85.0, SPENT):
        w = Week(burnout=burnout - burnout_change(BASE_WEEK_HOURS, 2),
                 hours_used=BASE_WEEK_HOURS, late_nights=2)
        nxt, _ = settle(w)
        if not nxt.on_leave and nxt.burnout > TIRED:
            assert nxt.penalty_hours == HALF_DAY, f"at {nxt.burnout} the week was not shortened"


def test_two_weeks_at_the_ceiling_signs_you_off():
    w = Week(burnout=SPENT - 1)
    seen_leave = False
    for _ in range(6):
        w.hours_used, w.late_nights = BASE_WEEK_HOURS, 2
        w, notes = settle(w)
        if w.on_leave:
            seen_leave = True
            assert w.allowance == 0
            assert w.burnout < SPENT, "the leave has to actually relieve something"
            break
    assert seen_leave


def test_being_signed_off_is_not_the_end_of_the_career():
    """A six-month campaign should not end over a pace mistake."""
    w = Week(burnout=SPENT, spent_weeks=1, hours_used=BASE_WEEK_HOURS, late_nights=2)
    nxt, _ = settle(w)
    assert nxt.on_leave
    after, _ = settle(nxt)
    assert not after.on_leave
    assert after.allowance > 0, "the week after the leave is a working week again"


# --------------------------------------------------------------------------- the clock
def test_the_day_never_offers_more_than_the_week_has_left():
    c = Career()
    World().open_campaign(c)
    c.week.spend(BASE_WEEK_HOURS - 2.0)
    roll_day(c)
    assert c.clock.hours_left == pytest.approx(2.0)


def test_crossing_into_a_new_week_settles_the_old_one():
    c = Career()
    World().open_campaign(c)
    c.week.spend(BASE_WEEK_HOURS)
    c.week.late_nights = 2
    start = c.week.index
    for _ in range(5):
        roll_day(c)
    assert c.week.index == start + 1
    assert c.week.hours_used == 0
    assert c.week.burnout > 0, "the week that was worked has to register"


def test_signing_off_costs_credibility_and_says_so():
    c = Career()
    World().open_campaign(c)
    c.week.burnout = SPENT
    c.week.spent_weeks = 1
    c.week.hours_used, c.week.late_nights = BASE_WEEK_HOURS, 2
    before = c.character.credibility
    for _ in range(5):
        roll_day(c)
    if c.week.on_leave:
        assert c.character.credibility < before
        assert any("Signed off" in m.subject for m in c.inbox)


def test_the_week_survives_a_save_and_reload():
    c = Career()
    c.week = Week(index=4, hours_used=12.5, late_nights=1, burnout=63.0,
                  penalty_hours=HALF_DAY, late_nights_on=[21])
    back = Career.from_dict(c.to_dict())
    assert back.week.index == 4
    assert back.week.burnout == 63.0
    assert back.week.late_nights == 1
    assert back.week.late_nights_on == [21]
    assert back.week.penalty_hours == HALF_DAY


def test_an_old_save_without_a_week_still_loads():
    """His campaign is five months old and predates all of this."""
    d = Career().to_dict()
    d.pop("week")
    d["clock"]["world_day"] = 156
    back = Career.from_dict(d)
    assert back.week.index == back.clock.week_index
    assert back.week.allowance == BASE_WEEK_HOURS
    assert back.week.burnout == 0


# --------------------------------------------------------------------------- the line
def test_burnout_never_touches_whether_the_work_is_right():
    """Same rule as the three reputation stats: access, never correctness."""
    import ast
    import pathlib
    tree = ast.parse(pathlib.Path("career/week.py").read_text())
    # Strip the prose: a docstring may say burnout is the price of a late night without
    # the module knowing what a price is. What matters is the code.
    for node in ast.walk(tree):
        if isinstance(node, (ast.Module, ast.FunctionDef, ast.ClassDef)):
            if (node.body and isinstance(node.body[0], ast.Expr)
                    and isinstance(node.body[0].value, ast.Constant)
                    and isinstance(node.body[0].value.value, str)):
                node.body.pop(0)
    code = ast.unparse(tree).lower()
    for word in ("fulcrum", "recovery", "waterfall", "price", "ebitda", "valuation"):
        assert word not in code, f"the week layer computes with {word}"


def test_the_meter_reads_in_words():
    assert label(0)[0] == "fine"
    assert label(TIRED + 5)[0] == "tired"
    assert label(SPENT)[0] == "at the ceiling"
