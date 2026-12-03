"""Decisions that arrive at you, with terms somebody else set and a clock you did not start.

Everything else in this application moves when the player moves. You pick the name, you
pick the work, you decide when the memo is written and when to commit. You can always buy
another half-day. That is most of the job and it is not all of it: a consent solicitation,
a tender, a plan vote and a co-op agreement all arrive on somebody else's timetable, and
deciding on work you have not finished is a distinct skill from deciding what to work on.

Three clocks, and keeping them apart is the whole design.

**The world runs on the real calendar.** Prices move, the tape accrues, names arrive. A
fortnight away and the market has moved on without you, which is realistic and already
true — `situations/macro.py` derives every week from the seed.

**A decision's countdown runs on desk days**, meaning days you actually sat down.
`career.world.roll_day` is the only place a desk day accrues, and an absence never calls
it: `Clock.catch_up` moves the world day directly. So six desk days is six days of work,
however many weeks of calendar they are spread across. *You cannot lose a decision by
being away.* You can lose it by ignoring it while you work on something else, and that is
the pressure this module exists to create.

**The terms decay on the calendar, and the offer itself does not expire.** The early
consent payment falls away at the early deadline, the group fills up, the seat goes. A decision that vanished while
you were away would be a punishment, and punishments teach you to play more often rather
than to think better. A decision whose *price* moved is the thing a restructuring support
agreement actually is. So two weeks away costs basis points and never the case.

The one rule that keeps decay honest: **the whole step-down schedule is printed on the
offer the day it arrives.** Terms that rot invisibly are a trap. Terms that rot on a
published ladder are a reason to decide now, denominated in money.

What a lapse means. Run out of desk days without answering and the election is recorded as
a decline, because that is what failing to tender is. It can only happen on days you chose
to spend elsewhere, which is the distinction worth drawing: absence is safe, inattention
is not.

Nothing here computes a price, a recovery or a fulcrum. The consequence of signing is a
fee, a seat, and going restricted; what that is worth at resolution is decided by the
waterfall in `credit/recovery.py` and the per-tranche outcome the case already carries,
exactly as it is for a player who walks to the group under their own steam.
"""
from __future__ import annotations

from dataclasses import asdict, dataclass, field
from typing import Any

FOREVER = 10 ** 9


# --------------------------------------------------------------------------- the shape
@dataclass(frozen=True)
class Tier:
    """One rung of the step-down ladder, in calendar days since the offer arrived."""
    through: int                 # inclusive; FOREVER on the last rung
    fee_bp: float
    label: str
    note: str

    def window(self, prev: int) -> str:
        if self.through >= FOREVER:
            return f"day {prev}+"
        return f"day {prev}–{self.through}" if self.through > prev else f"day {prev}"


@dataclass(frozen=True)
class Offer:
    """A decision addressed to holders of one tranche of one name."""
    key: str
    case_id: str
    tranche_id: str
    sender: str
    subject: str
    threshold: str               # the consent level the document requires, as text
    accept_label: str
    decline_label: str
    accept_detail: str
    decline_detail: str
    lede: tuple[str, ...]
    tiers: tuple[Tier, ...]
    desk_days: int = 6
    standing_on_accept: int = 2
    restricts: bool = True       # signing means you cannot trade the name until it resolves
    # A holder outside the group is offered a worse exchange than the group took: so many
    # dollars of the new facility per $1,000 of old loan. None means the letter offers the
    # group's own terms. `cap_face` is how much late money the group will admit at all.
    late_ratio: float | None = None
    cap_face: float = 0.0

    def tier_at(self, days_elapsed: int) -> Tier:
        for t in self.tiers:
            if days_elapsed <= t.through:
                return t
        return self.tiers[-1]

    def ladder(self) -> list[tuple[str, str, str]]:
        """The published step-down, as (window, fee, note). Printed on arrival."""
        out, prev = [], 0
        for t in self.tiers:
            out.append((t.window(prev), t.label, t.note))
            prev = t.through + 1
        return out

    def body(self) -> str:
        lines = list(self.lede)
        lines.append("")
        lines.append(f"Consent required: {self.threshold}.")
        if self.late_ratio is not None:
            lines.append("")
            lines.append(f"Terms for holders outside the group: ${self.late_ratio * 1000:,.0f} "
                         f"of the new facility for each $1,000 of loan, on up to "
                         f"${self.cap_face:,.0f}M of late participation. Members of the "
                         f"group exchanged at par.")
        lines.append("")
        lines.append("The consent fee steps down as follows, and this schedule is fixed:")
        for window, label, note in self.ladder():
            lines.append(f"  {window:<14} {label:<16} {note}")
        lines.append("")
        lines.append(f"You have {self.desk_days} working days to respond. Those are days you "
                     f"work, not days on the calendar — the clock does not run while you "
                     f"are away from the desk. The offer does not expire; the fee does.")
        lines.append("")
        lines.append(f"SIGN — {self.accept_detail}")
        lines.append(f"DECLINE — {self.decline_detail}")
        return "\n".join(lines)


@dataclass
class Pending:
    """A live decision, as it sits in the save."""
    key: str
    case_id: str
    arrived_world: int = 0
    arrived_desk: int = 0
    answer: str = ""                 # "" | "sign" | "decline" | "lapsed"
    answered_world: int = -1
    answered_desk: int = -1
    fee_bp: float = 0.0
    fee_cash: float = 0.0            # $M actually paid
    face: float = 0.0                # the holding the election was made on, $M face
    ratio: float = 0.0               # the exchange ratio signed at; 0 for the group's own terms
    table: dict = field(default_factory=dict)   # the negotiation, if you sat down (career/table.py)

    @property
    def open(self) -> bool:
        return not self.answer

    @property
    def signed(self) -> bool:
        return self.answer == "sign"


# --------------------------------------------------------------------------- the catalogue
# One offer, deliberately. The mechanism is general; proving it needs a single case whose
# documents already permit the transaction and whose resolution already prices
# participation differently from exclusion. Halcyon does both: a majority can amend,
# subordination is not a sacred right, and the case carries a participated price of 45 and
# an excluded price of 32 against a base of 39.
HALC_CONSENT = Offer(
    key="halc_consent",
    case_id="HALC",
    tranche_id="HALC_TL",
    sender="Lindhurst & Roe (counsel to the ad hoc group)",
    subject="Consent solicitation · Halcyon super-priority financing and exchange",
    threshold="Lenders holding more than 50% of the Term Loans (Section 10.01)",
    accept_label="SIGN",
    decline_label="DECLINE",
    accept_detail=("you join the transaction. Your loans are exchanged into the new "
                   "super-priority facility at the late-joiner ratio, you take the consent fee at whatever rung the "
                   "ladder is on when you answer, and you go restricted: no trading this "
                   "name until it resolves."),
    decline_detail=("you stay out and stay unrestricted. You keep the ability to trade the "
                    "loan at any price the market offers between now and resolution, and "
                    "you keep whatever rights the original agreement leaves you."),
    lede=(
        "We act for the ad hoc group of Term Lenders, which now holds a majority of the "
        "facility. The group and the sponsor have agreed the terms of a super-priority "
        "financing and a non-pro-rata exchange of participating lenders' loans into it.",
        "",
        "The Credit Agreement does not treat subordination as a sacred right and requires a "
        "simple majority to amend. The group has the votes. This solicitation is being sent "
        "to you because you hold Term Loans; it is an invitation to participate on the "
        "terms below, not a request for permission. Members of the group, who brought the "
        "votes and the new money, exchanged at par. Lenders who join now exchange at a "
        "discount to it.",
        "",
        "Lenders who do not participate will remain at the existing facility, structurally "
        "behind the new money. We make no representation as to what that paper will be worth.",
    ),
    # The market convention, not a number invented for the game (CLAUDE.md §7): an early
    # tender or consent payment of $30 per $1,000 face, 300bp, to holders who answer by an
    # early deadline ten business days after launch, and nothing after it. Rain Carbon's
    # 2023 tender is a clean instance — offer dated 26 July, early deadline 9 August,
    # $30.00 per $1,000. The fee is the small part of the decision; the large part is the
    # exchange-price gap between participants and excluded lenders, which the case prices
    # at resolution (45 against 32 on Halcyon).
    tiers=(
        Tier(14, 300.0, "300bp", "early consent payment, $30 per $1,000, to the early deadline"),
        Tier(FOREVER, 0.0, "no fee", "participation still accepted at the base terms, no payment"),
    ),
    desk_days=6,
    standing_on_accept=2,
    # The out-group's discount to par, inside the range the cited exchanges show: Empire
    # Today's out-group took 82 against the group's 93, Quest's 77 against 92 (Pari Passu
    # Ed. 176 and 145; `situations/CLAUDE.md`). Both are ratios of about 0.84-0.88; the
    # letter opens below that because a letter is an opening, and `career/table.py` is
    # where a holder with the standing to ask can close the distance.
    late_ratio=0.78,
    cap_face=100.0,
)

CATALOGUE: dict[str, Offer] = {o.key: o for o in (HALC_CONSENT,)}


def offer(key: str) -> Offer | None:
    return CATALOGUE.get(key)


# --------------------------------------------------------------------------- state
def _pendings(c) -> dict[str, Pending]:
    out = {}
    for k, v in (c.decisions or {}).items():
        out[k] = v if isinstance(v, Pending) else Pending(**v)
    return out


def _store(c, pendings: dict[str, Pending]) -> None:
    c.decisions = {k: asdict(p) for k, p in pendings.items()}


def get(c, key: str) -> Pending | None:
    return _pendings(c).get(key)


def live(c) -> list[tuple[Offer, Pending]]:
    """Every decision still waiting on an answer, oldest first."""
    ps = _pendings(c)
    out = [(CATALOGUE[k], p) for k, p in ps.items() if p.open and k in CATALOGUE]
    return sorted(out, key=lambda pair: pair[1].arrived_world)


def answered(c) -> list[tuple[Offer, Pending]]:
    ps = _pendings(c)
    return [(CATALOGUE[k], p) for k, p in ps.items() if not p.open and k in CATALOGUE]


def desk_days_left(c, o: Offer, p: Pending) -> int:
    """How many days of work are left to answer. Absence never spends one."""
    return max(0, o.desk_days - (c.clock.desk_day - p.arrived_desk))


def days_elapsed(c, p: Pending) -> int:
    """Calendar days since the offer landed. This is what the fee decays on."""
    return max(0, c.clock.world_day - p.arrived_world)


def tier_now(c, o: Offer, p: Pending) -> Tier:
    return o.tier_at(days_elapsed(c, p))


def held_face(c, o: Offer) -> float:
    """The face of the affected tranche you actually hold, in $M. Long only: a short has
    nothing to consent with."""
    pos = c.book.positions.get((o.case_id, o.tranche_id))
    return max(0.0, pos.face) if pos else 0.0


# --------------------------------------------------------------------------- arriving
def check_arrivals(c, world=None) -> list[str]:
    """Post any offer whose trigger is now met. Returns one-line summaries.

    A consent solicitation goes to holders, so the trigger is holding the paper. That
    makes the decision consequential by construction: it never arrives on a name you have
    no money in, and it always arrives on one you do.
    """
    ps, notes = _pendings(c), []
    for key, o in CATALOGUE.items():
        if key in ps:
            continue
        if o.case_id in c.book.closed or c.book.committed.get(o.case_id):
            continue
        if held_face(c, o) <= 0:
            continue
        ps[key] = Pending(key=key, case_id=o.case_id,
                          arrived_world=c.clock.world_day, arrived_desk=c.clock.desk_day)
        c.post("decision", o.sender, o.subject, o.body(), case_id=o.case_id, parked=True)
        notes.append(f"{o.case_id}: {o.subject.split('·')[0].strip().lower()} "
                     f"— {o.desk_days} working days to answer")
    _store(c, ps)
    return notes


def sweep(c) -> list[str]:
    """Lapse anything that has run out of desk days. Called from `roll_day`, which is the
    only place a desk day accrues, so this can only ever fire on a day you worked."""
    ps, notes = _pendings(c), []
    for key, p in ps.items():
        o = CATALOGUE.get(key)
        if o is None or not p.open:
            continue
        if desk_days_left(c, o, p) > 0:
            continue
        p.answer = "lapsed"
        p.answered_world, p.answered_desk = c.clock.world_day, c.clock.desk_day
        if p.table and not p.table.get("closed"):
            p.table["closed"] = "lapsed"
        for m in c.inbox:
            if m.parked and m.case_id == o.case_id and m.subject == o.subject:
                c.resolve_parked(m)
        c.post("decision", o.sender, f"Closed · {o.subject}",
               f"The solicitation period has run and we have not heard from you. Your loans "
               f"are recorded as not participating.\n\nThis was not a deadline on the "
               f"calendar. It was {o.desk_days} days at your desk, and you spent them on "
               f"other names.", case_id=o.case_id)
        c.log.append(f"d{c.clock.world_day}: {o.case_id} — {o.key} lapsed, "
                     f"recorded as a decline")
        notes.append(f"{o.case_id}: the solicitation closed without you")
    _store(c, ps)
    return notes


# --------------------------------------------------------------------------- answering
@dataclass
class Outcome:
    ok: bool
    headline: str
    detail: str = ""
    notes: list[str] = field(default_factory=list)


def answer(c, key: str, choice: str, ratio: float | None = None,
           founding: bool = False) -> Outcome:
    """Sign or decline. Costs no hours: deciding is not research.

    The fee is paid at whatever rung the ladder has reached, on the face actually held.
    Signing sets `Book.joined_group`, which is the flag `Book.resolve` has always read to
    choose between a case's participated and excluded prices — so this route and the
    `join_group` action converge on exactly one mechanism.

    A holder outside the group signs at the letter's late-joiner ratio, or at the one
    agreed at the table (`ratio`), and `Book.late_terms` carries it to resolution.
    `founding` is the `join_group` route: a member of the group, on the group's terms.
    """
    choice = (choice or "").strip().lower()
    if choice in ("sign", "accept", "consent", "y", "yes"):
        choice = "sign"
    elif choice in ("decline", "reject", "no", "n", "pass"):
        choice = "decline"
    else:
        return Outcome(False, "Sign or decline",
                       "Answer with SIGN or DECLINE. There is no third option; not "
                       "answering is a decline, taken for you when the days run out.")
    o = CATALOGUE.get(key)
    if o is None:
        return Outcome(False, "No such decision", f"{key!r} is not on the table.")
    ps = _pendings(c)
    p = ps.get(key)
    if p is None:
        return Outcome(False, "Nothing to answer", f"No {o.case_id} solicitation has reached you.")
    if not p.open:
        return Outcome(False, "Already answered",
                       f"You recorded {'a signature' if p.signed else 'a decline'} on day "
                       f"{p.answered_world}. An election cannot be withdrawn.")

    face = held_face(c, o)
    t = tier_now(c, o, p)
    elapsed = days_elapsed(c, p)
    # Refuse before touching anything. This check once sat after the inbox message had
    # been un-parked, so a refused signature left the offer open and nothing waiting.
    if choice == "sign" and face <= 0:
        return Outcome(False, "Nothing to consent with",
                       "You hold none of the affected loans. A consent is an exercise of "
                       "a right attached to the paper, so there is nothing for you to "
                       "sign. Buy the loan or decline.")
    p.answer, p.face = choice, face
    p.answered_world, p.answered_desk = c.clock.world_day, c.clock.desk_day

    for m in c.inbox:
        if m.parked and m.case_id == o.case_id and m.subject == o.subject:
            c.resolve_parked(m)

    notes: list[str] = []
    if choice == "sign":
        fee = round(face * t.fee_bp / 10_000.0, 3)
        p.fee_bp, p.fee_cash = t.fee_bp, fee
        c.book.cash += fee
        c.book.joined_group[o.case_id] = True
        r = None if founding else (ratio if ratio is not None else o.late_ratio)
        if r is not None:
            p.ratio = r
            c.book.late_terms[o.case_id] = {"ratio": r, "cap": o.cap_face,
                                            "tranche": o.tranche_id}
        notes += c.character.award(standing=o.standing_on_accept)
        if fee:
            notes.append(f"Consent fee +${fee:,.3f}M")
        terms = (f" at ${r * 1000:,.0f} per $1,000" if r is not None
                 else " on the group's own terms")
        detail = (f"Signed on ${face:,.1f}M of {o.tranche_id}{terms}, on day {elapsed} of "
                  f"the solicitation. {t.label} — {t.note}.\n\n"
                  f"You are restricted on {o.case_id}: no trading it until it resolves. "
                  f"Your loans go into the new facility with the group's.")
        if t.fee_bp <= 0:
            detail += ("\n\nThe fee window closed before you answered. The participation "
                       "stands; you were paid nothing for it.")
        c.log.append(f"d{c.clock.world_day}: {o.case_id} — signed, "
                     f"{t.label} on ${face:,.1f}M")
        _store(c, ps)
        return Outcome(True, "Consent signed", detail, notes)

    p.fee_bp, p.fee_cash = 0.0, 0.0
    c.book.joined_group[o.case_id] = False
    c.log.append(f"d{c.clock.world_day}: {o.case_id} — declined the solicitation")
    _store(c, ps)
    return Outcome(True, "Declined", (
        f"You are out, and unrestricted. You can trade {o.case_id} at whatever the market "
        f"offers between now and resolution, which a participant cannot.\n\n"
        f"You forgo {t.label} and you stay at the existing facility, behind the new money. "
        f"Whether that was right is a question about the documents and the estate, not about "
        f"the fee."), notes)
