"""The negotiating table (career/table.py) and the late joiner's price (analysis/portfolio.py).

What has to hold: the negotiation divides a fixed pool and never enlarges it; the group's
gap stays inside the cited 11-15 points whatever is agreed; the other side follows a script
with no randomness; statistics open doors and never move a number; a round waits on the
desk-day clock; and nothing at the table carries the resolution.
"""
from __future__ import annotations

import ast
import inspect
import itertools
from datetime import date

import pytest

from analysis.portfolio import late_joiner_price
from career import decisions as dec
from career import table as tb
from career.model import Career
from career.world import World, roll_day
from situations.library import get_case

KEY = "halc_consent"
SC = tb.SCRIPTS[KEY]
HALC = get_case("HALC")
H = HALC.hidden
AMOUNT = HALC.tranche("HALC_TL").amount
FINAL, PART, EXCL = H.final_prices["HALC_TL"], H.participated_bonus["HALC_TL"], H.excluded_penalty["HALC_TL"]


def _career(face: float = 25.0, street: int = 20, standing: int = 10, docs: bool = True) -> Career:
    c = Career()
    c.clock.ensure_started(date(2027, 1, 11))
    c.book.execute("HALC", "HALC_TL", "buy", face)
    c.character.street, c.character.standing = street, standing
    if docs:
        c.knowledge.unlock("HALC", "capstruct")
        c.knowledge.unlock("HALC", "docs")
    dec.check_arrivals(c, World())
    return c


def _next_day(c: Career) -> None:
    roll_day(c, 8.0)


def _seated(walkaway="0.80", **kw) -> Career:
    c = _career(**kw)
    assert tb.move(c, KEY, "sit").ok
    assert tb.move(c, KEY, "walkaway", walkaway).ok
    return c


def _table(c):
    return tb.state(dec.get(c, KEY))


# --------------------------------------------------------------------------- the pool
FACES = (0.0, 5.0, 25.0, 100.0, 250.0)
RATIOS = (0.70, SC.published, 0.84, 0.90, 0.97)


@pytest.mark.parametrize("face,ratio", list(itertools.product(FACES, RATIOS)))
def test_the_pool_is_conserved(face, ratio):
    """The group, the late joiner and the lenders left out sum to the case's own pool:
    the tranche's resolution price on its full amount, which the case states directly."""
    price, p_new = late_joiner_price(FINAL, PART, EXCL, AMOUNT, face, ratio, SC.cap_face)
    share = (FINAL - EXCL) / (PART - EXCL)
    group = AMOUNT * share
    admitted = min(face, SC.cap_face)
    others_out = AMOUNT - group - face                  # lenders left out who are not you
    total = (group * p_new                              # the group, at par into the new paper
             + face * price                             # you, admitted and not
             + others_out * EXCL)                       # everyone else outside
    assert total == pytest.approx(FINAL * AMOUNT, rel=1e-12)
    assert admitted >= 0


@pytest.mark.parametrize("face,ratio", list(itertools.product(FACES, RATIOS)))
def test_the_group_gap_stays_inside_the_cited_range(face, ratio):
    _price, p_new = late_joiner_price(FINAL, PART, EXCL, AMOUNT, face, ratio, SC.cap_face)
    assert 11.0 <= p_new - EXCL <= 15.0, (face, ratio, p_new)


def test_with_nobody_joining_the_group_is_paid_the_case_price():
    _price, p_new = late_joiner_price(FINAL, PART, EXCL, AMOUNT, 0.0, 1.0, SC.cap_face)
    assert p_new == pytest.approx(PART, abs=1e-9)


@pytest.mark.parametrize("ratio", [SC.published, 0.84, 0.90, 0.97])
def test_any_ratio_the_table_can_reach_pays_between_out_and_in(ratio):
    price, _ = late_joiner_price(FINAL, PART, EXCL, AMOUNT, 25.0, ratio, SC.cap_face)
    assert EXCL < price < PART


def test_a_better_ratio_comes_out_of_the_group():
    _, lo = late_joiner_price(FINAL, PART, EXCL, AMOUNT, 50.0, 0.78, SC.cap_face)
    _, hi = late_joiner_price(FINAL, PART, EXCL, AMOUNT, 50.0, 0.95, SC.cap_face)
    assert hi < lo, "the group's paper must pay less when you win more of it"


# --------------------------------------------------------------------------- resolution
def _pnl(c):
    return c.book.resolve("HALC")["pnl"]


def test_three_tiers_at_resolution():
    """Founding member above a negotiated late joiner above the letter above staying out."""
    from career.actions import do
    founder = _career(standing=60)
    assert do(founder, "HALC", "Halcyon Software Group", "join_group").ok
    letter = _career(); assert dec.answer(letter, KEY, "sign").ok
    table = _career(); tb.move(table, KEY, "sit"); tb.move(table, KEY, "walkaway", "0.80")
    tb.move(table, KEY, "counter", "0.84"); _next_day(table)
    assert tb.move(table, KEY, "accept").ok
    out = _career(); dec.answer(out, KEY, "decline")
    a, b, t, d = _pnl(founder), _pnl(letter), _pnl(table), _pnl(out)
    assert a > t > b > d, (a, t, b, d)


def test_founding_terms_pay_exactly_the_group_price():
    from career.actions import do
    c = _career(standing=60)
    do(c, "HALC", "Halcyon Software Group", "join_group")
    assert "HALC" not in c.book.late_terms
    leg = c.book.resolve("HALC")["legs"][0]
    assert leg["final"] == pytest.approx(PART, abs=1e-12)


def test_the_letter_pays_the_late_price_on_the_engine():
    """Anchored to the engine's own arithmetic, not rebuilt here: what `resolve` pays a
    letter signer equals `late_joiner_price` at the published ratio, and sits below the
    group's price and above the excluded one."""
    c = _career(); dec.answer(c, KEY, "sign")
    leg = c.book.resolve("HALC")["legs"][0]
    want, _ = late_joiner_price(FINAL, PART, EXCL, AMOUNT, 25.0, SC.published, SC.cap_face)
    assert leg["final"] == pytest.approx(want, abs=1e-12)
    assert EXCL < leg["final"] < PART


def test_the_agreed_ratio_is_the_one_resolution_reads():
    c = _seated()
    tb.move(c, KEY, "counter", "0.84")
    _next_day(c)
    tb.move(c, KEY, "accept")
    agreed = _table(c)["ratio"]
    assert c.book.late_terms["HALC"]["ratio"] == agreed
    rec = c.book.resolve("HALC")
    assert rec["terms"]["ratio"] == agreed


def test_late_terms_survive_a_save():
    from analysis.portfolio import Book
    c = _career(); dec.answer(c, KEY, "sign")
    b = Book.from_dict(c.book.to_dict())
    assert b.late_terms == c.book.late_terms and b.late_terms["HALC"]["ratio"] == SC.published


# --------------------------------------------------------------------------- the script
def test_the_letter_offers_the_published_ratio_and_says_so():
    o = dec.offer(KEY)
    assert o.late_ratio == SC.published
    assert "$780 of the new facility" in o.body()


def test_a_fair_counter_is_met_part_way():
    c = _seated()
    m = tb.move(c, KEY, "counter", "0.84")
    t = _table(c)
    assert m.ok and SC.published < t["offer"] < 0.84


def test_their_offer_never_passes_the_ceiling_of_the_arguments_made():
    """Every sequence of counters and arguments over every round stays inside the script."""
    asks = ("0.80", "0.85", "0.90", "0.95", "0.99")
    moves = [("counter", a) for a in asks] + [("play", k.key) for k in SC.cards]
    for seq in itertools.product(moves, repeat=3):
        c = _seated(street=25, standing=40)
        for action, v in seq:
            tb.move(c, KEY, action, v)
            _next_day(c)
        t = _table(c)
        if t["closed"] in ("accepted",) and t.get("ratio", 1) < SC.published:
            continue                                      # you undercut their own offer
        assert SC.published - 1e-9 <= t["offer"] <= tb.ceiling(SC, t) + 1e-9, (seq, t)
        assert t["offer"] <= 0.97


def test_the_same_moves_give_the_same_answers():
    def run():
        c = _seated(street=25, standing=40)
        for a, v in (("counter", "0.90"), ("play", "DOCS"), ("counter", "0.88")):
            tb.move(c, KEY, a, v); _next_day(c)
        return [h[1] for h in _table(c)["history"]]
    assert run() == run()


def test_two_absurd_numbers_end_the_talks_and_leave_the_letter_open():
    c = _seated()
    tb.move(c, KEY, "counter", "0.99"); _next_day(c)
    m = tb.move(c, KEY, "counter", "0.99")
    assert m.ok and _table(c)["closed"] == "withdrawn"
    assert dec.get(c, KEY).open, "the solicitation itself stays open at the letter's terms"
    assert dec.answer(c, KEY, "sign").ok
    assert c.book.late_terms["HALC"]["ratio"] == SC.published


def test_undercutting_their_offer_closes_at_your_number():
    c = _seated()
    m = tb.move(c, KEY, "counter", "0.75")
    assert m.ok and _table(c)["closed"] == "accepted" and _table(c)["ratio"] == 0.75


def test_par_is_refused():
    c = _seated()
    assert not tb.move(c, KEY, "counter", "1000").ok


# --------------------------------------------------------------------------- access
def test_no_seat_without_street():
    c = _career(street=SC.seat_street - 1)
    m = tb.move(c, KEY, "sit")
    assert not m.ok and "Street" in m.lines[0]


def test_no_seat_without_paper():
    c = _career()
    c.book.execute("HALC", "HALC_TL", "sell", 25)
    assert not tb.move(c, KEY, "sit").ok


def test_street_buys_a_round_and_never_a_number():
    lo = _seated(street=SC.seat_street)
    hi = _seated(street=SC.extra_round_street, standing=90)
    assert tb.max_rounds(hi, SC) == tb.max_rounds(lo, SC) + 1
    for c in (lo, hi):
        for v in ("0.86", "0.84"):
            tb.move(c, KEY, "counter", v); _next_day(c)
    assert [h[1] for h in _table(lo)["history"]] == [h[1] for h in _table(hi)["history"]], \
        "the same moves must draw the same answers, whatever the statistics"


def test_an_argument_needs_its_work_and_its_door():
    no_docs = _seated(docs=False)
    assert not tb.move(no_docs, KEY, "play", "DOCS").ok
    low = _seated(standing=37)
    assert not tb.move(low, KEY, "play", "COURT").ok
    high = _seated(standing=38)
    assert tb.move(high, KEY, "play", "COURT").ok


def test_the_holdout_signs_if_you_wait():
    c = _seated(street=25)
    for v in ("0.82", "0.83"):
        tb.move(c, KEY, "counter", v); _next_day(c)
    can, why = tb.card_status(c, SC, _table(c), SC.cards[2])
    assert not can and "signed" in why


# --------------------------------------------------------------------------- the clock
def test_one_round_a_working_day():
    c = _seated()
    assert tb.move(c, KEY, "counter", "0.84").ok
    assert not tb.move(c, KEY, "counter", "0.84").ok
    _next_day(c)
    assert tb.move(c, KEY, "counter", "0.84").ok


def test_a_round_costs_an_hour():
    c = _seated()
    before = c.clock.hours_left
    tb.move(c, KEY, "counter", "0.84")
    assert c.clock.hours_left == pytest.approx(before - tb.TURN_HOURS)


def test_the_walkaway_line_comes_first_and_does_not_move():
    c = _career()
    tb.move(c, KEY, "sit")
    assert not tb.move(c, KEY, "counter", "0.84").ok
    tb.move(c, KEY, "walkaway", "0.80")
    tb.move(c, KEY, "counter", "0.84")
    assert not tb.move(c, KEY, "walkaway", "0.70").ok
    assert _table(c)["walkaway"] == 0.80


def test_unfinished_talks_lapse_into_a_decline_on_working_days_only():
    c = _seated()
    tb.move(c, KEY, "counter", "0.84")
    for _ in range(dec.CATALOGUE[KEY].desk_days):
        _next_day(c)
    assert dec.get(c, KEY).answer == "lapsed"
    assert _table(c)["closed"] == "lapsed"
    assert c.book.joined_group.get("HALC") is not True


def test_the_last_round_is_final():
    c = _seated()
    for v in ("0.84", "0.85", "0.86"):
        tb.move(c, KEY, "counter", v); _next_day(c)
    t = _table(c)
    if not t["closed"]:
        assert t["final"]
        assert not tb.move(c, KEY, "counter", "0.86").ok
        assert tb.move(c, KEY, "accept").ok


def test_walking_is_a_decline():
    c = _seated()
    m = tb.move(c, KEY, "walk")
    assert m.ok and dec.get(c, KEY).answer == "decline"
    assert c.book.joined_group.get("HALC") is False


# --------------------------------------------------------------------------- merit
def test_a_walkaway_below_your_own_breakeven_is_flagged():
    c = _seated(walkaway="0.05")
    be, _ = tb.breakeven(c, HALC)
    assert be is not None and be > 0.05
    f = tb.review(c, HALC, KEY)[0]
    assert f.ok is False


def test_accepting_below_your_own_line_is_flagged():
    c = _seated(walkaway="0.90")
    tb.move(c, KEY, "accept")
    found = {f.title: f.ok for f in tb.review(c, HALC, KEY)}
    assert found["You kept to your line"] is False


def test_walking_from_terms_your_numbers_like_is_flagged():
    c = _seated(walkaway="0.95")
    tb.move(c, KEY, "walk")
    found = {f.title: f.ok for f in tb.review(c, HALC, KEY)}
    assert found["Walking followed from your numbers"] is False


def test_the_outcome_is_only_marked_after_resolution():
    c = _seated()
    tb.move(c, KEY, "accept")
    assert tb.settle(c, HALC, KEY) == []
    c.book.resolve("HALC")
    after = tb.settle(c, HALC, KEY)
    assert after and "paid" in after[0].detail


# --------------------------------------------------------------------------- no answer key
SECRET = ("hidden", "final_prices", "participated_bonus", "excluded_penalty",
          "equity_final", "narrative", "lesson", "fulcrum_id")


def test_nothing_at_the_table_reads_the_resolution():
    """Every function but `settle` — which refuses until the case has closed — is clean."""
    tree = ast.parse(inspect.getsource(tb))
    dirty = []
    for node in ast.walk(tree):
        if isinstance(node, ast.FunctionDef) and node.name != "settle":
            src = ast.get_source_segment(inspect.getsource(tb), node) or ""
            body = "\n".join(l for l in src.splitlines() if not l.strip().startswith(("#", '"')))
            for w in SECRET:
                if w in body:
                    dirty.append(f"{node.name}: {w}")
    assert not dirty, dirty


def _shingles(t: str, n: int = 6) -> set:
    w = t.lower().split()
    return {" ".join(w[i:i + n]) for i in range(len(w) - n + 1)}


def test_the_screen_before_resolution_carries_no_outcome(tmp_path, monkeypatch):
    from career import model
    from web import server
    from web import terminal as T
    save = tmp_path / "career.json"
    monkeypatch.setattr(model, "SAVE_PATH", save)
    # save/load bind the path as a default argument, so SAVE_PATH alone is not enough
    monkeypatch.setattr(model.Career.save, "__defaults__", (save,))
    monkeypatch.setattr(model.Career.load.__func__, "__defaults__", (save,))
    g = server.Game()
    c = g.career
    c.clock.ensure_started(date(2027, 1, 11))
    c.book.execute("HALC", "HALC_TL", "buy", 25)
    c.character.street, c.character.standing = 30, 40
    c.knowledge.unlock("HALC", "capstruct"); c.knowledge.unlock("HALC", "docs")
    dec.check_arrivals(c, World())
    seen = [str(T.render(g, "DEC", None)), str(T.render(g, "TABLE", None))]
    for action, v in (("sit", ""), ("walkaway", "800"), ("play", "DOCS")):
        assert g.table(action, v)["ok"]
        seen.append(str(T.render(g, "TABLE", None)))
    _next_day(c)
    for action, v in (("play", "COURT"), ("accept", "")):
        assert g.table(action, v)["ok"]
        seen.append(str(T.render(g, "TABLE", None)))
    said = " ".join(seen)
    secret = _shingles(H.narrative) | _shingles(H.lesson)
    assert not (_shingles(said) & secret)
    assert H.path_label not in said
    for price in (f"{PART:.1f}", f"{EXCL:.1f}", f"{FINAL:.1f}"):
        assert f"paid {price}" not in said
    assert "AT RESOLUTION" not in said
    # and once it resolves, the same screen tells you
    c.book.resolve("HALC")
    assert "AT RESOLUTION" in str(T.render(g, "TABLE", None))


@pytest.mark.parametrize("line, ok, side", [("0.82", False, "above it"), ("0.75", True, "right place"),
                                            ("0.55", False, "below it")])
def test_the_line_against_the_outcome_says_which_side_it_missed(line, ok, side):
    """True breakeven on Halcyon is 32 / 45 = $711: a line is marked on its distance, and the
    finding says which way it missed and what that would have cost."""
    c = _seated(walkaway=line)
    tb.move(c, KEY, "accept")
    c.book.resolve("HALC")
    f = tb.settle(c, HALC, KEY)[0]
    assert f.ok is ok
    assert side in f.detail
