"""Decisions that arrive at you, and the two clocks that make them fair.

The properties worth enforcing are not "a decision exists". They are the three promises
the design makes, each of which is easy to break by accident:

1. **An absence never spends a deadline.** Desk days accrue in exactly one place.
2. **The offer never expires; only the fee does.** Decay is on the calendar, and floors
   at zero rather than going negative.
3. **The schedule is published on arrival.** Terms that rot invisibly are a trap.

Then that signing actually does something, through the one flag `Book.resolve` has always
read, so the solicitation route and the `join_group` action cannot disagree or double count.
"""
from __future__ import annotations

import ast
import inspect
from datetime import date, timedelta

import pytest

from analysis.portfolio import Book
from career import decisions as dec
from career.model import Career
from career.world import World, roll_day

KEY = "halc_consent"


# --------------------------------------------------------------------------- fixtures
def _career(face: float = 25.0) -> Career:
    """A campaign holding `face` of the Halcyon loan and nothing else."""
    c = Career()
    c.clock.ensure_started(date(2027, 1, 11))
    if face:
        c.book.execute("HALC", "HALC_TL", "buy", face)
    return c


def _arrive(c: Career) -> None:
    dec.check_arrivals(c, World())


@pytest.fixture
def held() -> Career:
    c = _career()
    _arrive(c)
    return c


# --------------------------------------------------------------------------- desk days
def test_a_desk_day_accrues_only_when_you_work():
    c = _career(0)
    assert c.clock.desk_day == 0
    roll_day(c, 8.0)
    roll_day(c, 8.0)
    assert c.clock.desk_day == 2
    assert c.clock.world_day == 2


def test_an_absence_moves_the_world_and_not_your_desk():
    """The one omission the whole design rests on."""
    c = _career(0)
    roll_day(c, 8.0)
    before_desk, before_world = c.clock.desk_day, c.clock.world_day
    c.clock.last_seen = "2027-01-11"
    gap = c.clock.catch_up(date(2027, 1, 23))
    assert gap == 12
    assert c.clock.world_day == before_world + 12, "the world should have moved"
    assert c.clock.desk_day == before_desk, "a day away is not a day at the desk"


def test_a_deadline_survives_the_longest_absence_the_game_allows(held):
    o, p = dec.live(held)[0]
    assert dec.desk_days_left(held, o, p) == o.desk_days
    held.clock.last_seen = (date.fromisoformat(held.clock.last_seen)
                            - timedelta(days=60)).isoformat()
    held.clock.catch_up(date(2027, 3, 20))          # capped at 30
    assert held.clock.world_day >= 30
    assert dec.desk_days_left(held, o, p) == o.desk_days, \
        "thirty days away must not spend a single working day"
    assert dec.live(held), "and the decision must still be open"


def test_the_countdown_runs_down_as_you_work(held):
    o, p = dec.live(held)[0]
    for expect in (5, 4, 3, 2, 1):
        roll_day(held, 8.0)
        p = dec.get(held, KEY)
        if p.open:
            assert dec.desk_days_left(held, o, p) == expect
    assert dec.get(held, KEY).open, "five days in, it is still answerable"


# --------------------------------------------------------------------------- arriving
def test_the_solicitation_only_reaches_a_holder():
    c = _career(0)
    assert dec.check_arrivals(c, World()) == []
    assert dec.live(c) == []
    c.book.execute("HALC", "HALC_TL", "buy", 10)
    assert dec.check_arrivals(c, World())
    assert len(dec.live(c)) == 1


def test_a_short_has_nothing_to_consent_with():
    c = _career(0)
    c.book.execute("HALC", "HALC_TL", "sell", 10)
    assert dec.held_face(c, dec.CATALOGUE[KEY]) == 0.0
    assert dec.check_arrivals(c, World()) == []


def test_it_arrives_once_and_not_again(held):
    assert dec.check_arrivals(held, World()) == []
    assert len(dec.live(held)) == 1


def test_it_parks_in_the_inbox(held):
    parked = held.parked()
    assert len(parked) == 1
    assert parked[0].kind == "decision"
    assert parked[0].case_id == "HALC"


# --------------------------------------------------------------------------- the ladder
def test_the_whole_step_down_is_printed_on_arrival(held):
    """Decay you cannot read before deciding to wait is a trap, not a decision."""
    body = held.parked()[0].body
    o = dec.CATALOGUE[KEY]
    for tier in o.tiers:
        assert tier.label in body, f"{tier.label} must be on the offer itself"
    assert "300bp" in body and "no fee" in body
    assert "6 working days" in body
    assert "does not expire" in body


def test_the_fee_decays_on_the_calendar_not_on_desk_days(held):
    o, p = dec.live(held)[0]
    assert dec.tier_now(held, o, p).fee_bp == 300.0
    held.clock.world_day += 14                      # the early deadline, still inside
    assert dec.tier_now(held, o, p).fee_bp == 300.0
    held.clock.world_day += 1                       # day 15
    assert dec.tier_now(held, o, p).fee_bp == 0.0


def test_the_ladder_is_the_market_convention():
    """Unsourced, the ladder was 200bp, 100bp, nothing. Cited in situations/CLAUDE.md, Calibration: the early
    tender or consent payment in a bond tender is $30 per $1,000 (300bp), paid to holders
    who answer by an early deadline ten business days after launch — fourteen calendar
    days — and nothing after it. Rain Carbon 2023: offer dated 26 July, early tender
    deadline 9 August, $30.00 early tender payment."""
    o = dec.CATALOGUE[KEY]
    assert [(t.through, t.fee_bp) for t in o.tiers] == [(14, 300.0), (dec.FOREVER, 0.0)]


def test_the_fee_floors_at_zero_and_the_offer_stays_open(held):
    o, p = dec.live(held)[0]
    held.clock.world_day += 4000
    assert dec.tier_now(held, o, p).fee_bp == 0.0
    assert dec.live(held), "a fee of nothing is not an expiry"
    r = dec.answer(held, KEY, "sign")
    assert r.ok
    assert dec.get(held, KEY).fee_cash == 0.0


@pytest.mark.parametrize("day,bp", [(0, 300), (6, 300), (7, 300), (14, 300), (15, 0), (99, 0)])
def test_every_rung_of_the_ladder(held, day, bp):
    o, p = dec.live(held)[0]
    held.clock.world_day = p.arrived_world + day
    assert dec.tier_now(held, o, p).fee_bp == bp


# --------------------------------------------------------------------------- signing
def test_signing_pays_the_fee_in_force_on_the_face_held(held):
    cash = held.book.cash
    r = dec.answer(held, KEY, "sign")
    assert r.ok
    p = dec.get(held, KEY)
    assert p.fee_bp == 300.0
    assert p.fee_cash == pytest.approx(0.75)        # 300bp on $25M
    assert held.book.cash == pytest.approx(cash + 0.75)


def test_waiting_past_the_early_deadline_forfeits_the_fee(held):
    held.clock.world_day += 15
    dec.answer(held, KEY, "sign")
    assert dec.get(held, KEY).fee_cash == pytest.approx(0.0)


def test_signing_sets_the_one_flag_resolution_reads(held):
    dec.answer(held, KEY, "sign")
    assert held.book.joined_group["HALC"] is True


def test_signing_changes_what_the_paper_pays(held):
    """The consequence is not the fee. It is which price the case resolves you at."""
    out = _career(); _arrive(out); dec.answer(out, KEY, "decline")
    dec.answer(held, KEY, "sign")
    signed = held.book.resolve("HALC")["pnl"]
    declined = out.book.resolve("HALC")["pnl"]
    assert signed > declined, "a participant must do better than an excluded lender"


def test_signing_restricts_the_name(held):
    dec.answer(held, KEY, "sign")
    ok, msg = held.book.execute("HALC", "HALC_TL", "buy", 5)
    assert not ok and "restricted" in msg.lower()


def test_declining_keeps_you_liquid(held):
    dec.answer(held, KEY, "decline")
    assert held.book.joined_group.get("HALC") is False
    ok, _ = held.book.execute("HALC", "HALC_TL", "sell", 5)
    assert ok, "an unrestricted lender can still trade the loan"


def test_signing_with_no_holding_is_refused():
    """You cannot consent with paper you do not own."""
    c = _career()
    _arrive(c)
    c.book.execute("HALC", "HALC_TL", "sell", 25)   # flat
    r = dec.answer(c, KEY, "sign")
    assert not r.ok and "nothing to consent" in r.headline.lower()
    assert dec.get(c, KEY).open, "a refused answer leaves the decision open"


def test_an_election_cannot_be_withdrawn(held):
    assert dec.answer(held, KEY, "sign").ok
    second = dec.answer(held, KEY, "decline")
    assert not second.ok and "already answered" in second.headline.lower()
    assert held.book.joined_group["HALC"] is True


def test_a_nonsense_answer_changes_nothing(held):
    r = dec.answer(held, KEY, "maybe")
    assert not r.ok
    assert dec.get(held, KEY).open


def test_answering_clears_the_parked_message(held):
    assert held.parked()
    dec.answer(held, KEY, "sign")
    assert not held.parked()


def test_answering_costs_no_hours(held):
    before = held.clock.hours_left
    dec.answer(held, KEY, "sign")
    assert held.clock.hours_left == before, "deciding is not research"


# --------------------------------------------------------------------------- lapsing
def test_running_out_of_working_days_is_recorded_as_a_decline(held):
    o = dec.CATALOGUE[KEY]
    for _ in range(o.desk_days):
        roll_day(held, 8.0)
    p = dec.get(held, KEY)
    assert p.answer == "lapsed"
    assert not dec.live(held)
    assert held.book.joined_group.get("HALC") is not True
    assert not held.parked(), "a lapsed decision stops asking"


def test_a_lapse_can_only_happen_on_a_day_you_worked(held):
    """The distinction the whole module exists to draw: absence is safe, inattention is not."""
    held.clock.last_seen = (date.fromisoformat(held.clock.last_seen)
                            - timedelta(days=30)).isoformat()
    held.clock.catch_up(date(2027, 2, 10))
    dec.sweep(held)
    assert dec.get(held, KEY).open, "thirty days away must not lapse anything"


def test_a_lapse_leaves_the_excluded_outcome(held):
    for _ in range(dec.CATALOGUE[KEY].desk_days):
        roll_day(held, 8.0)
    rec = held.book.resolve("HALC")
    assert rec["joined"] is False


# --------------------------------------------------------------------------- convergence
def test_approaching_the_group_yourself_sets_the_same_flag():
    """`join_group` promised a seat and a restriction and delivered neither."""
    from career.actions import do
    c = _career()
    c.character.standing = 60
    c.knowledge.unlock("HALC", "capstruct")
    c.knowledge.unlock("HALC", "docs")
    r = do(c, "HALC", "Halcyon Software Group", "join_group")
    assert r.ok, r.detail
    assert c.book.joined_group["HALC"] is True
    ok, msg = c.book.execute("HALC", "HALC_TL", "buy", 1)
    assert not ok and "restricted" in msg.lower()


def test_the_two_routes_cannot_double_count(held):
    from career.actions import do
    held.character.standing = 60
    held.knowledge.unlock("HALC", "capstruct")
    held.knowledge.unlock("HALC", "docs")
    assert do(held, "HALC", "Halcyon Software Group", "join_group").ok
    assert not dec.live(held), "walking to the group answers the solicitation it duplicates"
    paid = dec.get(held, KEY).fee_cash
    assert do(held, "HALC", "Halcyon Software Group", "join_group").ok is False
    assert dec.get(held, KEY).fee_cash == paid, "the fee is paid once"


# --------------------------------------------------------------------------- the save
def test_a_decision_survives_a_save_and_a_reload(held):
    held.clock.world_day += 9
    dec.answer(held, KEY, "sign")
    reloaded = Career.from_dict(held.to_dict())
    p = dec.get(reloaded, KEY)
    assert p is not None and p.answer == "sign"
    assert p.fee_cash == pytest.approx(0.75)        # day 9 is inside the early window
    assert reloaded.clock.desk_day == held.clock.desk_day


def test_a_save_written_before_any_of_this_still_loads():
    d = Career().to_dict()
    d.pop("decisions", None)
    d["clock"].pop("desk_day", None)
    c = Career.from_dict(d)
    assert c.decisions == {}
    assert c.clock.desk_day == 0
    assert dec.live(c) == []


# --------------------------------------------------------------------------- the line
def test_the_decision_layer_never_computes_an_answer():
    """Same line the action layer holds: this module moves access and money, never merit.

    Docstrings are stripped first, because the prose here deliberately *names* the things
    the code must not reach in order to say that it does not reach them.
    """
    tree = ast.parse(inspect.getsource(dec))
    for node in ast.walk(tree):
        if isinstance(node, (ast.Module, ast.ClassDef, ast.FunctionDef, ast.AsyncFunctionDef)):
            body = node.body
            if body and isinstance(body[0], ast.Expr) and isinstance(body[0].value, ast.Constant) \
                    and isinstance(body[0].value.value, str):
                node.body = body[1:] or [ast.Pass()]
    src = ast.unparse(tree)
    for forbidden in ("final_prices", "recovery", "waterfall", "ev_at_resolution",
                      "fulcrum", "hidden"):
        assert forbidden not in src, f"the decision layer must not reach {forbidden}"


def test_a_refused_signature_leaves_the_decision_parked(held):
    """`answer` used to un-park the message before it checked the holding. Sell the loan,
    type SIGN, and the refusal left the offer open with nothing parked: the status bar
    still showed six days left while MSG and the end of ADV said nothing was waiting."""
    assert len(held.parked()) == 1
    held.book.execute("HALC", "HALC_TL", "sell", 25.0)
    r = dec.answer(held, KEY, "sign")
    assert not r.ok
    assert dec.live(held), "the offer is still open"
    assert len(held.parked()) == 1, "and so it must still be waiting in the inbox"
    assert dec.answer(held, KEY, "decline").ok
    assert not held.parked()
