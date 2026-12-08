"""The floor: the people you sit with, and what talking to them costs and opens.

Four colleagues and the MD. Each has a temperament, a specialism and a few things they
say about whatever is on the tape today. Talking to one costs a quarter of an hour, the
same budget the analysis draws on, so the eight-hour triage now includes people.

The rule that holds everywhere else holds here. Rapport is access, never correctness:
a colleague who likes you saves you time on the piece of work they know best, and
nothing they say decides anything. Every line is built from what is already public: the
news on the tape, the mark on the screen, and counts of your own work. None of it reads
a case's resolution, and `tests/test_floor.py` probes every line against every case to
make sure it never does.
"""
from __future__ import annotations

import random
from dataclasses import dataclass, field

TALK_HOURS = 0.25
RAPPORT_START = 1
RAPPORT_MAX = 3

# Which piece of work each colleague makes quicker once they trust you, and by how much.
# Time only. A shorter afternoon with the credit agreement is still the same agreement.
HELPS = {
    "marcus": ("call_sellside", 0.25, "makes the introduction on desk calls"),
    "hana":   ("docs",          0.5,  "reads the credit agreement with you"),
    "tom":    ("industry",      0.5,  "shares his sector notes"),
    "ade":    ("comps",         0.5,  "hands over his precedent file"),
}


@dataclass(frozen=True)
class Colleague:
    key: str
    name: str
    role: str
    temper: str
    domain: tuple[str, ...]          # news sources they react to; empty = anything
    chatter: tuple[str, ...]         # muttered at their desk, short enough for a bubble
    look: dict = field(default_factory=dict)   # portrait: skin, hair, style, extras


COLLEAGUES: dict[str, Colleague] = {c.key: c for c in (
    Colleague("marcus", "Marcus", "Trading desk",
              "Talks in prices. Respects anyone who asks who is on the other side.",
              ("Bloomberg", "Wire", "Desk"),
              ("WHERE'S IT BID?", "DONE.", "WHO'S SELLING?"),
              {"skin": "#a8744a", "hair": "#2b1d14", "style": "short", "shirt": "#3f6cc0",
               "tie": "#e0574c", "mood": "grin"}),
    Colleague("hana", "Hana", "Legal and documents",
              "Precise. Warm to anyone who reads the agreement and not the summary.",
              ("Covenant Review", "8-K", "Octus", "Docket"),
              ("DEFINITIONS..", "PAGE 212..", "HM."),
              {"skin": "#e6c3a0", "hair": "#4a3a28", "style": "long", "shirt": "#4c9e74",
               "glasses": "#c9cedd", "mood": "calm"}),
    Colleague("tom", "Tom", "Analyst, your year",
              "Anxious, generous, quietly competitive. Recuts his model when he worries.",
              ("8-K", "Wire", "10-K footnote", "10-Q"),
              ("RECUTTING..", "AGAIN.", "COFFEE?"),
              {"skin": "#d8a579", "hair": "#1d1510", "style": "messy", "shirt": "#8a5fc0",
               "mood": "worried"}),
    Colleague("ade", "Ade", "Research, three cycles in",
              "Has seen every headline before. Answers questions with better questions.",
              (),
              ("SEEN IT.", "ONE SOURCE?", "CYCLES.."),
              {"skin": "#7a4e30", "hair": "#9aa0ad", "style": "crop", "beard": "#9aa0ad",
               "shirt": "#c08a3f", "mood": "calm"}),
    Colleague("ferrance", "Martin Ferrance", "Managing director",
              "Dry and exacting. Praise is rare and means something.",
              (),
              ("ON A CALL.",),
              {"skin": "#d6a384", "hair": "#2a1f19", "style": "short", "beard": "#54504c",
               "shirt": "#23242b", "tie": "#9aa0ab", "mood": "grin"}),
    Colleague("kamensky", "Kamensky", "Managing director, co-head",
              "Even-tempered and quick. Asks what you would lose before what you would make.",
              (),
              ("SIZE IT.", "DOWNSIDE?"),
              {"skin": "#ecc3a4", "hair": "#b4977a", "style": "bald",
               "shirt": "#27324a", "tie": "#6f9ed6", "mood": "grin"}),
    Colleague("intern", "Priya", "Intern",
              "Bright, new, and asks the question everybody else stopped asking.",
              (),
              ("WHAT'S A PIK?", "TAKING NOTES.", "WHY?"),
              {"skin": "#b9835a", "hair": "#1a1210", "style": "long", "shirt": "#5a8fd0",
               "mood": "calm"}),
)}
MATES = ("marcus", "hana", "tom", "ade")      # the four with rapport; the MDs have Standing


@dataclass(frozen=True)
class Choice:
    text: str
    rapport: int
    reply: tuple[str, ...]
    right: bool | None = None        # only the intern's questions have a right answer


@dataclass(frozen=True)
class Beat:
    """One conversation: what they open with, and the three ways you can answer."""
    who: str
    lines: tuple[str, ...]
    choices: tuple[Choice, ...]


# --------------------------------------------------------------------------- state
def state(c) -> dict:
    """The floor's part of the save, created on first use."""
    f = c.floor
    f.setdefault("rapport", {k: RAPPORT_START for k in MATES})
    for k in MATES:
        f["rapport"].setdefault(k, RAPPORT_START)
    f.setdefault("talked", {})
    return f


def rapport(c, who: str) -> int:
    return state(c)["rapport"].get(who, RAPPORT_START)


def talked_today(c, who: str) -> bool:
    return state(c)["talked"].get(who) == c.clock.world_day


def hours(c, key: str, base: float) -> float:
    """What a piece of work costs you, given who on the floor trusts you."""
    for who, (action, saved, _) in HELPS.items():
        if action == key and rapport(c, who) >= RAPPORT_MAX:
            return round(base - saved, 2)
    return base


# --------------------------------------------------------------------------- the mood
# The floor feels the market before any screen says so. Keyed on the word the macro layer
# already gives the window (`Macro.weather`), so the room, the sky and the MACRO screen
# cannot describe three different markets. A mood is a word and some chatter: no price,
# no name, no answer is in it.
MOODS = {"Wide open": "easy", "Open": "easy", "Normal": "steady",
         "Tightening": "tense", "Shut": "panic"}

MOOD_CHATTER = {
    "easy":   {"marcus": ("LUNCH?", "ALL BID."), "hana": ("NEW ISSUE..",),
               "tom": ("LEAVING AT SIX.",), "ade": ("TOO EASY.",), "ferrance": ("ON A CALL.",), "kamensky": ("CAREFUL HERE.",)},
    "steady": {},
    "tense":  {"marcus": ("NO BIDS.", "WIDER.", "PHONES.."), "hana": ("CALL COUNSEL.",),
               "tom": ("RECUTTING..", "UH OH."), "ade": ("HERE WE GO.",),
               "ferrance": ("IN MY OFFICE.",), "kamensky": ("WHAT'S OUR SIZE?",)},
    "panic":  {"marcus": ("NO BIDS.", "SHUT.", "PICK UP.."), "hana": ("WAIVERS..",),
               "tom": ("NOT AGAIN.", "SELLING?"), "ade": ("SEEN WORSE.",),
               "ferrance": ("DOOR'S SHUT.",), "kamensky": ("CASH FIRST.",)},
}


def mood(c) -> str:
    """'easy', 'steady', 'tense' or 'panic', from the credit cycle and nothing else."""
    m = getattr(c.book, "macro", None)
    if m is None:
        return "steady"
    return MOODS[m.weather[0]]


def chatter(c, who: str) -> tuple[str, ...]:
    return MOOD_CHATTER[mood(c)].get(who) or COLLEAGUES[who].chatter


# --------------------------------------------------------------------------- the shelf
def shelf(c) -> list[dict]:
    """A deal toy for every case you saw through to the end, oldest first.

    On a real desk the shelf of lucite is the track record anyone walking past can read.
    It is built from cases already resolved, so everything on it is already in your
    inbox; a loss gets a block too, cracked.
    """
    from situations.library import get_case
    out = []
    for cid, rec in c.book.closed.items():
        try:
            name = get_case(cid).name
        except KeyError:
            name = cid
        v = c.verdicts.get(cid) or {}
        out.append({"id": cid, "name": name, "path": rec.get("path_label", ""),
                    "pnl": rec.get("pnl", 0.0), "cracked": rec.get("pnl", 0.0) < 0,
                    "score": v.get("score"),
                    "day": state(c).get("resolved_on", {}).get(cid, v.get("day"))})
    out.sort(key=lambda r: (r["day"] is None, r["day"] or 0))
    return out


# --------------------------------------------------------------------------- the rivalry
# Tom forms his own view of each name you commit to, from the mark and nothing else, so
# he is sometimes right and sometimes not. When he is on the other side of you, the
# resolution settles it in front of the desk. His view is public reasoning; who turned out
# to be right is written in by the world on resolution day (`career/world.py`), because
# this module never sees an outcome.
def _mid(c, case_id: str) -> float | None:
    px = _mark(c, case_id)
    return None if px is None else (px[1] + px[2]) / 2


def your_side(c, case_id: str) -> str | None:
    """'long', 'short' or None: the sign of what you hold in the name, by market value."""
    net = 0.0
    for (cid, _t), p in c.book.positions.items():
        if cid == case_id:
            net += p.face
    return None if abs(net) < 1e-9 else ("long" if net > 0 else "short")


def tom_view(c, case_id: str) -> str | None:
    """Tom's side on a name: long below 60, short above, and a contrarian streak on about
    a third of names, fixed per name. A view from the price alone is exactly as good as it
    sounds, which is the point of having him."""
    mid = _mid(c, case_id)
    if mid is None:
        return None
    side = "long" if mid < 60 else "short"
    if random.Random(f"tom:{case_id}").random() < 0.33:
        side = "short" if side == "long" else "long"
    return side


TOM_REASON = {"long": "Whatever it gets back is already in the price. I'd own it.",
              "short": "Par is a long way up from here and the coupon won't get it there."}


def on_commit(c, case_id: str) -> dict | None:
    """Tom takes a side when you commit. Returns the record, or None if you are flat."""
    you = your_side(c, case_id)
    tom = tom_view(c, case_id)
    if you is None or tom is None:
        return None
    rec = {"tom": tom, "you": you, "mark": round(_mid(c, case_id), 2),
           "day": c.clock.world_day, "tom_right": None, "you_right": None}
    state(c).setdefault("rivals", {})[case_id] = rec
    return rec


def tally(c) -> tuple[int, int]:
    """(you, Tom): resolved names where you were on opposite sides, by who was right."""
    you = tom = 0
    for r in state(c).get("rivals", {}).values():
        if r["tom"] == r["you"] or r["tom_right"] is None:
            continue
        you += bool(r["you_right"])
        tom += bool(r["tom_right"])
    return you, tom


# --------------------------------------------------------------------------- the tape
def _latest(c, sources: tuple[str, ...]):
    """The newest piece of news on your tape from one of these sources."""
    for m in reversed(c.inbox):
        if m.kind == "news" and m.case_id and (not sources or m.sender in sources):
            return m
    return None


def _headline(m) -> tuple[str, str]:
    """('Calderon Stores', 'Two CLOs sell ...') from a posted subject."""
    name, _, head = m.subject.partition(": ")
    return (name, head) if head else ("", m.subject)


def _mark(c, case_id: str) -> tuple[str, float, float] | None:
    """The first tranche's mark, as the screen shows it. Every printed price is the mark."""
    from situations.library import get_case
    try:
        s = get_case(case_id)
    except KeyError:
        return None
    if not s.tranches:
        return None
    t = s.tranches[0]
    bid, ask = c.book.quote(s, t.id)
    return t.name, bid, ask


def _rng(c, who: str) -> random.Random:
    return random.Random(f"{c.seed}:{c.clock.world_day}:{who}")


# --------------------------------------------------------------------------- what they say
def beat(c, who: str) -> Beat:
    """Today's conversation with one person. Fixed for the day, so asking twice is the
    same conversation and the answer you pick is judged against what you were shown."""
    return {"marcus": _marcus, "hana": _hana, "tom": _tom, "ade": _ade,
            "ferrance": _ferrance, "kamensky": _kamensky, "intern": _intern}[who](c)


def present(c, who: str) -> bool:
    """Everyone is in every day, except the intern, who is in for the two seasons."""
    from career import intern
    return who != "intern" or intern.season(c) is not None


def _marcus(c) -> Beat:
    m = _latest(c, COLLEAGUES["marcus"].domain) or _latest(c, ())
    if m is None:
        return Beat("marcus", (
            {"easy": "Everything's bid. Nobody wants to sell me anything.",
             "steady": "Quiet tape. Nothing trading that you'd care about yet.",
             "tense": "Phones haven't stopped. Lots of asking, not much trading.",
             "panic": "There are no bids. Everybody's calling and nobody's lifting."}[mood(c)],
            "Screen a few names. Then come and ask me where they trade."), (
            Choice("What should I ask you when I do?", +1,
                   ("Who's selling, and why. Price is the easy part.",)),
            Choice("Will do.", 0, ("Good.",)),
            Choice("I'll get prices off the screen.", -1,
                   ("The screen tells you where it was. I tell you where it is.",)),
        ))
    else:
        name, head = _headline(m)
        px = _mark(c, m.case_id)
        first = (f"{name}. The {px[0]} is {px[1]:.1f} bid, {px[2]:.1f} offered."
                 if px else f"{name} is moving.")
        lines = (first, f"And the tape says: {head}.")
    return Beat("marcus", lines, (
        Choice("Who's on the other side of it?", +1,
               ("That's the right question. Nobody buys paper by accident.",
                "Ask me that every morning and we'll get on fine.")),
        Choice("So is it cheap?", 0,
               ("Cheap is your job. I tell you where it trades.",)),
        Choice("Not now, Marcus.", -1,
               ("Your call. It'll be somewhere else by lunch, or it won't.",)),
    ))


def _hana(c) -> Beat:
    m = _latest(c, COLLEAGUES["hana"].domain)
    if m is None:
        return Beat("hana", (
            "I'm reading an indenture for fun. Don't tell anyone.",
            "When one of your names files something, come and find me."), (
            Choice("What do you read first in one?", +1,
                   ("The definitions. Everything that goes wrong in a credit agreement "
                    "starts in a definition.",)),
            Choice("I will.", 0, ("Bring coffee.",)),
            Choice("For fun?", -1, ("Somebody on this floor has to.",)),
        ))
    else:
        name, head = _headline(m)
        lines = (f"{m.sender} on {name}: {head}.",
                 "Everyone on the Street will read the summary of it.")
    return Beat("hana", lines, (
        Choice("And nobody will read the document.", +1,
               ("Exactly. The summary is six pages. The agreement is four hundred.",
                "Bring coffee one afternoon and we'll read it properly.")),
        Choice("Can you tell me what the document says?", 0,
               ("I can tell you where to start. The definitions.",
                "Everything that goes wrong in a credit agreement starts in a definition.")),
        Choice("I'll go with the summary.", -1,
               ("Then you'll know exactly what everyone else knows.",)),
    ))


def _name(case_id: str) -> str:
    from situations.library import get_case
    try:
        return get_case(case_id).name
    except KeyError:
        return case_id


def _tom_rival(c) -> Beat | None:
    """Tom on the names you and he disagree about: settled ones first, then open ones."""
    rivals = state(c).get("rivals", {})
    done = [(cid, r) for cid, r in rivals.items()
            if r["tom_right"] is not None and r["tom"] != r["you"]
            and c.clock.world_day - r.get("settled", -99) <= 7]
    if done:
        cid, r = max(done, key=lambda kv: kv[1].get("settled", 0))
        you, tom = tally(c)
        score = (f"{you}-{tom} to you" if you > tom else
                 f"{tom}-{you} to me" if tom > you else f"level at {you}-{tom}")
        if r["you_right"] and not r["tom_right"]:
            lines = (f"{_name(cid)} came in. You had it and I didn't.",
                     f"That makes it {score}. Don't say anything.")
        elif r["tom_right"] and not r["you_right"]:
            lines = (f"{_name(cid)} came in. I was {r['tom']} and you were {r['you']}.",
                     f"That makes it {score}. I'm going to enjoy this for exactly one day.")
        else:
            lines = (f"{_name(cid)} came in and neither of us looks clever.",
                     f"Still {score}.")
        return Beat("tom", lines, (
            Choice("Fair. What did you see that I didn't?" if r["tom_right"] and not r["you_right"]
                   else "What would you do differently?", +1,
                   ("Honestly? Half of it was the price. I got lucky or I got it right, "
                    "and I won't know which until I've done it ten times.",)),
            Choice("Next one.", 0, ("Next one.",)),
            Choice("It's not a competition, Tom.", -1, ("It's a little bit a competition.",)),
        ))
    live = [(cid, r) for cid, r in rivals.items()
            if r["tom_right"] is None and r["tom"] != r["you"] and cid not in c.book.closed]
    if live:
        cid, r = max(live, key=lambda kv: kv[1]["day"])
        return Beat("tom", (
            f"I'm still {r['tom']} {_name(cid)} in my head. You're {r['you']}.",
            TOM_REASON[r["tom"]]), (
            Choice("Walk me through it.", +1,
                   (TOM_REASON[r["tom"]], "That's all I've got. I'm not saying it's enough.")),
            Choice("We'll see when it resolves.", 0, ("We will.",)),
            Choice("You haven't done the work on it.", -1,
                   ("Neither has the market, and it still has a price.",)),
        ))
    return None


def _tom(c) -> Beat:
    rival = _tom_rival(c)
    if rival:
        return rival
    m = _latest(c, COLLEAGUES["tom"].domain)
    if m is None:
        return Beat("tom", (
            "Is it just me, or does the first week feel like a month?",
            "I've rebuilt my template three times and I haven't got a name yet."), (
            Choice("Same. Want to compare templates later?", +1,
                   ("Yes. Please. I think mine has a circular reference I can't find.",)),
            Choice("Pick a name and start. The template will follow.", +1,
                   ("You sound like Ferrance.", "That's probably a compliment.")),
            Choice("It's just you.", 0, ("Great. Thanks.",)),
        ))
    else:
        name, head = _headline(m)
        lines = (f"Did you see {name}? {head}.",
                 "I've had to rethink my numbers. Again.")
    return Beat("tom", lines, (
        Choice("What does it change in your model?", +1,
               ("Working capital, probably. I'll know once I've rebuilt it.",
                "Fourth time lucky.")),
        Choice("Want to split the work on it?", +1,
               ("Ferrance would have both our heads. Committee wants your view, not ours.",
                "Coffee later, though. I need to complain to someone.")),
        Choice("Rough.", 0,
               ("Tell me about it.",)),
    ))


def _ade(c) -> Beat:
    m = _latest(c, ())
    if m is None:
        return Beat("ade", (
            "Nothing on the tape yet. Enjoy it.",
            "In my experience the quiet weeks are when the documents get written."), (
            Choice("What do you watch for when it's quiet?", +1,
                   ("Who's hired advisers. Who's stopped answering the phone.",
                    "Then I wait for the 8-K.")),
            Choice("I'll enjoy it.", 0, ("You won't. Nobody does.",)),
            Choice("Quiet is boring.", -1, ("Quiet is when the work gets done.",)),
        ))
    else:
        name, head = _headline(m)
        lines = (f"{m.sender}: {head}.",
                 "I've read that kind of headline about forty times in twenty years.")
    return Beat("ade", lines, (
        Choice("What do you make of it?", +1,
               ("Depends who said it, and who gains if you believe it.",
                "What would you need to see before you were sure?")),
        Choice("Sounds like it matters.", 0,
               ("Maybe. What would make it not matter?",)),
        Choice("Old news.", -1,
               ("Usually. Not always.",)),
    ))


def _ferrance(c) -> Beat:
    covered = len(c.covered)
    memos = sum(1 for k in c.covered if c.knowledge.has(k, "memo"))
    waiting = sum(1 for m in c.inbox if m.parked)
    if covered == 0:
        first = "The screen is full of names and you haven't picked one."
    else:
        first = (f"You're on {covered} name{'s' if covered != 1 else ''} and you've "
                 f"written {memos} memo{'s' if memos != 1 else ''}.")
    second = ("Something in your inbox is waiting on you. It won't wait forever."
              if waiting else "Nobody's waiting on you today. That won't last.")
    toys = shelf(c)
    recent = [r for r in toys if r["day"] is not None and c.clock.world_day - r["day"] <= 7]
    if recent:
        r = recent[-1]
        first = (f"{r['name']} is on your shelf. " +
                 ("A loss is still a result. Read why." if r["cracked"]
                  else "Good. Now do it again without the luck."))
    elif mood(c) == "panic":
        second = "The market's shut. Nothing refinances. This is when the work pays."
    elif mood(c) == "easy":
        second = "Everything's bid. Be careful what you buy in a market like this."
    return Beat("ferrance", (first, second), (
        Choice("Which names should I prioritise?", 0,
               ("That's the job.", "If I chose for you, I'd need a different analyst.")),
        Choice("Any advice?", 0,
               ("Read everything before you decide anything. Then decide.",)),
        Choice("Understood.", 0,
               ("Good.",)),
    ))


def _kamensky(c) -> Beat:
    """The co-head: the book, not the name. What you hold, and what it could cost you."""
    memos = sum(1 for k in c.covered if c.knowledge.has(k, "memo"))
    if not c.covered:
        first = "Nothing on your list yet. Pick something you can finish."
    elif memos == 0:
        first = (f"{len(c.covered)} name{'s' if len(c.covered) != 1 else ''} started, "
                 f"none written up. A view nobody can read is not a view.")
    else:
        first = (f"{memos} memo{'s' if memos != 1 else ''} in. Before you tell me what it "
                 f"makes, tell me what it loses.")
    second = {"easy": "Easy markets make everyone look clever. Size for the day it stops.",
              "steady": "Quiet weeks are when you do the reading nobody else does.",
              "tense": "When it gets like this, the documents matter more than the model.",
              "panic": "Nobody is selling you anything good at a fair price today. Wait for it."}[mood(c)]
    return Beat("kamensky", (first, second), (
        Choice("How big should a position be?", 0,
               ("As big as you can be wrong in.", "Work out the loss first. Then the size.")),
        Choice("What do you look at first?", 0,
               ("Where I sit in the structure, and who sits ahead of me.",)),
        Choice("Got it.", 0,
               ("Good. Go and do it.",)),
    ))


def _intern(c) -> Beat:
    from career import intern
    q = intern.question(c)
    lines = ("Can I ask you something? Everyone else looks busy.", q.ask)
    choices = []
    for text, ok in intern.order(c, q):
        if ok:
            reply = ("That makes sense. Writing it down.", q.why)
        else:
            reply = (f"Okay. So: {text[0].lower() + text[1:]}",
                     f"Ade, from across the aisle: Not quite. {q.why}")
        choices.append(Choice(text, 0, reply, right=ok))
    return Beat("intern", lines, tuple(choices))


# --------------------------------------------------------------------------- for the room
def view(c) -> dict:
    """What the office needs to draw the floor: who is where in your esteem, and what
    they mutter. Rapport is shown, because hidden access is a door you cannot find."""
    out = {}
    for k, p in COLLEAGUES.items():
        helps = HELPS.get(k)
        out[k] = {"name": p.name, "role": p.role, "temper": p.temper,
                  "chatter": list(chatter(c, k)), "look": p.look,
                  "rapport": rapport(c, k) if k in MATES else None,
                  "rapport_max": RAPPORT_MAX if k in MATES else None,
                  "talked": talked_today(c, k), "present": present(c, k),
                  "helps": (f"At {RAPPORT_MAX}: {helps[2]} "
                            f"({helps[1] * 60:.0f} minutes off)") if helps else ""}
    from career import intern
    out["intern"]["role"] = intern.season(c) or "Intern"
    return out


def room(c) -> dict:
    """The rest of what the office draws: the mood, the shelf, and the score with Tom."""
    from career import intern
    you, tom = tally(c)
    rec = intern.record(c)
    return {"mood": mood(c), "shelf": shelf(c), "tally": [you, tom],
            "mentored": [rec["right"], rec["asked"]]}
