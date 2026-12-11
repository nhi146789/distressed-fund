"""The world: which names exist, when they arrive, and what happened while you were away.

Hybrid by design. The six authored cases are the deep ones — hand-checked, each teaching a
specific mechanic — and they arrive early, because they are the ones worth your first weeks.
The generated names arrive steadily after that and give the career its breadth: dozens of
situations you will never have time to work properly, which is the actual condition of the
job.

The rule that holds the whole thing together: **time moves the world, never your desk.**
Days pass on the real calendar and news accrues. Prices drift. New names appear. Nothing
that needs a decision from you is decided without you — those park in the inbox and wait,
however long you are gone.
"""
from __future__ import annotations

from dataclasses import dataclass
from functools import lru_cache

import numpy as np

from career.judgement import Calls, mark
from career.model import Career
from situations.library import CASES
from situations.procedural import universe

AUTHORED_ARRIVALS = [0, 0, 2, 5, 9, 14]         # the deep cases, over the first fortnight
PROC_FIRST_DAY = 1
# Deal flow is front-loaded: the screen needs to be fuller than you can work by the end of
# the first fortnight, because triage is the skill. After that it settles into a trickle.
PROC_SPACING_EARLY = (1, 3)
PROC_SPACING_LATER = (3, 9)
PROC_EARLY_COUNT = 14


@dataclass(frozen=True)
class Listing:
    case_id: str
    arrival_day: int
    authored: bool


@lru_cache(maxsize=4)
def _schedule(seed: int, n_proc: int) -> tuple[Listing, ...]:
    rng = np.random.default_rng(np.random.SeedSequence([int(seed), 9_1_1]))
    out = [Listing(s.id, AUTHORED_ARRIVALS[i % len(AUTHORED_ARRIVALS)], True)
           for i, s in enumerate(CASES)]
    day = PROC_FIRST_DAY
    for i, s in enumerate(universe(seed, n_proc)):
        spacing = PROC_SPACING_EARLY if i < PROC_EARLY_COUNT else PROC_SPACING_LATER
        day += int(rng.integers(*spacing))
        out.append(Listing(s.id, day, False))
    return tuple(sorted(out, key=lambda l: l.arrival_day))


@lru_cache(maxsize=4)
def _index(seed: int, n_proc: int) -> dict:
    d = {s.id: s for s in CASES}
    for s in universe(seed, n_proc):
        d.setdefault(s.id, s)                    # an authored id always wins
    return d


def roll_day(c, hours_per_day: float = 8.0) -> list[str]:
    """Advance one day and, if that crosses into a new week, settle the old one.

    Every path that moves time goes through here — ending a day, advancing the clock,
    catching up on a real-world absence — so there is one place where a week can close
    and exactly one set of rules for what that costs.
    """
    from career.week import HOURS_PER_DAY, Week, leave_penalty, settle
    from situations.macro import at_week
    notes: list[str] = []
    c.clock.advance(1, hours_per_day)
    # A desk day is a day you worked. This is the only place one accrues: an absence goes
    # through `Clock.catch_up`, which moves the world day and not this one. Every deadline
    # on a decision counts in these, which is what lets a fortnight away cost you nothing.
    c.clock.desk_day += 1
    # The market moved while the day passed. Nothing is stored: the cycle is a function
    # of the week, so the mark is correct on load as well as on advance.
    c.book.macro = at_week(c.clock.week_index)
    if c.clock.week_index != c.week.index:
        was_on_leave = c.week.on_leave
        c.week, wk_notes = settle(c.week)
        c.week.index = c.clock.week_index
        notes += wk_notes
        if c.week.on_leave and not was_on_leave:
            c.character.award(credibility=leave_penalty())
            c.post("desk", "Human resources", "Signed off",
                   "You have been signed off for the week. The desk will cover your names. "
                   "Nothing resolves without you and nothing is lost, but the week is gone "
                   "and your committee has noticed.")
    # The day can never offer more than the week has left in it.
    c.clock.hours_left = round(min(HOURS_PER_DAY, c.week.hours_left), 2)
    # A solicitation can only run out on a day you chose to spend elsewhere.
    from career import decisions as _dec
    notes += _dec.sweep(c)
    return notes




def _signed_money(pnl: float) -> str:
    """-$0.4M, not $-0.4M."""
    return f"{'+' if pnl >= 0 else '-'}${abs(pnl):,.1f}M"


def _resolved_line(name: str, path_label: str, pnl: float) -> str:
    # The label is not lower-cased: it carries proper nouns (Fifth Circuit, LME, Chapter 11).
    return f"{name} resolved \u2014 {path_label}, {_signed_money(pnl)}"

class World:
    def __init__(self, seed: int = 20270111, n_proc: int = 48):
        self.seed, self.n_proc = seed, n_proc

    # ---- the weather
    def macro(self, c):
        """The market this campaign is in, derived from its week. Never stored."""
        from situations.macro import at_week
        return at_week(c.clock.week_index, self.seed)

    def mark_book(self, c) -> None:
        """Point the book at the current cycle, so every quote it gives is marked to it.

        One line, one place. Everything downstream — the order ticket, NAV, the screening
        page, market-implied value — reads prices through `Book.quote`, so setting it here
        is the whole of 'prices drift'.
        """
        c.book.macro = self.macro(c)

    # ---- the names
    def case(self, case_id: str):
        return _index(self.seed, self.n_proc)[case_id]

    def schedule(self) -> tuple[Listing, ...]:
        return _schedule(self.seed, self.n_proc)

    def live(self, day: int) -> list[Listing]:
        """Everything that has arrived on your screen by this day."""
        return [l for l in self.schedule() if l.arrival_day <= day]

    def arrivals_between(self, a: int, b: int) -> list[Listing]:
        return [l for l in self.schedule() if a < l.arrival_day <= b]

    def next_arrival(self, day: int) -> Listing | None:
        return next((l for l in self.schedule() if l.arrival_day > day), None)

    def arrival_of(self, case_id: str) -> int | None:
        return next((l.arrival_day for l in self.schedule() if l.case_id == case_id), None)

    def news_out(self, s, day: int) -> list:
        """The tape items already out on this world day, oldest first.

        A case's news is dated from its arrival: negative is history, positive is what is
        still to come. Everything that shows the player the tape goes through here, so an
        item dated after today is never printed, posted or drawn."""
        arr = self.arrival_of(s.id)
        if arr is None:
            return []
        return sorted((n for n in s.news if arr + n.day <= day), key=lambda n: n.day)

    # ---- what happened while you were away
    def catch_up(self, c: Career, days: int) -> list[str]:
        """Post messages for the days that passed. Returns one-line summaries.

        News arrives on names you are covering, and new paper arrives on the screen.
        Nothing resolves: a decision that needs you is still waiting for you.
        """
        if days <= 0:
            return []
        day = c.clock.world_day
        # Coupons are paid and borrow is charged for the days that passed. The book does
        # not know the date; this is the one place it is told, and `resolve_due` below
        # tells it again for the case it closes.
        c.book.accrue(day)
        rng = np.random.default_rng(np.random.SeedSequence([c.seed, day, days]))
        summary = []

        new = self.arrivals_between(day - days, day)
        if new:
            names = [self.case(l.case_id) for l in new]
            body = "\n".join(
                f"- **{s.name}** ({s.sector}, {s.stage}) — {s.one_liner}" for s in names[:10])
            extra = f"\n\n…and {len(names) - 10} others." if len(names) > 10 else ""
            c.post("desk", "Trading desk", f"{len(names)} new situation"
                   f"{'s' if len(names) != 1 else ''} on the screen",
                   f"Paper is being shown in the following names:\n\n{body}{extra}\n\n"
                   f"Screening each one costs half an hour. Doing the work costs a day and a "
                   f"half. You will not get to all of them, and choosing is the job.")
            summary.append(f"{len(names)} new name{'s' if len(names) != 1 else ''} on the screen")

        # News arrives on some of your names, not all of them every day. An inbox that fills
        # faster than you can read it is a worse problem than a quiet one.
        posted = 0
        for cid in c.covered:
            if rng.random() > 1 - (1 - 0.25) ** min(days, 6):
                continue
            try:
                s = self.case(cid)
            except KeyError:
                continue
            pool = [n for n in self.news_out(s, day) if n.day > -200]
            if not pool:
                continue
            item = pool[int(rng.integers(len(pool)))]
            c.post("news", item.source, f"{s.name}: {item.headline}", item.body, case_id=cid)
            posted += 1
        if posted:
            summary.append(f"news on {posted} name{'s' if posted != 1 else ''} you cover")

        # The inbox is a working surface, not an archive. Read, unparked mail ages out.
        if len(c.inbox) > 150:
            keep = [m for m in c.inbox if m.unread or m.parked]
            c.inbox = (c.inbox[-40:] if len(keep) > 150 else keep[-150:])

        # A decision that arrives is the one thing the world may put in front of you
        # while you were away. It parks; it is not decided for you.
        from career import decisions as _dec
        summary += _dec.check_arrivals(c, self)

        closed = self.resolve_due(c)
        for rec in closed:
            s = self.case(rec["case_id"])
            summary.append(_resolved_line(s.name, rec["path_label"], rec["pnl"]))

        if c.parked():
            summary.append(f"{len(c.parked())} decision{'s' if len(c.parked()) != 1 else ''} "
                           f"still waiting for you")
        return summary

    # ---- committing, and resolving on the clock
    def commit(self, c: Career, case_id: str) -> dict:
        """Commit a recommendation. Trading closes and the clock starts running.

        This is the one thing that resolves without you in the room, and it does so
        legitimately: you already took the decision. What you cannot do is un-take it.
        """
        s = self.case(case_id)
        if case_id in c.book.closed:
            return {"ok": False, "msg": "That case is already resolved."}
        if c.book.committed.get(case_id):
            day = c.commitments.get(case_id, c.clock.world_day)
            return {"ok": False, "msg": f"Already committed. It resolves on day {day}."}
        c.book.committed[case_id] = True
        weeks = max(1, int(s.hidden.weeks_to_resolution))
        c.commitments[case_id] = c.clock.world_day + weeks * 7
        c.post("desk", "Risk", f"{s.name}: committed",
               f"Trading is closed in {s.id}. On the record this kind of situation takes "
               f"about {weeks} weeks to resolve, so expect an answer around day "
               f"{c.commitments[case_id]}. Nothing more is required from you.",
               case_id=case_id)
        c.character.award(xp=30)
        # Tom takes a side, from the price alone, and says so. A rival with a view and no
        # inside knowledge: the resolution settles it, and `resolve_due` writes in who won.
        from career import floor
        r = floor.on_commit(c, case_id)
        if r:
            agree = r["tom"] == r["you"]
            c.post("desk", "Tom", f"{s.name}: " + ("for once we agree" if agree
                                                   else f"I'd be {r['tom']}"),
                   ("You're " + r["you"] + ". So am I, for what it's worth. "
                    if agree else f"You're {r['you']}. I'd be {r['tom']}. ")
                   + floor.TOM_REASON[r["tom"]]
                   + ("" if agree else " We'll find out who's right when it resolves."),
                   case_id=case_id)
        return {"ok": True, "msg": f"Committed. Resolves around day {c.commitments[case_id]}.",
                "resolves": c.commitments[case_id]}

    def resolve_due(self, c: Career) -> list[dict]:
        """Close any case you committed to whose time has come."""
        out = []
        for cid, day in sorted(c.commitments.items(), key=lambda kv: kv[1]):
            if day > c.clock.world_day or cid in c.book.closed:
                continue
            s = self.case(cid)
            rec = c.book.resolve(cid, day=c.clock.world_day)
            out.append(rec)
            self._settle_floor(c, s, cid, rec)

            # Now the answer is known, so the calls in the memo can be marked. This is
            # the feedback the whole loop exists to deliver, and until it existed the
            # game only ever told you whether you had made money.
            verdict_line = ""
            calls = Calls.from_dict(c.calls.get(cid))
            if not calls.missing():
                findings, score = mark(s, calls, rec["pnl"], rec)
                c.verdicts[cid] = {
                    "score": score, "day": c.clock.world_day,
                    "findings": [{"key": f.key, "label": f.label, "ok": f.ok,
                                  "detail": f.detail, "weight": f.weight} for f in findings]}
                wrong = [f.label.lower() for f in findings if f.ok is False]
                verdict_line = (f"\n\nYour calls scored {score}%."
                                + (" Wrong on: " + ", ".join(wrong) + "." if wrong
                                   else " Every call held."))
                c.character.award(xp=round(score * 0.8),
                                  credibility=2 if score >= 60 else -1)

            c.post("desk", "Risk", f"{s.name}: {s.hidden.path_label}",
                   f"{s.hidden.narrative}\n\nYour result: {_signed_money(rec['pnl'])}."
                   f"{verdict_line}\n\n{s.hidden.lesson}", case_id=cid, parked=False)
            c.character.award(xp=60 if rec["pnl"] > 0 else 20,
                              credibility=3 if rec["pnl"] > 0 else -2)
        for cid in [k for k in c.commitments if k in c.book.closed]:
            c.commitments.pop(cid, None)
        return out

    @staticmethod
    def _settle_floor(c: Career, s, cid: str, rec: dict) -> None:
        """Tell the floor a case has come in: the shelf gets its date, and Tom's bet is
        settled. This is the world's job and not the floor's, because only the world may
        look at how a case ended, and only once it has."""
        from career import floor
        f = floor.state(c)
        f.setdefault("resolved_on", {})[cid] = c.clock.world_day
        r = f.get("rivals", {}).get(cid)
        if r and r.get("tom_right") is None and s.tranches:
            final = s.hidden.final_prices.get(s.tranches[0].id, 0.0)
            went_up = final > r["mark"]
            r["tom_right"] = (r["tom"] == "long") == went_up
            r["you_right"] = rec["pnl"] > 0
            r["settled"] = c.clock.world_day

    def advance(self, c: Career, days: int) -> list[str]:
        """Move the world forward by `days`, resolving whatever comes due on the way.

        Without this the game could not reach its own ending: resolutions land months of
        world time after you commit, and the only way to spend a day was to end one.
        """
        days = max(1, min(int(days), 365))
        summary: list[str] = []
        for _ in range(days):
            summary += roll_day(c, c.character.hours_per_day)
            summary += self.catch_up(c, 1)
        # Collapse the noise: what matters over a long jump is what resolved and what arrived.
        resolved = [x for x in summary if "resolved" in x]
        arrivals = sum(int(x.split()[0]) for x in summary
                       if x.split()[0].isdigit() and "new name" in x)
        out = resolved[:]
        if arrivals:
            out.append(f"{arrivals} new name{'s' if arrivals != 1 else ''} on the screen")
        if c.parked():
            out.append(f"{len(c.parked())} decision"
                       f"{'s' if len(c.parked()) != 1 else ''} still waiting for you")
        return out or [f"{days} quiet days"]

    # ---- the start of a campaign
    def open_campaign(self, c: Career) -> None:
        c.post("system", "Stern Capital", "You are on the desk",
               "You cover stressed and distressed credit. Nobody will tell you which names to "
               "work on.\n\n"
               "The day holds eight hours. Screening a name costs half an hour and doing the "
               "work on one costs about a day and a half spread across the six pieces: the "
               "filings, the capital structure, the industry, your own model, the comparables "
               "and the credit agreement. Then you write a memo and take it to the committee, "
               "and the committee decides how much size you get.\n\n"
               "Three things are worth knowing on your first morning. The committee approves "
               "size on your record and on how much of the work you actually did, so an "
               "unresearched name gets a small ticket. Lender groups admit accounts with a "
               "record, so the first few situations you will be watching from outside. And "
               "nothing moves while you are away from the desk: the world's news accrues, but "
               "no decision gets taken without you.\n\n"
               "First time on a credit desk? Type PRACTICE. Martin Ferrance will walk you "
               "through one name, Calderon Stores, a step at a time, on a separate save. "
               "Your campaign waits here exactly as it is.")
        for l in self.live(0):
            s = self.case(l.case_id)
            c.post("desk", "Trading desk", f"{s.name} — paper being shown",
                   f"{s.one_liner}\n\n{s.sector}. {s.stage}. As of {s.as_of}.", case_id=s.id)
