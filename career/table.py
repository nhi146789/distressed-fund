"""The table: negotiating your way into a liability management transaction.

A consent solicitation is a letter with terms on it. For a holder who has done the work and
whom the market knows, it is also the opening of a conversation. This module is that
conversation: rounds of offer and counter-offer with a named counterparty, on the same
desk-day clock as the letter, ending in a deal, a walk-out or a lapse.

**What is negotiated is a document term, never a price.** Members of the ad hoc group
exchanged their loans at par into the new super-priority facility. A lender who arrives
later is offered a worse exchange ratio — so many dollars of new facility for each $1,000
of old loan — and that ratio is the whole of the negotiation. What a dollar of the new
facility is worth is decided by the case's resolution and nowhere else, so nothing on the
table carries it (Empire Today: the group exchanged at 93 and the out-group at 82; Pari
Passu Ed. 176, cited in `situations/CLAUDE.md`).

**The pool does not grow.** Every point of ratio you win comes out of the group's share of
a fixed recovery; `analysis.portfolio.late_joiner_price` does that arithmetic at
resolution and a test sums the three holders back to the pool.

**No luck.** The other side follows a script: an opening ratio, a ceiling, and how far each
argument you have earned moves the ceiling. They meet a reasonable counter half way, stall
on an unreasonable one, and end the talks after a second absurd number. They will call a
number final before it is; the tell is that they still have room, which you can read off
how far they have moved since your last argument.

**Access, not correctness.** Street gets you the seat and a fourth round; Standing gets
counsel to put a litigation threat in writing; the desk introduces you to the other
holdout. None of them moves the ceiling by itself — only an argument does, and each
argument needs the work behind it. Nothing at the table reads the case's hidden
resolution; only `settle`, which refuses until the case has closed, does, and a test reads
every other function's source and fails if one of them does.

**Marked on merit.** Before the first round you write down a walk-away line. It is judged
against your own public picture of the transaction (`analysis.lme_view`, at your own
enterprise value): the exchange ratio at which being inside is worth the same as being
left out. A line below that is a promise to accept terms your own numbers call worse than
walking. After resolution the same line is checked against what the paper paid.
"""
from __future__ import annotations

from dataclasses import dataclass

STEP = 0.005           # ratios move in half-cents of new facility per dollar of old loan
TURN_HOURS = 1.0       # a round is a call with counsel and the follow-up drafting
ABSURD = 0.10          # a counter this far above their ceiling is not a number


@dataclass(frozen=True)
class Card:
    """An argument you can put on the table, and what it takes to have it."""
    key: str
    label: str
    needs_docs: bool
    stat: str | None
    stat_min: int
    lift: float                  # how far it moves their ceiling
    you: str                     # what you say
    them: str                    # what they say back
    locked: str                  # why you cannot play it yet
    gone_after: int = 0          # turn after which the card is no longer on offer (0 = never)


@dataclass(frozen=True)
class Script:
    key: str                     # the decision this table belongs to (decisions.CATALOGUE)
    case_id: str
    tranche_id: str
    counsel: str
    firm: str
    banker: str
    holdout: str
    published: float             # the letter's late-joiner ratio
    ceiling: float               # how far they will go with no argument made
    cap_face: float              # $M of late money the group will admit at all
    seat_street: int             # Street that gets you the seat
    extra_round_street: int      # Street that gets you a fourth round
    rounds: int
    cards: tuple[Card, ...]
    opening: tuple[str, ...]


HALC_TABLE = Script(
    key="halc_consent",
    case_id="HALC",
    tranche_id="HALC_TL",
    counsel="Celia Marsh",
    firm="Lindhurst & Roe",
    banker="Owen Hartley, the company's banker",
    holdout="Dov Keller at Ashgrove Capital",
    published=0.78,
    ceiling=0.84,
    cap_face=100.0,
    seat_street=18,
    extra_round_street=30,
    rounds=3,
    cards=(
        Card("DOCS", "The document", True, None, 0, 0.04,
             "Section 10.01 lets a majority amend, but the open-market purchase exception "
             "was written for buybacks at a price anyone could take. A non-pro-rata exchange "
             "is not that, and you know it.",
             "Marsh does not argue the clause. She says the group's view is that the "
             "language holds, and then she moves.",
             "You have not read the credit agreement. You cannot argue a clause you have "
             "not read."),
        Card("COURT", "Litigation", True, "standing", 38, 0.05,
             "Your counsel will file in the Southern District of Texas the week the "
             "exchange closes, on the open-market purchase reading. Every lender left "
             "out has the same complaint.",
             "A long pause. Hartley comes on the line for the first time: the company does "
             "not want a lawsuit hanging over the new money. Marsh moves.",
             "Counsel will not put a threat in writing for an account they do not know. "
             "It needs Standing 38."),
        Card("HOLDOUT", "The other holdout", False, "street", 22, 0.03,
             "You and Ashgrove hold enough between you to make the litigation expensive, "
             "and you have spoken this morning.",
             "Marsh asks how much Ashgrove holds. You do not tell her. She moves.",
             "You do not know who else is outside the group. The desk does, and it tells "
             "accounts with Street 22.",
             gone_after=2),
    ),
    opening=(
        "Celia Marsh of Lindhurst & Roe, counsel to the ad hoc group, takes the call. "
        "Owen Hartley, the company's banker, is on the line and says nothing.",
        "",
        "\"The group exchanged at par. It brought the votes, the new money and the risk. "
        "Lenders who arrive now are offered $780 of the new facility for each $1,000 of "
        "loan, which is what the letter says. We are prepared to listen. We are not "
        "prepared to be slow: the early deadline is the early deadline.\"",
    ),
)

SCRIPTS: dict[str, Script] = {t.key: t for t in (HALC_TABLE,)}


# --------------------------------------------------------------------------- helpers
def money(r: float) -> str:
    """A ratio as the market says it: dollars of new facility per $1,000 of old loan."""
    return f"${r * 1000:,.0f} per $1,000"


def parse_ratio(text) -> float | None:
    """`0.85`, `85` and `850` all mean $850 per $1,000."""
    try:
        x = float(str(text).replace("$", "").replace(",", ""))
    except (TypeError, ValueError):
        return None
    if x > 100:
        x /= 1000.0
    elif x > 1.5:
        x /= 100.0
    if not 0.0 < x <= 1.0:
        return None
    return round(x, 3)


def _up(x: float) -> float:
    """Round up to the next half-cent, so a concession is never shaved to nothing."""
    n = round(x / STEP, 6)
    whole = int(n) if n == int(n) else int(n) + 1
    return round(whole * STEP, 3)


def script_for(key: str) -> Script | None:
    return SCRIPTS.get(key)


def state(p) -> dict:
    return p.table if isinstance(getattr(p, "table", None), dict) else {}


def max_rounds(c, sc: Script) -> int:
    return sc.rounds + (1 if c.character.street >= sc.extra_round_street else 0)


def ceiling(sc: Script, t: dict) -> float:
    played = set(t.get("cards", []))
    return round(min(0.97, sc.ceiling + sum(k.lift for k in sc.cards if k.key in played)), 3)


def card_status(c, sc: Script, t: dict, card: Card) -> tuple[bool, str]:
    """Whether you can play this argument now, and if not, why not."""
    if card.key in t.get("cards", []):
        return False, "Already on the table."
    if card.gone_after and t.get("turns", 0) >= card.gone_after:
        return False, f"{sc.holdout} signed with the group after round {card.gone_after}."
    if card.needs_docs and not c.knowledge.has(sc.case_id, "docs"):
        return False, card.locked
    if card.stat and getattr(c.character, card.stat) < card.stat_min:
        return False, card.locked
    return True, ""


def seat(c, key: str) -> tuple[bool, str]:
    """Can you ask for a seat? Access only: a holder the market knows."""
    from career import decisions as dec
    sc, o, p = script_for(key), dec.offer(key), dec.get(c, key)
    if sc is None or o is None:
        return False, "There is no table for this decision."
    if p is None or not p.open:
        return False, "The solicitation is not open to you."
    if dec.held_face(c, o) <= 0:
        return False, "You hold none of the affected loans. There is nothing to negotiate with."
    if c.character.street < sc.seat_street:
        return False, (f"{sc.firm} take the letter's terms from accounts they do not know. "
                       f"A seat at the table needs Street {sc.seat_street}; you have "
                       f"{c.character.street}. Calls to the desk and dialling into lender "
                       f"calls build it.")
    return True, ""


# --------------------------------------------------------------------------- outcome
@dataclass
class Move:
    ok: bool
    headline: str
    lines: list[str]
    notes: list[str]


def _refuse(headline: str, why: str) -> Move:
    return Move(False, headline, [why], [])


def _open(c, key: str):
    """The table's state, opening it if needed. Returns (script, offer, pending, state)."""
    from career import decisions as dec
    sc, o = script_for(key), dec.offer(key)
    ps = dec._pendings(c)
    p = ps[key]
    t = state(p)
    if not t:
        t = {"walkaway": None, "offer": sc.published, "turns": 0, "last_desk": -1,
             "cards": [], "strikes": 0, "final": False, "closed": "",
             "history": [[0, sc.published, None, "the letter"]]}
        p.table = t
        dec._store(c, ps)
    return sc, o, ps, p, t


def sit(c, key: str) -> Move:
    ok, why = seat(c, key)
    if not ok:
        return _refuse("No seat", why)
    sc, o, ps, p, t = _open(c, key)
    if t["closed"]:
        return _refuse("The table is closed", _closed_line(sc, t))
    return Move(True, "At the table", list(sc.opening), [])


def set_walkaway(c, key: str, text) -> Move:
    ok, why = seat(c, key)
    if not ok:
        return _refuse("No seat", why)
    sc, o, ps, p, t = _open(c, key)
    if t["closed"]:
        return _refuse("The table is closed", _closed_line(sc, t))
    if t["turns"] > 0:
        return _refuse("Already written down",
                       f"You wrote {money(t['walkaway'])} before the first round. A walk-away "
                       f"line that moves once the talking starts is not a line.")
    r = parse_ratio(text)
    if r is None:
        return _refuse("Not a ratio",
                       "Give it as dollars of new facility per $1,000 of loan, as in "
                       "WALKAWAY 800, or as a fraction, as in WALKAWAY 0.80.")
    t["walkaway"] = r
    dec_store(c, ps)
    return Move(True, "Walk-away line written down",
                [f"Below {money(r)} you walk. It is fixed from the first round."], [])


def dec_store(c, ps) -> None:
    from career import decisions as dec
    dec._store(c, ps)


def _turn_gate(c, sc: Script, t: dict) -> str:
    if t["closed"]:
        return _closed_line(sc, t)
    if t["walkaway"] is None:
        return ("Write down your walk-away line first: WALKAWAY and a ratio. Every "
                "negotiation starts with the number below which you leave.")
    if t["final"]:
        return ("Their number is final and there are no rounds left. ACCEPT it or WALK.")
    if t["last_desk"] == c.clock.desk_day:
        return ("One round a working day. They have answered; they will take your next "
                "call tomorrow. The days come off the solicitation's clock.")
    if c.clock.hours_left < TURN_HOURS:
        return f"A round takes {TURN_HOURS:.0f} hour and you have {c.clock.hours_left:.2f} left today."
    return ""


def _spend_turn(c, t: dict) -> None:
    c.clock.hours_left = round(c.clock.hours_left - TURN_HOURS, 2)
    c.week.spend(TURN_HOURS)
    t["turns"] += 1
    t["last_desk"] = c.clock.desk_day


def _finish_round(c, sc: Script, t: dict, lines: list[str], said_final: bool) -> None:
    """After their answer: is this the last round?"""
    if t["closed"]:
        return
    if t["turns"] >= max_rounds(c, sc):
        t["final"] = True
        lines.append("")
        lines.append(f"That was the last round. {money(t['offer'])} is on the table: "
                     f"ACCEPT or WALK.")
    elif said_final:
        lines.append("")
        lines.append(f"Marsh calls {money(t['offer'])} final. You have "
                     f"{max_rounds(c, sc) - t['turns']} round"
                     f"{'s' if max_rounds(c, sc) - t['turns'] != 1 else ''} left to test it.")


def counter(c, key: str, text) -> Move:
    ok, why = seat(c, key)
    if not ok:
        return _refuse("No seat", why)
    sc, o, ps, p, t = _open(c, key)
    gate = _turn_gate(c, sc, t)
    if gate:
        return _refuse("Not now", gate)
    x = parse_ratio(text)
    if x is None:
        return _refuse("Not a ratio", "COUNTER 880 asks for $880 of new facility per $1,000.")
    if x >= 1.0:
        return _refuse("Par is the group's",
                       "Par is what the members got for bringing the votes and the new "
                       "money. Asking for it is asking to have been in the room.")
    _spend_turn(c, t)
    cap, now = ceiling(sc, t), t["offer"]
    lines = [f"You: \"{money(x)}.\""]
    said_final = False
    if x <= now:
        t["offer"] = x
        lines.append(f"Marsh: \"Done.\" She did not hesitate, because you asked for less "
                     f"than she was already offering.")
        t["history"].append([t["turns"], x, x, "you undercut their offer"])
        return _deal(c, key, sc, ps, p, t, lines)
    if x <= cap:
        if x - now <= 0.01 + 1e-9:
            t["offer"] = x
            lines.append(f"Marsh: \"Fine. {money(x)}.\"")
            t["history"].append([t["turns"], x, x, "they closed the gap"])
            return _deal(c, key, sc, ps, p, t, lines)
        t["offer"] = min(cap, _up(now + 0.5 * (x - now)))
        lines.append(f"Marsh: \"We can see our way to {money(t['offer'])}. Not further "
                     f"today.\"")
        note = "they met you part way"
    elif x > cap + ABSURD:
        t["strikes"] += 1
        if t["strikes"] >= 2:
            t["closed"] = "withdrawn"
            t["history"].append([t["turns"], None, x, "they ended the talks"])
            dec_store(c, ps)
            return Move(True, "They ended the talks", lines + [
                f"Marsh: \"That is the second number that tells me you are not serious. "
                f"The letter's terms are open to you, as they are to everyone. We are "
                f"done here.\"", "",
                f"The table is closed. The solicitation stands at {money(sc.published)}: "
                f"SIGN or DECLINE."], [])
        lines.append("Marsh: \"That is not a number. Call me when you have one.\" She does "
                     "not move.")
        note = "they did not move"
    else:
        t["offer"] = max(now, _up(now + 0.5 * (cap - now)))
        said_final = True
        lines.append(f"Marsh: \"{money(t['offer'])}, and that is final.\"")
        note = "they said final"
    t["history"].append([t["turns"], t["offer"], x, note])
    _finish_round(c, sc, t, lines, said_final)
    dec_store(c, ps)
    return Move(True, "Their answer", lines, [])


def play(c, key: str, which: str) -> Move:
    ok, why = seat(c, key)
    if not ok:
        return _refuse("No seat", why)
    sc, o, ps, p, t = _open(c, key)
    gate = _turn_gate(c, sc, t)
    if gate:
        return _refuse("Not now", gate)
    card = next((k for k in sc.cards if k.key == (which or "").strip().upper()), None)
    if card is None:
        return _refuse("No such argument",
                       "PLAY " + ", PLAY ".join(k.key for k in sc.cards) + ".")
    can, why = card_status(c, sc, t, card)
    if not can:
        return _refuse("You cannot make that argument", why)
    _spend_turn(c, t)
    t["cards"].append(card.key)
    cap = ceiling(sc, t)
    t["offer"] = max(t["offer"], _up(t["offer"] + 0.5 * (cap - t["offer"])))
    lines = [f"You: \"{card.you}\"", "", card.them, "",
             f"Marsh: \"{money(t['offer'])}.\""]
    t["history"].append([t["turns"], t["offer"], None, card.label.lower()])
    _finish_round(c, sc, t, lines, False)
    dec_store(c, ps)
    return Move(True, f"You played {card.label.lower()}", lines, [])


def accept(c, key: str) -> Move:
    ok, why = seat(c, key)
    if not ok:
        return _refuse("No seat", why)
    sc, o, ps, p, t = _open(c, key)
    if t["closed"]:
        return _refuse("The table is closed", _closed_line(sc, t))
    lines = [f"You take {money(t['offer'])}."]
    t["history"].append([t["turns"], t["offer"], t["offer"], "you accepted"])
    return _deal(c, key, sc, ps, p, t, lines)


def walk(c, key: str) -> Move:
    ok, why = seat(c, key)
    if not ok:
        return _refuse("No seat", why)
    sc, o, ps, p, t = _open(c, key)
    if t["closed"]:
        return _refuse("The table is closed", _closed_line(sc, t))
    t["closed"] = "walked"
    t["history"].append([t["turns"], t["offer"], None, "you walked"])
    dec_store(c, ps)
    from career import decisions as dec
    r = dec.answer(c, key, "decline")
    return Move(r.ok, "You walked", [
        f"You leave {money(t['offer'])} on the table. Marsh says the door stays open until "
        f"it does not.", "", r.detail], r.notes)


def _deal(c, key, sc, ps, p, t, lines) -> Move:
    from career import decisions as dec
    t["closed"] = "accepted"
    t["ratio"] = t["offer"]
    dec_store(c, ps)
    r = dec.answer(c, key, "sign", ratio=t["offer"])
    if not r.ok:
        t2 = state(dec.get(c, key))
        t2["closed"] = ""
        dec_store(c, dec._pendings(c))
        return Move(False, r.headline, lines + [r.detail], r.notes)
    return Move(True, "Deal", lines + ["", r.detail], r.notes)


def _closed_line(sc: Script, t: dict) -> str:
    return {"accepted": f"You agreed {money(t.get('ratio') or t['offer'])}. It is signed.",
            "walked": "You walked. The election is recorded as a decline.",
            "withdrawn": (f"{sc.counsel} ended the talks. The letter's terms, "
                          f"{money(sc.published)}, are still open: SIGN or DECLINE."),
            "lapsed": "The working days ran out with the talks unfinished: a decline."
            }.get(t["closed"], "")


# --------------------------------------------------------------------------- marking
def _own_picture(c, s) -> tuple[float, str, float | None, float | None]:
    """Your enterprise value, and the inside and outside recovery it gives on public inputs."""
    from analysis.lme_view import scenarios
    from analysis.metrics import market_implied_ev
    from career.judgement import Calls
    calls = Calls.from_dict(c.calls.get(s.id))
    if calls.ev_mid is not None:
        ev, basis = calls.ev_mid, "your enterprise value"
    else:
        ev, basis = market_implied_ev(s, c.book), "the value the market implies"
    pick = {sc.key: sc for sc in scenarios(s, ev)}
    sc = pick.get("uptier") or pick.get("exchange")
    if sc is None:
        return ev, basis, None, None
    inside = next((a for n, _b, a in sc.deltas if n.endswith("in the group")), None)
    outside = next((a for n, _b, a in sc.deltas if n.endswith("left out")), None)
    return ev, basis, inside, outside


def breakeven(c, s) -> tuple[float | None, str]:
    """The ratio at which inside is worth outside, on your own public picture."""
    ev, basis, inside, outside = _own_picture(c, s)
    if not inside or outside is None:
        return None, basis
    return round(min(1.0, outside / inside), 3), (
        f"At {basis}, ${ev:,.0f}M, the public picture has the loan recovering "
        f"{inside:.1f} inside the transaction and {outside:.1f} left out, so "
        f"{money(min(1.0, outside / inside))} is where being inside stops being worth it.")


@dataclass
class Finding:
    ok: bool | None
    title: str
    detail: str


def review(c, s, key: str) -> list[Finding]:
    """The walk-away line and what you did with it, against your own numbers."""
    from career import decisions as dec
    p = dec.get(c, key)
    t = state(p) if p else {}
    if not t or t.get("walkaway") is None:
        return []
    w = t["walkaway"]
    be, why = breakeven(c, s)
    out: list[Finding] = []
    if be is None:
        out.append(Finding(None, "The walk-away line", "Your picture of the transaction "
                           "gives no outside recovery to set it against."))
    else:
        ok = w >= be - 1e-9
        out.append(Finding(ok, "The walk-away line follows from your numbers",
                           f"{why} You wrote {money(w)}" + (
                               ", above it: you would never take terms your own numbers "
                               "call worse than walking." if ok else
                               ", below it: you were ready to accept terms your own numbers "
                               "say are worse than being left out.")))
    if t.get("closed") == "accepted":
        r = t.get("ratio") or t["offer"]
        ok = r >= w - 1e-9
        out.append(Finding(ok, "You kept to your line",
                           f"You agreed {money(r)} against a line of {money(w)}." + (
                               "" if ok else " You went through your own floor.")))
    if t.get("closed") == "walked" and be is not None:
        last = t["offer"]
        ok = last < be
        out.append(Finding(ok, "Walking followed from your numbers",
                           f"You walked from {money(last)}." + (
                               " Your own picture says that was worth less than staying out."
                               if ok else " Your own picture says it was worth more than "
                               "staying out. Pride is not a walk-away line.")))
    return out


def settle(c, s, key: str) -> list[Finding]:
    """After resolution only: the line against what the paper actually paid."""
    if s.id not in c.book.closed:
        return []
    from career import decisions as dec
    p = dec.get(c, key)
    t = state(p) if p else {}
    if not t or t.get("walkaway") is None:
        return []
    from analysis.portfolio import late_joiner_price
    sc = script_for(key)
    h = s.hidden
    tid = sc.tranche_id
    amount = s.tranche(tid).amount
    face = max(p.face, 1.0)
    _price, p_new = late_joiner_price(h.final_prices[tid], h.participated_bonus[tid],
                                      h.excluded_penalty[tid], amount, 0.0, 1.0, sc.cap_face)
    true_be = h.excluded_penalty[tid] / p_new
    w = t["walkaway"]
    # A line is judged on how close it came to the true breakeven, either side: below it
    # you would have taken terms worth less than staying out; above it you would have
    # walked from terms worth more. Within ten cents is a line drawn from the right place.
    gap = w - true_be
    if abs(gap) <= 0.10:
        verdict = " Within ten cents of it: your line was drawn from the right place."
    elif gap > 0:
        verdict = (f" That is {gap * 100:.0f} cents above it: you would have walked from terms "
                   f"between {money(true_be)} and {money(w)} that were worth more than "
                   f"staying out.")
    else:
        verdict = (f" That is {-gap * 100:.0f} cents below it: you would have accepted terms "
                   f"between {money(w)} and {money(true_be)} that were worth less than "
                   f"staying out.")
    out = [Finding(abs(gap) <= 0.10,
                   "Your line against the outcome",
                   f"The new facility paid {p_new:.1f} and the loans left out "
                   f"{h.excluded_penalty[tid]:.1f}, so the true breakeven was "
                   f"{money(true_be)}. You wrote {money(w)}." + verdict)]
    if t.get("closed") == "accepted":
        r = t.get("ratio") or t["offer"]
        price, _ = late_joiner_price(h.final_prices[tid], h.participated_bonus[tid],
                                     h.excluded_penalty[tid], amount, face, r, sc.cap_face)
        out.append(Finding(price >= h.excluded_penalty[tid],
                           "The deal against staying out",
                           f"{money(r)} paid {price:.1f} on your loans; staying out paid "
                           f"{h.excluded_penalty[tid]:.1f}."))
    return out


# --------------------------------------------------------------------------- one entry
MOVES = ("sit", "walkaway", "counter", "play", "accept", "walk")


def move(c, key: str, action: str, value: str = "") -> Move:
    """One move at the table by name, keeping what was said for the screen to replay."""
    a = (action or "").lower()
    fn = {"sit": lambda: sit(c, key), "walkaway": lambda: set_walkaway(c, key, value),
          "counter": lambda: counter(c, key, value), "play": lambda: play(c, key, value),
          "accept": lambda: accept(c, key), "walk": lambda: walk(c, key)}.get(a)
    if fn is None:
        return _refuse("Not a move", "SIT, WALKAWAY, COUNTER, PLAY, ACCEPT or WALK.")
    m = fn()
    from career import decisions as dec
    ps = dec._pendings(c)
    p = ps.get(key)
    if m.ok and p is not None and isinstance(p.table, dict) and p.table:
        p.table["said"] = list(m.lines)
        dec._store(c, ps)
    return m
