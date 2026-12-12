"""The verbs.

A day holds eight hours. Everything worth knowing costs some of them, so the real
decision is never "what do I think of this credit" — it is "which four of these eleven
names do I do the work on this week". That is the job, and it is the part a six-case
tutorial cannot teach.

Two kinds of constraint, deliberately different:

**Time** is a hard constraint. If the hours are gone, the action waits for tomorrow.
**Access** is a soft one. If Standing is too low for counsel to return your call, the
action is refused with the number you would need, and the work is still doable the long
way: you can read the credit agreement yourself, it just takes three and a half hours
instead of a ninety-minute phone call.

Nothing here makes analysis right or wrong. An action either puts information in front of
you or it does not; what you conclude from it is yours.
"""
from __future__ import annotations

from dataclasses import dataclass, field
from typing import Callable

from career import floor
from career.model import Career


@dataclass(frozen=True)
class Action:
    key: str
    label: str
    hours: float
    blurb: str                       # what it is, in one line
    unlocks: str | None = None       # a Knowledge key
    needs: tuple[str, ...] = ()      # Knowledge keys required first
    stat: str | None = None          # "standing" | "street" | "credibility"
    stat_min: int = 0
    xp: int = 0
    standing: int = 0
    street: int = 0
    credibility: int = 0
    repeatable: bool = False
    stages: tuple[str, ...] = ()     # restricted to these case stages, empty = any
    refusal: str = ""                # what you hear when the gate is closed


ACTIONS: list[Action] = [
    Action("screen", "Screen the name", 0.5,
           "Pull the one-page summary, the quotes and the news history. Enough to decide "
           "whether to spend real time on it.",
           unlocks="screened", xp=4, repeatable=False),

    Action("filings", "Read the filings", 2.5,
           "Three years of statements, the add-back schedule and the cash flow build. "
           "Steps 1, 3(a) and 3(b) open up.",
           unlocks="filings", needs=("screened",), xp=20, credibility=1),

    Action("capstruct", "Map the capital structure", 1.5,
           "Every tranche, its maturity, and the debt that is not called debt. Step 3(c).",
           unlocks="capstruct", needs=("screened",), xp=14),

    Action("industry", "Work the industry", 2.0,
           "Trade data, the competitive set, and a read on management's record. Step 2.",
           unlocks="industry", needs=("screened",), xp=16),

    Action("model", "Build the model", 3.0,
           "Your own forecast, base and downside, rather than management's. Step 4.",
           unlocks="model", needs=("filings",), xp=30, credibility=2),

    Action("comps", "Pull comparables", 2.0,
           "Trading comps, precedent transactions and asset values. Step 5.",
           unlocks="comps", needs=("screened",), xp=18),

    Action("docs", "Read the credit agreement", 3.5,
           "Covenants, baskets, sacred rights, the repurchase exception. Step 6, and the "
           "longest afternoon in credit.",
           unlocks="docs", needs=("capstruct",), xp=34, credibility=2),

    Action("call_sellside", "Call the desk", 0.75,
           "Where the paper is, who is selling and why. Colour, not analysis, and the way "
           "a sell-side relationship gets built in the first place.",
           unlocks="desk_colour", needs=("screened",), street=1, xp=6),

    Action("call_in", "Dial into the lender call", 1.0,
           "The company's quarterly call and the question-and-answer after it. Public, "
           "unglamorous, and the slowest honest way to become a name counsel recognises.",
           unlocks="called_in", needs=("screened",), standing=2, street=1, xp=10),

    Action("call_counsel", "Call restructuring counsel", 1.5,
           "A lawyer walks you through the document in ninety minutes instead of three and a "
           "half hours. Unlocks Step 6 at less than half the time cost.",
           unlocks="docs", needs=("capstruct",), stat="standing", stat_min=38, xp=20, standing=1,
           refusal="You leave a message. It is not returned. Counsel takes calls from accounts "
                   "that are already in situations, and you are not in one yet. Read the "
                   "document yourself."),

    Action("join_group", "Approach the ad hoc group", 1.0,
           "Go restricted: the group's materials, the negotiation, and a seat when the "
           "structure is decided. You give up the ability to trade the name.",
           unlocks="group", needs=("docs",), stat="standing", stat_min=48, xp=40, standing=3,
           refusal="The group's counsel asks what size you hold and who else you have sat with. "
                   "The answer is not enough yet. Groups admit accounts with a record."),

    Action("memo", "Write the memo", 2.5,
           "Commit to the five calls on MEMO first, then write it up. Step 7, and the only "
           "deliverable anyone else will read.",
           unlocks="memo", needs=("filings", "capstruct"), xp=45, credibility=4),

    Action("ic", "Take it to the investment committee", 1.0,
           "They approve a size, or they send you back for more work. How much depends on "
           "your credibility and how much of the work you actually did.",
           needs=("memo",), xp=25, repeatable=True),

    Action("hearing", "Attend the hearing", 4.0,
           "A day in court. You hear both valuation experts and see which judge is running "
           "the case, which is worth more than either expert report.",
           unlocks="hearing", needs=("screened",), stages=("In Chapter 11",), xp=35, standing=2),
]

BY_KEY = {a.key: a for a in ACTIONS}

# `screened` is unlocked by the screen action itself and is not a research product, so it
# stays out of the player-facing unlock list in model.UNLOCKS.


# --------------------------------------------------------------------------- availability
@dataclass
class Offer:
    """An action as it stands right now for one name."""
    action: Action
    available: bool
    reason: str = ""          # why not, if not
    hours: float = 0.0        # what it costs you today, after any help from the floor


def offers(c: Career, case_id: str, stage: str) -> list[Offer]:
    out = []
    for a in ACTIONS:
        cost = floor.hours(c, a.key, a.hours)
        if a.stages and stage not in a.stages:
            continue
        if a.unlocks and not a.repeatable and c.knowledge.has(case_id, a.unlocks):
            continue
        if a.key == "ic" and case_id in c.ic_approved and all(
                c.knowledge.has(case_id, k) for k in RESEARCH):
            continue        # approved, and there is no further work to bring them
        if a.key == "ic":
            from career.judgement import Calls
            gone = Calls.from_dict(c.calls.get(case_id)).missing()
            if gone:
                out.append(Offer(a, False, "Make the calls on MEMO first: "
                                           + ", ".join(gone), cost))
                continue
        missing = [n for n in a.needs if not c.knowledge.has(case_id, n)]
        if missing:
            labels = {"screened": "screening the name", "filings": "the filings",
                      "capstruct": "the capital structure", "docs": "the credit agreement",
                      "memo": "a memo"}
            out.append(Offer(a, False, f"Needs {labels.get(missing[0], missing[0])} first",
                             cost))
            continue
        if c.clock.hours_left < cost:
            out.append(Offer(a, False,
                             f"Needs {cost:g}h; {c.clock.hours_left:g}h left today", cost))
            continue
        if a.stat and getattr(c.character, a.stat) < a.stat_min:
            out.append(Offer(a, False, f"{a.stat.title()} {a.stat_min} required "
                                       f"(you have {getattr(c.character, a.stat)})", cost))
            continue
        out.append(Offer(a, True, "", cost))
    return out


# --------------------------------------------------------------------------- doing
@dataclass
class Result:
    ok: bool
    headline: str
    detail: str = ""
    notes: list[str] = field(default_factory=list)      # stat changes, for the interface
    approved: float | None = None                        # IC size, when the action was `ic`


# The six pieces of work that constitute covering a name. Screening it and writing the
# memo are not research; a memo on no work is just an opinion.
RESEARCH = ("filings", "capstruct", "industry", "model", "comps", "docs")


def _ic_decision(c: Career, case_id: str) -> Result:
    """The committee reads the memo.

    It cannot know the answer yet, so it judges what a committee actually can: whether
    the memo argues with itself. An EBITDA nobody could defend, a conclusion your own
    valuation does not produce, a view on the documents from somebody who has not read
    them. Size follows that, and your record. Hours logged buy nothing on their own,
    which is the point of the change: grinding every piece of work on every name used to
    be the dominant strategy and it taught nothing.
    """
    from career.judgement import Calls, review
    from situations.library import get_case

    calls = Calls.from_dict(c.calls.get(case_id))
    gone = calls.missing()
    if gone:
        return Result(False, "No memo to read",
                      "The committee will not price a view you have not written down. "
                      "Still missing: " + ", ".join(gone) + ". Make the calls first.")

    gaps = [k for k in RESEARCH if not c.knowledge.has(case_id, k)]
    done = len(RESEARCH) - len(gaps)
    if done < 2:
        return Result(False, "Sent back for more work",
                      f"You have written a memo on {done} of the six pieces of work. "
                      f"The committee reads memos; it does not read guesses.")

    s = get_case(case_id)
    from career import own_model
    model = own_model.figures(c, s)
    findings, quality = review(s, calls, c.knowledge.has, model)
    weak = [f for f in findings if f.ok is False]
    cred = c.character.credibility / 100
    size = round(c.character.capital * (0.15 + 0.55 * quality + 0.30 * cred), 1)

    if quality < 0.4:
        return Result(False, "Sent back",
                      "The memo does not hang together.\n\n"
                      + "\n".join(f"\u00b7 {f.label}: {f.detail}" for f in weak)
                      + "\n\nFix it and come back. They are not asking you to be right, "
                        "only to be consistent.")

    first_time = case_id not in c.ic_approved
    c.ic_approved[case_id] = size
    body = (f"They read it and gave you ${size:,.1f}M.\n\n"
            + ("Nothing in it argued with anything else in it."
               if not weak else
               "What they pushed back on:\n"
               + "\n".join(f"\u00b7 {f.label}: {f.detail}" for f in weak)))
    if gaps:
        body += ("\n\nNot done: " + ", ".join(gaps) +
                 ". That is the first thing they will ask about if this goes wrong.")
    # A memo with no model behind its figures still gets the size its coherence earns; it
    # does not earn the committee's regard. Skipping Excel costs Credibility, nothing else.
    backed = bool(model)
    if not backed:
        body += ("\n\nNo model behind these figures: they were typed, not taken from a tab "
                 "you built. That is allowed, and it is noticed.")
    notes = c.character.award(xp=25 if first_time else 0,
                              credibility=3 if (first_time and quality > 0.85 and backed)
                              else 0)
    return Result(True, f"Approved: ${size:,.1f}M of risk", body, notes, approved=size)


# What to call each prerequisite when refusing, in words rather than keys.
NEEDS_LABEL = {"screened": "screening the name", "filings": "the filings",
               "capstruct": "the capital structure", "industry": "the industry work",
               "model": "a forecast", "comps": "comparables",
               "docs": "the credit agreement", "memo": "a memo"}


def do(c: Career, case_id: str, case_name: str, key: str, stage: str = "") -> Result:
    """Spend the hours and apply the effect. Returns what to tell the player.

    This re-checks everything `offers` checks. The gate has to live here and not only in
    the view, because more than one interface now reaches it and a view that forgets to
    grey a button must not be able to buy an outcome the player has not earned.
    """
    a = BY_KEY.get(key)
    if a is None:
        return Result(False, "No such action", f"{key!r} is not something you can do.")
    if a.stages and stage and stage not in a.stages:
        return Result(False, "Not this situation",
                      f"{a.label} only applies to a case {' or '.join(a.stages).lower()}.")
    missing = [n for n in a.needs if not c.knowledge.has(case_id, n)]
    if missing:
        return Result(False, "Not yet",
                      f"{a.label} needs {NEEDS_LABEL.get(missing[0], missing[0])} first.")
    if a.unlocks and not a.repeatable and c.knowledge.has(case_id, a.unlocks):
        return Result(False, "Already done",
                      f"You have already done {a.label.lower()} on {case_name}.")
    cost = floor.hours(c, a.key, a.hours)
    if c.clock.hours_left < cost:
        return Result(False, "Not enough hours left today",
                      f"{a.label} takes {cost:g} hours and you have "
                      f"{c.clock.hours_left:g} left. End the day, or do something shorter.")
    if a.stat and getattr(c.character, a.stat) < a.stat_min:
        c.clock.hours_left -= cost * 0.4                 # a refused call still costs you time
        c.week.spend(cost * 0.4)
        c.log.append(f"d{c.clock.world_day}: {case_id} — {a.label} refused")
        return Result(False, "Refused", a.refusal)

    c.clock.hours_left = round(c.clock.hours_left - cost, 2)
    c.week.spend(cost)
    if a.unlocks:
        c.knowledge.unlock(case_id, a.unlocks)
    if case_id not in c.covered:
        c.covered.append(case_id)

    if key == "ic":
        return _ic_decision(c, case_id)

    if key == "join_group":
        # Going restricted has to touch the book, or the promise in the blurb is a
        # promise the engine never keeps. `Book.resolve` has always read `joined_group`
        # to choose between a case's participated and excluded prices; nothing outside
        # the tests ever set it, so until now approaching the group bought the sentence
        # and not the outcome. The solicitation route in `career/decisions.py` sets the
        # same flag, and answering one closes the other, so the two cannot double count.
        c.book.joined_group[case_id] = True
        c.book.late_terms.pop(case_id, None)     # a member of the group, on its own terms
        from career import decisions as _dec
        for o, p in _dec.live(c):
            if o.case_id == case_id:
                _dec.answer(c, o.key, "sign", founding=True)

    notes = c.character.award(a.xp, a.standing, a.street, a.credibility)
    c.log.append(f"d{c.clock.world_day}: {case_id} — {a.label}")
    detail = {
        "screen": f"{case_name} is on your watchlist. The news history and the quotes are "
                  f"open; everything else is work you have not done.",
        "filings": "The statements are open. Management's adjusted EBITDA and the reported "
                   "figure are both on the page, and the gap between them is yours to judge.",
        "capstruct": "Every tranche, with its maturity and its price. Note what is not in the "
                     "debt total: leases, factoring, and the drawn revolver.",
        "industry": "The competitive set and the management record. This is where you decide "
                    "whether the problem is the industry's or the company's.",
        "model": "Your forecast, not theirs. The downside case is the one that matters, "
                 "because that is the case in which you have to be right.",
        "comps": "Trading comps, precedents and asset values. The football field is drawn.",
        "docs": "Three and a half hours with the credit agreement. You now know what a "
                "majority of your fellow lenders can do to you.",
        "call_counsel": "Ninety minutes on the phone and you have the document. Counsel was "
                        "blunt about which structures are live.",
        "call_sellside": "Where the paper is, who is selling and why. Useful colour. Not a view.",
        "join_group": "You are restricted. The group's materials are open and you have a seat "
                      "when the structure is negotiated. You cannot trade this name while you "
                      "are in the room.",
        "memo": "Written. Thesis, instrument, size, risks and the trigger that would make you "
                "wrong. The committee will read it tomorrow.",
        "hearing": "A day in court. Both experts testified and they are far apart. The judge's "
                   "questions told you more than either report.",
    }.get(key, "")
    return Result(True, a.label, detail, notes)


# --------------------------------------------------------------------------- the floor
# The three parts of the first morning, in the order they play.
INTRO_PARTS = ("intro", "scene", "tour", "terminal")


def watch_intro(c: Career, part: str = "intro") -> Result:
    """A part of the first morning has been watched, or skipped. Free, and gates nothing.

    `intro` is the title and the MD's set-up, `scene` the cutscene after it (the offer in
    the committee room, the lift up to 31, the floor revealed), `tour` her walk round the floor, `terminal`
    her tour of the screen the first time you sit down. Each plays once for a campaign;
    `INTRO` replays the first. Watching one again changes nothing on the save.
    """
    if part not in INTRO_PARTS:
        return Result(False, "No such part", f"{part!r} is not part of the first morning.")
    attr = f"{part}_seen"
    first = not getattr(c.character, attr)
    setattr(c.character, attr, True)
    return Result(True, "First time" if first else "Seen before", "")


def talk(c: Career, who: str, choice: int) -> Result:
    """A conversation with somebody on the floor. A quarter of an hour, once a day each.

    What you say moves rapport, and rapport only ever buys time on the piece of work that
    person knows best (`floor.HELPS`). It is the three stats' rule with a face on it: a
    colleague who likes you opens a door, and what you find behind it is still yours.
    """
    if who not in floor.COLLEAGUES:
        return Result(False, "Nobody by that name", f"{who!r} does not sit on this floor.")
    p = floor.COLLEAGUES[who]
    if not floor.present(c, who):
        return Result(False, "Not in today",
                      "The intern seats are empty until the next class starts.")
    if floor.talked_today(c, who):
        return Result(False, "Already spoke today",
                      f"{p.name} has work to do. Try again tomorrow.")
    if c.clock.hours_left < floor.TALK_HOURS:
        return Result(False, "Not enough hours left today",
                      f"A conversation takes {floor.TALK_HOURS * 60:.0f} minutes and you "
                      f"have {c.clock.hours_left * 60:.0f} left.")
    b = floor.beat(c, who)
    if not 0 <= choice < len(b.choices):
        return Result(False, "Say something", "Pick one of the answers.")
    ch = b.choices[choice]
    c.clock.hours_left = round(c.clock.hours_left - floor.TALK_HOURS, 2)
    c.week.spend(floor.TALK_HOURS)
    f = floor.state(c)
    f["talked"][who] = c.clock.world_day
    notes = []
    if who in floor.MATES and ch.rapport:
        before = f["rapport"][who]
        after = max(0, min(floor.RAPPORT_MAX, before + ch.rapport))
        f["rapport"][who] = after
        if after != before:
            notes.append(f"{p.name} {'+' if after > before else '-'}1 rapport ({after}/"
                         f"{floor.RAPPORT_MAX})")
            if who in floor.HELPS and after == floor.RAPPORT_MAX > before:
                notes.append(f"{p.name} now {floor.HELPS[who][2]}")
    if ch.right is not None:
        from career import intern
        rec = intern.record(c)
        rec["asked"] += 1
        if ch.right:
            rec["right"] += 1
            rec["learnt"].append(intern.question(c).key)
            notes += c.character.award(xp=intern.XP_RIGHT)
            notes.append(f"{p.name} learnt it ({rec['right']} of {rec['asked']})")
        else:
            notes.append(f"{p.name} learnt the wrong thing ({rec['right']} of "
                         f"{rec['asked']})")
    c.log.append(f"d{c.clock.world_day}: talked to {p.name}")
    return Result(True, p.name, "\n".join(ch.reply), notes)


def call_management(c: Career, case_id: str, picks: list[int]) -> Result:
    """An hour on the phone with the company: three questions out of six, once per name.

    Gated on having read the filings, because a call you cannot check is a call you
    cannot learn anything from. What comes back is the company's framing beside the
    company's own numbers (`career/mgmt.py`); nothing is decided and nothing is graded.
    """
    from career import mgmt
    from situations.library import get_case
    try:
        s = get_case(case_id)
    except KeyError:
        return Result(False, "No such name", f"{case_id!r} is not on the screen.")
    if not c.knowledge.has(case_id, "filings"):
        return Result(False, "Read the filings first",
                      "The CFO will take the call, but you need the numbers in front of "
                      "you to know what to ask and to check what you are told.")
    if mgmt.done(c, case_id):
        return Result(False, "Already spoke to management",
                      f"One call per name. The transcript is in MGMT for {case_id}.")
    if c.clock.hours_left < mgmt.CALL_HOURS:
        return Result(False, "Not enough hours left today",
                      f"The call takes an hour and you have "
                      f"{c.clock.hours_left * 60:.0f} minutes.")
    n = len(mgmt.BUILDERS)
    if len(set(picks)) != mgmt.PICKS or not all(1 <= p <= n for p in picks):
        return Result(False, f"Pick {mgmt.PICKS} questions",
                      f"Three different numbers from 1 to {n}, as in ASK 1 3 5.")
    qs = mgmt.answers(s)
    keys = [qs[p - 1].key for p in picks]
    c.clock.hours_left = round(c.clock.hours_left - mgmt.CALL_HOURS, 2)
    c.week.spend(mgmt.CALL_HOURS)
    c.floor.setdefault("mgmt", {})[case_id] = {"day": c.clock.world_day, "asked": keys}
    body = mgmt.transcript(s, keys)
    c.post("desk", "Management call", f"{s.name}: call with the CFO", body, case_id=case_id)
    notes = c.character.award(xp=mgmt.XP)
    c.log.append(f"d{c.clock.world_day}: management call on {case_id}")
    return Result(True, f"{s.name}: an hour with the CFO", body, notes)
