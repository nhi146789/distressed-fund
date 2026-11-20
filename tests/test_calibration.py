"""Calibration, as rules rather than as documentation.

The whole point of scoring an interval is that it must not be gameable. A hit rate on
its own rewards a range from zero to infinity, and a width penalty on its own rewards a
narrow range that is always wrong. The tests below are mostly about that: the score has
to punish both, and it has to punish them in proportion to the confidence claimed.

The last two hold the other line this project keeps everywhere — a screen that helps you
think must never quietly tell you the answer.
"""
from __future__ import annotations

import pytest

from career.calibration import BAD_SCORE, GOOD_SCORE, Bucket, Curve, Estimate
from career.judgement import CONFIDENCES, DEFAULT_CONFIDENCE, Calls, width_allowed


def est(low, high, conf, outcome, cid="A"):
    return Estimate(case_id=cid, name=cid, low=low, high=high, conf=conf, outcome=outcome)


# ------------------------------------------------------------------ the score
def test_a_range_that_holds_is_a_hit_and_one_that_does_not_is_not():
    assert est(900, 1100, 80, 1000).hit
    assert not est(900, 1100, 80, 1400).hit
    assert est(900, 1100, 80, 900).hit, "the bounds are inclusive"
    assert est(900, 1100, 80, 1100).hit


def test_tight_and_right_beats_wide_and_right():
    """Otherwise the best strategy is a range nothing can fall outside."""
    tight = est(950, 1050, 80, 1000)
    wide = est(400, 1600, 80, 1000)
    assert tight.hit and wide.hit
    assert tight.winkler < wide.winkler
    assert tight.mark > wide.mark + 40


def test_a_range_wide_enough_to_always_hit_cannot_score_well():
    """The anti-gaming property, stated as the test it exists for."""
    for outcome in (300, 700, 1000, 1500):
        e = est(1, 3000, 95, outcome)
        assert e.hit
        assert e.mark < 25, f"a range that cannot be wrong scored {e.mark}"


def test_missing_costs_more_the_more_confident_you_said_you_were():
    """Claiming 95% and missing has to hurt more than claiming 50% and missing."""
    sure = est(900, 1100, 95, 1400)
    unsure = est(900, 1100, 50, 1400)
    assert sure.winkler > unsure.winkler
    assert sure.mark <= unsure.mark


def test_a_near_miss_is_not_the_same_as_a_wild_one():
    near = est(900, 1100, 50, 1140)
    wild = est(900, 1100, 50, 2600)
    assert near.winkler < wild.winkler


def test_the_mark_is_bounded_and_oriented():
    assert est(999, 1001, 50, 1000).mark == 100
    assert est(1, 2, 95, 10_000).mark == 0
    for e in (est(900, 1100, 80, 1000), est(10, 4000, 50, 900), est(900, 1100, 90, 1500)):
        assert 0 <= e.mark <= 100


def test_the_thresholds_are_the_ones_the_screen_quotes():
    assert est(1000, 1000 * (1 + GOOD_SCORE), 80, 1000).mark == 100
    assert GOOD_SCORE < BAD_SCORE


# ------------------------------------------------------------------ the curve
def test_overconfidence_is_what_you_said_less_what_held():
    c = Curve([est(900, 1100, 90, 1000), est(900, 1100, 90, 1400),
               est(900, 1100, 90, 1500), est(900, 1100, 90, 1600)])
    assert c.hit_rate == pytest.approx(25.0)
    assert c.said == pytest.approx(90.0)
    assert c.overconfidence == pytest.approx(65.0)
    assert c.verdict()[0] == "badly overconfident"


def test_being_too_cautious_is_also_a_finding():
    c = Curve([est(100, 5000, 50, 1000, cid=str(i)) for i in range(6)])
    assert c.hit_rate == 100.0
    assert c.overconfidence == pytest.approx(-50.0)
    assert c.verdict()[0] == "far too cautious"
    assert c.interval_score < 25, "and it still scores badly, because the ranges are empty"


def test_well_calibrated_is_hitting_about_what_you_claimed():
    # Eight ranges at 75%: six hold, two do not.
    es = [est(900, 1100, 70, 1000, cid=str(i)) for i in range(7)]
    es += [est(900, 1100, 70, 1500, cid="x"), est(900, 1100, 70, 1600, cid="y"),
           est(900, 1100, 70, 1700, cid="z")]
    c = Curve(es)
    assert c.hit_rate == pytest.approx(70.0)
    assert c.verdict()[0] == "well calibrated"


def test_a_short_record_refuses_to_judge():
    assert Curve([est(900, 1100, 90, 1400)]).verdict()[0] == "not enough yet"


def test_buckets_only_appear_for_confidences_actually_used():
    c = Curve([est(900, 1100, 50, 1000), est(900, 1100, 90, 1000),
               est(900, 1100, 90, 1400)])
    got = {b.conf: (b.hits, b.n) for b in c.buckets()}
    assert got == {50: (1, 1), 90: (1, 2)}
    assert all(b.conf in CONFIDENCES for b in c.buckets())


def test_a_bucket_knows_its_own_gap():
    assert Bucket(90, 5, 10).gap == pytest.approx(40.0)
    assert Bucket(50, 5, 10).gap == pytest.approx(0.0)


def test_an_empty_record_does_not_divide_by_zero():
    c = Curve([])
    assert (c.n, c.hit_rate, c.said, c.interval_score, c.buckets()) == (0, 0.0, 0.0, 0, [])


# --------------------------------------------------------- width against confidence
def test_a_higher_confidence_earns_a_wider_band():
    """Which is what a confidence interval means. The padding is priced on CAL, not here."""
    widths = [width_allowed(c) for c in CONFIDENCES]
    assert widths == sorted(widths)
    assert widths[0] < widths[-1]


def test_the_default_confidence_preserves_the_old_allowance():
    """Every campaign that predates this filed its ranges at the default."""
    assert DEFAULT_CONFIDENCE in CONFIDENCES
    assert width_allowed(DEFAULT_CONFIDENCE) == pytest.approx(2.0, abs=0.05)


def test_an_old_call_without_a_confidence_still_loads():
    c = Calls.from_dict({"ev_low": 900.0, "ev_high": 1150.0})
    assert c.ev_conf == DEFAULT_CONFIDENCE


def test_the_memo_prices_the_band_against_the_confidence_claimed():
    from career.judgement import review
    from situations.library import get_case
    s = get_case("CALD")

    def nothing(_cid, _k):
        return False

    wide_at_low = Calls(ev_low=600.0, ev_high=1400.0, ev_conf=50)
    wide_at_high = Calls(ev_low=600.0, ev_high=1400.0, ev_conf=95)
    lo = next(f for f in review(s, wide_at_low, nothing)[0] if f.key == "ev")
    hi = next(f for f in review(s, wide_at_high, nothing)[0] if f.key == "ev")
    assert lo.ok is False, "2.3x wide at 50% confidence is a band that cannot be wrong"
    assert hi.ok is True, "the same band at 95% is what 95% is supposed to look like"


# ------------------------------------------------------- built from the save
def test_estimates_come_out_of_a_campaign_that_never_knew_about_them(tmp_path):
    """No new storage: a five-month-old save gets a curve as soon as a case resolves."""
    from career.model import Career
    from career.world import World

    c = Career()
    w = World()
    w.open_campaign(c)
    s = w.case("CALD")
    c.calls["CALD"] = Calls(ev_low=700.0, ev_high=900.0, ev_conf=70, day=12).to_dict()
    c.book.closed["CALD"] = {"pnl": 4.0, "path_label": "exchange"}

    from career.calibration import curve
    cu = curve(c, w)
    assert cu.n == 1
    e = cu.estimates[0]
    assert e.case_id == "CALD"
    assert e.conf == 70
    assert e.outcome == pytest.approx(s.hidden.ev_at_resolution)
    assert e.hit == (e.low <= s.hidden.ev_at_resolution <= e.high)


def test_a_closed_case_with_no_range_is_not_scored():
    from career.model import Career
    from career.world import World
    c, w = Career(), World()
    w.open_campaign(c)
    c.book.closed["CALD"] = {"pnl": 1.0, "path_label": "x"}
    from career.calibration import curve
    assert curve(c, w).n == 0, "you cannot be miscalibrated about a range you never gave"
