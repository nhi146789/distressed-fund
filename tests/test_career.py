"""The career layer.

Three design decisions are enforced here rather than merely documented, because a rule
nobody tests is a rule that quietly stops being true:

1. The world moves on the real calendar; the desk does not. News accrues while you are
   away. Nothing that needs a decision from you is decided without you.
2. Reputation gates access, never correctness. No statistic in this module touches a
   recovery, a price or a waterfall.
3. Time is the binding constraint. A day holds eight hours and everything costs some.
"""
from __future__ import annotations

from datetime import date, timedelta
from pathlib import Path

import pytest

from career.actions import ACTIONS, BY_KEY, do, offers
from career.model import RANKS, Career, Character, Clock
from career.world import World
from situations.library import get_case


# --------------------------------------------------------------------------- character
def test_rank_and_risk_budget_rise_together():
    c = Character()
    assert c.rank == "Analyst"
    first_budget = c.capital
    c.xp = RANKS[2][1]
    assert c.rank == "Portfolio Manager"
    assert c.capital > first_budget


def test_credibility_flexes_the_budget_in_both_directions():
    low, high = Character(credibility=5), Character(credibility=95)
    assert low.capital < high.capital
    assert low.rank == high.rank, "credibility is not rank"


def test_stats_are_bounded_and_award_reports_what_moved():
    c = Character(standing=98)
    notes = c.award(xp=10, standing=10)
    assert c.standing == 100, "a stat may not exceed 100"
    assert any("XP" in n for n in notes) and any("Standing" in n for n in notes)
    c.award(standing=-500)
    assert c.standing == 0, "a stat may not go negative"


def test_a_promotion_is_announced():
    c = Character(xp=RANKS[1][1] - 1)
    notes = c.award(xp=1)
    assert any("Promoted" in n for n in notes)


def test_progress_to_the_next_rank_is_a_fraction():
    c = Character(xp=RANKS[1][1] // 2)
    assert 0.0 < c.progress() < 1.0
    top = Character(xp=RANKS[-1][1] + 1)
    assert top.next_rank is None and top.progress() == 1.0


# --------------------------------------------------------------------------- the clock
def test_the_world_advances_by_the_real_days_that_passed():
    c = Clock()
    today = date(2026, 11, 12)
    c.ensure_started(today)
    assert c.world_day == 0
    gap = c.catch_up(today + timedelta(days=5))
    assert gap == 5 and c.world_day == 5


def test_a_long_absence_is_capped_rather_than_punished():
    c = Clock()
    c.ensure_started(date(2026, 1, 1))
    assert c.catch_up(date(2027, 1, 1)) == 30, "a year away should not cost a year of situations"


def test_returning_the_same_day_moves_nothing():
    c = Clock()
    today = date(2026, 11, 12)
    c.ensure_started(today)
    assert c.catch_up(today) == 0 and c.world_day == 0


def test_the_day_resets_to_a_full_budget_of_hours():
    c = Clock(hours_left=0.5)
    c.ensure_started(date(2026, 11, 12))
    c.catch_up(date(2026, 11, 13))
    assert c.hours_left == 8.0


# --------------------------------------------------------------------------- the save
def test_a_campaign_survives_a_round_trip(tmp_path: Path):
    c = Career()
    c.character.award(xp=400, standing=12)
    c.knowledge.unlock("CALD", "filings")
    c.post("news", "8-K", "Something happened", "Body text", case_id="CALD")
    c.post("decision", "Group counsel", "Join or not", "Decide.", case_id="CALD", parked=True)
    c.ic_approved["CALD"] = 42.0
    path = c.save(tmp_path / "career.json")

    back = Career.load(path)
    assert back is not None
    assert back.character.xp == c.character.xp and back.character.rank == c.character.rank
    assert back.knowledge.has("CALD", "filings")
    assert len(back.inbox) == 2 and len(back.parked()) == 1
    assert back.ic_approved["CALD"] == 42.0


def test_a_missing_save_is_a_fresh_start_and_a_corrupt_one_is_not(tmp_path: Path):
    """A corrupt save used to be "a fresh start", and the fresh start was saved over it.

    That is how a campaign was lost on 21 Nov 2026. Missing is still a new campaign;
    unreadable is now an error that leaves the file alone. See test_save_safety.py.
    """
    import pytest
    from career.model import UnreadableSave
    assert Career.load(tmp_path / "nothing.json") is None
    bad = tmp_path / "bad.json"
    bad.write_text("{not json")
    with pytest.raises(UnreadableSave):
        Career.load(bad)
    assert bad.read_text() == "{not json"


# --------------------------------------------------------------------------- actions
def test_nothing_is_available_before_the_name_is_screened():
    c = Career()
    available = [o.action.key for o in offers(c, "CALD", "Early stress") if o.available]
    assert available == ["screen"]


def test_an_action_spends_the_hours_it_costs():
    c = Career()
    do(c, "CALD", "Calderon Stores", "screen")
    before = c.clock.hours_left
    do(c, "CALD", "Calderon Stores", "filings")
    assert c.clock.hours_left == pytest.approx(before - BY_KEY["filings"].hours)


def test_the_day_runs_out_and_the_refusal_explains_why():
    c = Career()
    do(c, "CALD", "Calderon Stores", "screen")      # prerequisites met, so hours are the blocker
    c.clock.hours_left = 0.25
    r = do(c, "CALD", "Calderon Stores", "filings")
    assert not r.ok and "hours" in r.headline.lower()
    assert c.clock.hours_left == 0.25, "a refused action costs nothing"


def test_a_full_name_cannot_be_worked_in_one_day():
    """The whole design rests on this: eight hours does not cover one company."""
    research = ["screen", "filings", "capstruct", "industry", "model", "comps", "docs"]
    assert sum(BY_KEY[k].hours for k in research) > 8.0


def test_an_action_with_unmet_prerequisites_is_offered_but_not_available():
    c = Career()
    o = next(o for o in offers(c, "CALD", "Early stress") if o.action.key == "model")
    assert not o.available and "filings" in o.reason


def test_access_gates_refuse_without_blocking_the_work():
    """Low Standing means counsel does not call back. The document is still readable."""
    c = Career()
    do(c, "CALD", "Calderon Stores", "screen")
    do(c, "CALD", "Calderon Stores", "capstruct")
    refused = do(c, "CALD", "Calderon Stores", "call_counsel")
    assert not refused.ok and not c.knowledge.has("CALD", "docs")
    assert c.clock.hours_left >= 3.5, "the long way round must still fit in the day"
    long_way = do(c, "CALD", "Calderon Stores", "docs")
    assert long_way.ok and c.knowledge.has("CALD", "docs")


def test_the_gate_opens_when_the_stat_is_high_enough():
    c = Career()
    c.character.standing = 60
    do(c, "CALD", "Calderon Stores", "screen")
    do(c, "CALD", "Calderon Stores", "capstruct")
    r = do(c, "CALD", "Calderon Stores", "call_counsel")
    assert r.ok and c.knowledge.has("CALD", "docs")


def test_the_phone_call_is_cheaper_than_reading_it_yourself():
    assert BY_KEY["call_counsel"].hours < BY_KEY["docs"].hours / 2


def _good_calls(c, case_id="CALD"):
    """A memo that hangs together: every number consistent with the others."""
    from career.judgement import Calls, _fulcrum_at
    from situations.library import get_case
    from analysis.scorecard import ebitda_band
    s = get_case(case_id)
    lo, hi = ebitda_band(case_id)
    ev_mid = s.hidden.ev_at_resolution
    c.calls[case_id] = Calls(
        fulcrum=_fulcrum_at(s, ev_mid), ebitda=(lo + hi) / 2,
        ev_low=ev_mid * 0.85, ev_high=ev_mid * 1.15,
        lme=sorted(__import__("analysis.scorecard", fromlist=["lme_truth"]).lme_truth(case_id)),
        direction="long", conviction=2).to_dict()


def test_the_committee_will_not_price_a_memo_that_does_not_exist():
    """The change that matters: hours logged buy nothing without a written view."""
    c = Career()
    c.clock.hours_left = 60
    for k in ("screen", "filings", "capstruct", "industry", "model", "comps", "docs", "memo"):
        do(c, "CALD", "Calderon Stores", k)
    r = do(c, "CALD", "Calderon Stores", "ic")
    assert not r.ok and r.approved is None and "CALD" not in c.ic_approved
    assert "fulcrum" in r.detail


def test_offers_and_do_agree_that_the_memo_comes_first():
    c = Career()
    c.clock.hours_left = 60
    for k in ("screen", "filings", "capstruct", "memo"):
        do(c, "CALD", "Calderon Stores", k)
    o = next(x for x in offers(c, "CALD", "Early stress") if x.action.key == "ic")
    assert not o.available and "MEMO" in o.reason


def test_a_memo_that_argues_with_itself_is_sent_back():
    from career.judgement import Calls
    c = Career()
    c.clock.hours_left = 60
    for k in ("screen", "filings", "capstruct", "industry", "model", "comps", "docs", "memo"):
        do(c, "CALD", "Calderon Stores", k)
    c.calls["CALD"] = Calls(fulcrum="CALD_TL", ebitda=9_999, ev_low=10, ev_high=9_000,
                            lme=["uptier"], direction="long", conviction=5).to_dict()
    r = do(c, "CALD", "Calderon Stores", "ic")
    assert not r.ok and "hang together" in r.detail
    assert "CALD" not in c.ic_approved


def test_a_coherent_memo_is_approved():
    c = Career()
    c.clock.hours_left = 60
    for k in ("screen", "filings", "capstruct", "industry", "model", "comps", "docs", "memo"):
        do(c, "CALD", "Calderon Stores", k)
    _good_calls(c)
    r = do(c, "CALD", "Calderon Stores", "ic")
    assert r.ok and r.approved and r.approved > 0
    assert c.ic_approved["CALD"] == r.approved


def test_a_better_memo_buys_more_size_than_more_hours():
    """The whole reason the committee was rewritten: thinking should pay, grinding not."""
    from career.judgement import Calls

    full = ["screen", "filings", "capstruct", "industry", "model", "comps", "docs", "memo"]

    def approved(keys, calls, credibility=20) -> float:
        c = Career()
        c.character.credibility = credibility
        c.clock.hours_left = 80
        for k in keys:
            do(c, "CALD", "Calderon Stores", k)
        if calls == "good":
            _good_calls(c)
        else:
            c.calls["CALD"] = calls.to_dict()
        return do(c, "CALD", "Calderon Stores", "ic").approved or 0.0

    sloppy = Calls(fulcrum="CALD_TL", ebitda=400, ev_low=100, ev_high=3_000,
                   lme=[], direction="long", conviction=4)
    # Every hour logged, a careless memo.
    grind = approved(full, sloppy)
    # Half the work, a memo that hangs together.
    think = approved(["screen", "filings", "capstruct", "docs", "memo"], "good")
    assert think > grind, "a coherent memo on less work must beat a careless one on all of it"
    assert approved(full, "good", 90) > approved(full, "good", 20), "credibility still flexes"


def test_calling_nothing_breaks_is_marked_right_where_every_claim_is_paid():
    """NRTH pays every claim: its hidden fulcrum is "", and the right call is "NONE".
    The committee's correctness marking must agree with the scorecard on that."""
    from career.judgement import Calls, mark
    from situations.library import get_case
    s = get_case("NRTH")
    assert s.hidden.fulcrum_id == "", "the case this test is about must be one where nothing breaks"

    def finding(call):
        return next(f for f in mark(s, Calls(fulcrum=call), 0.0)[0] if f.key == "fulcrum")

    right = finding("NONE")
    assert right.ok is True, right.detail
    assert right.detail.endswith("it was nothing breaks")
    for tid in ("NRTH_SN", "NRTH_UN"):
        assert finding(tid).ok is False, f"{tid} does not break at NRTH"


def test_a_hearing_is_only_offered_in_a_filed_case():
    c = Career()
    do(c, "MERI", "Meridian Freight", "screen")
    keys = {o.action.key for o in offers(c, "MERI", "In Chapter 11")}
    assert "hearing" in keys
    keys = {o.action.key for o in offers(c, "CALD", "Early stress")}
    assert "hearing" not in keys


def test_working_a_name_puts_it_on_your_coverage_list():
    c = Career()
    do(c, "CALD", "Calderon Stores", "screen")
    assert "CALD" in c.covered


def test_no_action_touches_a_price_a_recovery_or_a_waterfall():
    """Reputation gates access, not correctness. This is the line that must not move."""
    import inspect

    import career.actions as mod
    src = inspect.getsource(mod)
    for forbidden in ("final_prices", "recovery", "waterfall", "ev_at_resolution", "fulcrum"):
        assert forbidden not in src, f"the action layer must not reach {forbidden}"


# --------------------------------------------------------------------------- the world
def test_the_authored_cases_arrive_in_the_first_three_weeks():
    w = World()
    authored = [l for l in w.schedule() if l.authored]
    assert len(authored) == 6
    assert max(l.arrival_day for l in authored) <= 21


def test_the_screen_fills_faster_than_you_can_work_it():
    """Twelve names by the end of the first fortnight, against about nine days of capacity."""
    w = World()
    assert len(w.live(14)) >= 10
    assert len(w.live(0)) <= 3, "the first morning should not be a wall of names"


def test_every_listed_name_resolves_to_a_situation():
    w = World()
    for l in w.schedule():
        s = w.case(l.case_id)
        assert s.id == l.case_id and s.tranches


def test_an_authored_case_is_never_shadowed_by_a_generated_one():
    w = World()
    from situations.library import case_ids
    for cid in case_ids():
        assert w.case(cid).hidden.lesson, "authored case missing"
        assert any(l.authored and l.case_id == cid for l in w.schedule())


def test_the_same_seed_gives_the_same_deal_flow():
    assert World(7).schedule() == World(7).schedule()
    assert World(7).schedule() != World(8).schedule()


def test_catching_up_posts_news_and_arrivals_but_resolves_nothing():
    w, c = World(), Career()
    c.clock.ensure_started(date(2026, 11, 12))
    w.open_campaign(c)
    c.covered = ["CALD"]
    c.post("decision", "Group counsel", "Join the co-op?", "Sign by Friday.",
           case_id="CALD", parked=True)
    c.clock.world_day = 20
    summary = w.catch_up(c, 20)
    assert summary, "twenty days should produce something to read"
    assert any(m.kind == "news" for m in c.inbox)
    assert len(c.parked()) == 1, "a decision must still be waiting"
    assert all(m.kind != "resolution" for m in c.inbox)


def test_catching_up_on_no_days_does_nothing():
    w, c = World(), Career()
    w.open_campaign(c)
    before = len(c.inbox)
    assert w.catch_up(c, 0) == []
    assert len(c.inbox) == before


def test_opening_a_campaign_explains_the_rules_once():
    w, c = World(), Career()
    w.open_campaign(c)
    system = [m for m in c.inbox if m.kind == "system"]
    assert len(system) == 1
    assert "eight hours" in system[0].body
    assert c.unread(), "the first morning should have unread mail"


def test_every_action_is_reachable_and_well_formed():
    for a in ACTIONS:
        assert a.hours > 0 and a.label and a.blurb
        if a.stat:
            assert a.stat in ("standing", "street", "credibility") and a.refusal
        for n in a.needs:
            assert n in {x.unlocks for x in ACTIONS if x.unlocks}


# --------------------------------------------- the gate lives in the engine, not the view
def test_an_action_cannot_be_done_before_its_prerequisites():
    """Two interfaces reach `do` now. A view that forgets to grey a button must not be
    able to buy an outcome the player has not earned."""
    c = Career()
    c.clock.hours_left = 40
    r = do(c, "CALD", "Calderon Stores", "memo")
    assert not r.ok and "filings" in r.detail
    assert not c.knowledge.has("CALD", "memo")
    assert c.clock.hours_left == 40, "a refused action costs no time"


def test_the_same_work_cannot_be_done_twice():
    c = Career()
    c.clock.hours_left = 40
    do(c, "CALD", "Calderon Stores", "screen")
    before = c.clock.hours_left
    again = do(c, "CALD", "Calderon Stores", "screen")
    assert not again.ok and "already" in again.headline.lower()
    assert c.clock.hours_left == before


def test_an_unknown_action_is_refused_rather_than_raising():
    c = Career()
    r = do(c, "CALD", "Calderon Stores", "embezzle")
    assert not r.ok and not r.detail.startswith("Traceback")


def test_a_hearing_cannot_be_attended_in_a_case_that_has_not_filed():
    c = Career()
    c.clock.hours_left = 40
    do(c, "CALD", "Calderon Stores", "screen")
    r = do(c, "CALD", "Calderon Stores", "hearing", stage="Early stress")
    assert not r.ok
    assert not c.knowledge.has("CALD", "hearing")


def test_everything_offers_allows_actually_runs():
    """The two gates must agree: anything `offers` marks available must succeed."""
    c = Career()
    c.clock.hours_left = 200
    c.character.standing = 80
    _good_calls(c, "MERI")
    for _ in range(40):
        ready = [o for o in offers(c, "MERI", "In Chapter 11") if o.available]
        if not ready:
            break
        r = do(c, "MERI", "Meridian Freight", ready[0].action.key, "In Chapter 11")
        assert r.ok, f"offers allowed {ready[0].action.key} but do refused: {r.detail}"


# ------------------------------------------------- committing and resolving on the clock
def test_the_book_survives_a_save(tmp_path: Path):
    c = Career()
    ok, _ = c.book.execute("CALD", "CALD_TL", "buy", 5.0)
    assert ok
    cash, n = c.book.cash, len(c.book.positions)
    back = Career.load(c.save(tmp_path / "c.json"))
    assert back.book.cash == pytest.approx(cash) and len(back.book.positions) == n


def test_committing_closes_trading_and_sets_a_resolution_date():
    w, c = World(), Career()
    w.open_campaign(c)
    c.book.execute("CALD", "CALD_TL", "buy", 5.0)
    r = w.commit(c, "CALD")
    assert r["ok"] and r["resolves"] > c.clock.world_day
    ok, msg = c.book.execute("CALD", "CALD_TL", "buy", 5.0)
    assert not ok and "committed" in msg.lower()


def test_a_committed_case_resolves_on_its_own_clock():
    """The one thing that happens without you, and only because you already decided."""
    w, c = World(), Career()
    w.open_campaign(c)
    c.book.execute("CALD", "CALD_TL", "buy", 10.0)
    day = w.commit(c, "CALD")["resolves"]
    c.clock.world_day = day - 1
    assert w.resolve_due(c) == [], "it must not resolve early"
    c.clock.world_day = day
    done = w.resolve_due(c)
    assert len(done) == 1 and done[0]["case_id"] == "CALD"
    assert "CALD" in c.book.closed and "CALD" not in c.commitments


def test_an_uncommitted_case_never_resolves_on_its_own():
    w, c = World(), Career()
    w.open_campaign(c)
    c.book.execute("PINE", "PINE_1L", "buy", 5.0)
    c.clock.world_day = 900
    assert w.resolve_due(c) == []
    assert "PINE" not in c.book.closed


def test_resolution_is_reported_and_pays_what_the_waterfall_says():
    w, c = World(), Career()
    w.open_campaign(c)
    c.book.execute("NRTH", "NRTH_SN", "buy", 10.0)
    entry = c.book.positions[("NRTH", "NRTH_SN")].avg_price
    day = w.commit(c, "NRTH")["resolves"]
    c.clock.world_day = day
    rec = w.resolve_due(c)[0]
    final = get_case("NRTH").hidden.final_prices["NRTH_SN"]
    assert rec["legs"][0]["final"] == pytest.approx(final)
    assert rec["pnl"] == pytest.approx(10.0 * (final - entry) / 100, abs=0.01)
    # The debrief reaches the player, with the narrative and the lesson in it.
    msgs = [m for m in c.inbox if m.case_id == "NRTH"]
    assert any(get_case("NRTH").hidden.lesson.split(".")[0] in m.body for m in msgs)


def test_catching_up_resolves_what_is_due_and_says_so():
    w, c = World(), Career()
    w.open_campaign(c)
    c.book.execute("CALD", "CALD_TL", "buy", 5.0)
    day = w.commit(c, "CALD")["resolves"]
    c.clock.world_day = day + 2
    summary = w.catch_up(c, 30)
    assert any("resolved" in s for s in summary), summary


# --------------------------------------------------------------------------- screening
def test_screening_buys_something_it_did_not_buy_before():
    """A turnstile is not a decision. The half hour has to produce the one page."""
    import json

    import web.server as S
    from web.terminal import render
    g = S.Game()
    g.career.knowledge.unlocked = {}
    before = json.dumps(render(g, "DES", "PINE"))
    g.career.knowledge.unlock("PINE", "screened")
    after = json.dumps(render(g, "DES", "PINE"))
    assert len(after) > len(before) * 1.8, "screening still reveals nothing"
    assert "THE ONE PAGE" in after and "THE ONE PAGE" not in before


def test_an_unscreened_name_does_not_give_away_the_analysis():
    """Leverage, liquidity and the situation used to be free on DES, which is what made
    the screen a turnstile: there was nothing left for it to reveal."""
    import json

    import web.server as S
    from web.terminal import render
    g = S.Game()
    g.career.knowledge.unlocked = {}
    text = json.dumps(render(g, "DES", "PINE")).lower()
    # The row labels of the one page, not the words — the unscreened page is allowed to
    # say what screening would buy, it just may not hand over the figures.
    for leaked in ("runway at this burn", "interest cover", "gross / net",
                   "long-run recovery", "leverage through it"):
        assert leaked not in text, f"an unscreened name still shows {leaked}"
    assert "the situation" not in text, "the write-up is what the half hour is for"


def test_screening_never_gives_away_what_the_work_is_for():
    """Access, not correctness: the one page is public data assembled, not an answer."""
    import json

    import web.server as S
    from web.terminal import render
    g = S.Game()
    for cid in ("PINE", "CALD", "HALC"):
        g.career.knowledge.unlocked = {cid: ["screened"]}
        text = json.dumps(render(g, "DES", cid)).lower()
        for secret in ("fulcrum", "uptier", "drop-down", "double dip", "recovers at",
                       "ev at resolution"):
            assert secret not in text, f"{cid}: screening leaks {secret}"


# --------------------------------------------------------------------- the live readout
def test_the_memo_says_what_it_can_before_the_memo_is_finished():
    """The committee pass used to wait for all five calls, which meant it only ever spoke
    after he had stopped thinking. A memo that argues with itself should say so while it
    is still cheap to change your mind."""
    import json

    import web.server as S
    from career.judgement import Calls
    from web.terminal import render

    g = S.Game()
    g.career.knowledge.unlocked = {"CALD": ["screened", "filings", "capstruct"]}
    empty = render(g, "MEMO", "CALD")
    assert any(b["type"] == "readout" for b in empty["blocks"]), "no readout on a blank memo"
    assert any(b["type"] == "chips" for b in empty["blocks"])

    # One call in, and the readout already has something to say about it.
    g.career.calls["CALD"] = Calls(ebitda=122.0).to_dict()
    one = render(g, "MEMO", "CALD")
    lev = _card(one, "LEVERAGE, YOURS")
    assert lev["value"].endswith("x"), "an EBITDA was called and leverage was not computed"
    assert "management prints" in lev["note"]
    assert json.dumps(one) != json.dumps(empty)


def test_the_readout_catches_a_fulcrum_that_argues_with_its_own_valuation():
    """The single most useful thing it can say, and the reason it runs live."""
    import web.server as S
    from career.judgement import Calls, _fulcrum_at
    from situations.library import get_case
    from web.terminal import render

    g = S.Game()
    g.career.knowledge.unlocked = {"CALD": ["screened", "filings", "capstruct"]}
    s = get_case("CALD")
    mid = 1000.0
    implied = _fulcrum_at(s, mid)
    wrong = next(t.id for t in s.tranches if t.id != implied)

    g.career.calls["CALD"] = Calls(ev_low=900.0, ev_high=1100.0, fulcrum=wrong).to_dict()
    card = _card(render(g, "MEMO", "CALD"), "YOUR VALUE BREAKS AT")
    assert card["c"] == "r", "the disagreement was not flagged"
    assert "you called" in card["note"]

    g.career.calls["CALD"] = Calls(ev_low=900.0, ev_high=1100.0, fulcrum=implied).to_dict()
    card = _card(render(g, "MEMO", "CALD"), "YOUR VALUE BREAKS AT")
    assert card["c"] == "g"
    assert "that is what you called" in card["note"]


def test_the_live_readout_never_tells_him_the_answer():
    """Same line the whole application holds. Every figure on it has to be a consequence
    of something he typed, or public, and never the resolution."""
    import json

    import web.server as S
    from career.judgement import Calls
    from web.terminal import _memo_readout
    from situations.library import case_ids, get_case

    g = S.Game()
    calls = Calls(ebitda=120.0, ev_low=900.0, ev_high=1150.0, conviction=5,
                  direction="long")
    for cid in case_ids():
        s = get_case(cid)
        g.career.knowledge.unlocked = {cid: ["screened", "filings", "capstruct", "docs"]}
        blob = json.dumps(_memo_readout(g, s, calls)).lower()
        for secret in ("fulcrum_truth", "at resolution", "recovers at", "ev_at_resolution"):
            assert secret not in blob, f"{cid}: the readout leaks {secret}"
        # The one figure that would give it away outright.
        assert f"{s.hidden.ev_at_resolution:,.0f}" not in blob, f"{cid}: the answer is on screen"


def _card(screen, label):
    ro = next(b for b in screen["blocks"] if b["type"] == "readout")
    return next(c for c in ro["cards"] if c["label"] == label)


# ------------------------------------------------------- what a screen costs you
def test_the_maturity_ladder_is_not_free():
    """CAP charges 1.5 hours for the capital structure and MAT was handing over most of
    it to anyone who typed four letters. A gate on one screen and not on the one beside
    it is not a gate."""
    import json

    import web.server as S
    from web.terminal import render

    g = S.Game()
    g.career.knowledge.unlocked = {"CALD": ["screened"]}
    s = g.world.case("CALD")
    shut = json.dumps(render(g, "MAT", "CALD"))
    for t in s.tranches:
        assert t.name[:28] not in shut, f"{t.name} is on MAT before the work is done"

    g.career.knowledge.unlocked = {"CALD": ["screened", "capstruct"]}
    opened = json.dumps(render(g, "MAT", "CALD"))
    assert any(t.name[:28] in opened for t in s.tranches), "and it should open afterwards"
    assert "MATURES" in opened and len(opened) > len(shut)


def test_step_one_does_not_narrate_a_name_you_have_not_screened():
    """`why_capital` is 555 characters of case narrative and SU was giving it away."""
    import json

    import web.server as S
    from web.terminal import render

    g = S.Game()
    s = g.world.case("CALD")
    probe = s.why_capital[20:90]
    g.career.knowledge.unlocked = {}
    assert probe not in json.dumps(render(g, "SU", "CALD"))
    g.career.knowledge.unlocked = {"CALD": ["screened"]}
    assert probe in json.dumps(render(g, "SU", "CALD"))


# ------------------------------------------------------- valuation on your own number
def test_the_football_field_follows_the_ebitda_you_called():
    """The game taught you to strip the add-backs and then valued on management's number
    anyway. On Calderon that was 318 points at the top of the range."""
    import web.server as S
    from analysis.metrics import football_field
    from career.judgement import Calls

    g = S.Game()
    g.career.knowledge.unlocked = {"CALD": ["screened", "comps"]}
    g.career.calls, g.career.excluded = {}, {}
    s = g.world.case("CALD")
    mgmt = float(football_field(s, s.ltm.adjusted_ebitda)["High $M"].max())

    g.career.calls["CALD"] = Calls(ebitda=s.years[-1].honest_ebitda).to_dict()
    from web.terminal import render
    import json
    blob = json.dumps(render(g, "VAL", "CALD"))
    yours = float(football_field(s, s.years[-1].honest_ebitda)["High $M"].max())
    assert yours < mgmt, "the honest number should produce a lower field"
    assert f"{yours:,.0f}" in blob, "VAL is not drawing the field on the called EBITDA"
    assert "ON THE EBITDA YOU CALLED" in blob


def test_a_comp_can_be_thrown_out_and_the_field_narrows():
    import web.server as S
    from analysis.metrics import football_field
    g = S.Game()
    g.career.knowledge.unlocked = {"CALD": ["screened", "comps"]}
    g.career.excluded = {}
    s = g.world.case("CALD")
    before = float(football_field(s, s.ltm.adjusted_ebitda)["High $M"].max())
    r = g.exclude_comp("CALD", 1)
    assert r["ok"]
    after = float(football_field(s, s.ltm.adjusted_ebitda, None,
                                 set(g.career.excluded["CALD"]))["High $M"].max())
    assert after < before, "dropping the richest comp should lower the top of the range"
    # and it toggles back
    g.exclude_comp("CALD", 1)
    assert g.career.excluded["CALD"] == []


def test_you_cannot_throw_out_every_comparable():
    """A field with nothing in it is not a view."""
    import web.server as S
    g = S.Game()
    g.career.excluded = {}
    s = g.world.case("CALD")
    for i in range(1, len(s.comps)):
        assert g.exclude_comp("CALD", i)["ok"]
    r = g.exclude_comp("CALD", len(s.comps))
    assert not r["ok"] and "not a view" in r["msg"]


def test_an_excluded_set_survives_a_save():
    from career.model import Career
    c = Career()
    c.excluded["CALD"] = ["National home chain, investment grade"]
    assert Career.from_dict(c.to_dict()).excluded["CALD"] == [
        "National home chain, investment grade"]
    d = Career().to_dict()
    d.pop("excluded")
    assert Career.from_dict(d).excluded == {}, "a save written before this still loads"


def test_a_resolution_line_reads_like_money_and_keeps_its_proper_nouns():
    """It printed "$-0.4M" and lower-cased the path label into "after the lme" and "the
    fifth circuit"."""
    from career.world import _signed_money, _resolved_line
    assert _signed_money(-0.391) == "-$0.4M"
    assert _signed_money(0.07) == "+$0.1M"
    line = _resolved_line("Halcyon Software Group",
                          "Non-pro-rata uptier, then litigation in the Fifth Circuit", -0.37)
    assert "Fifth Circuit" in line and "-$0.4M" in line and "$-" not in line
