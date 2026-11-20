"""The career layer: who you are, what day it is, and what you know.

Three design rules, chosen deliberately and worth keeping:

1. **The world runs on the real calendar; your desk does not.** Days pass while you are
   away and news accrues, but nothing that needs *you* happens without you. Decisions that
   require a trader — joining a lender group, voting a plan, responding to an exchange —
   park and wait. You can lose time. You cannot lose a decision you were never offered.

2. **Reputation gates access, never correctness.** Standing, Street and Credibility decide
   what you can reach: whether the ad hoc group lets you in, whether a banker returns your
   call, how much size the investment committee will approve. No statistic ever makes your
   analysis right or wrong. That is judged on its merits, always.

3. **Time is the scarce resource.** A day holds a fixed number of hours and every piece of
   research costs some. You cannot read every credit agreement. Choosing what to work on
   is the job, and it is the part a six-case tutorial cannot teach.
"""
from __future__ import annotations

import json
from dataclasses import asdict, dataclass, field
from datetime import date, datetime, timedelta
from pathlib import Path
from typing import Any

SAVE_PATH = Path(__file__).resolve().parents[1] / "data" / "career.json"
SAVE_VERSION = 1


# --------------------------------------------------------------------------- character
# Covering one name properly — screening it, the six pieces of work, a memo and the
# committee — is a little over 200 XP. The thresholds are set so that a promotion takes
# roughly 15, 45, 100 and 200 names: a career, not an afternoon.
RANKS = [
    ("Analyst", 0, 40.0),
    ("Senior Analyst", 3_000, 90.0),
    ("Portfolio Manager", 9_000, 200.0),
    ("Senior PM", 20_000, 400.0),
    ("Partner", 40_000, 750.0),
]


@dataclass
class Character:
    name: str = "New analyst"
    xp: int = 0
    standing: int = 10        # with lender groups, counsel, restricted side
    street: int = 15          # sell-side relationships, who calls you first
    credibility: int = 20     # with your own investment committee
    hours_per_day: float = 8.0

    @property
    def rank_index(self) -> int:
        i = 0
        for n, (_, need, _) in enumerate(RANKS):
            if self.xp >= need:
                i = n
        return i

    @property
    def rank(self) -> str:
        return RANKS[self.rank_index][0]

    @property
    def capital(self) -> float:
        """Risk budget in $M. Rises with rank; credibility flexes it either way."""
        base = RANKS[self.rank_index][2]
        return round(base * (0.7 + 0.6 * self.credibility / 100), 1)

    @property
    def next_rank(self) -> tuple[str, int] | None:
        i = self.rank_index
        if i + 1 >= len(RANKS):
            return None
        return RANKS[i + 1][0], RANKS[i + 1][1]

    def progress(self) -> float:
        nxt = self.next_rank
        if not nxt:
            return 1.0
        prev = RANKS[self.rank_index][1]
        return max(0.0, min(1.0, (self.xp - prev) / max(1, nxt[1] - prev)))

    def award(self, xp: int = 0, standing: int = 0, street: int = 0, credibility: int = 0) -> list[str]:
        """Apply a change and report what moved, so the interface can tell the player."""
        notes = []
        before = self.rank
        if xp:
            self.xp = max(0, self.xp + xp)
            notes.append(f"{xp:+d} XP")
        for attr, delta, label in (("standing", standing, "Standing"), ("street", street, "Street"),
                                   ("credibility", credibility, "Credibility")):
            if delta:
                setattr(self, attr, max(0, min(100, getattr(self, attr) + delta)))
                notes.append(f"{label} {delta:+d}")
        if self.rank != before:
            notes.append(f"**Promoted to {self.rank}** — risk budget now ${self.capital:,.0f}M")
        return notes


# --------------------------------------------------------------------------- clock
@dataclass
class Clock:
    """World time. Advances with the real calendar, and on demand inside a session."""
    world_day: int = 0                      # days since the campaign began
    desk_day: int = 0                       # days you actually sat down and worked
    started_on: str = ""                    # real date the campaign began, ISO
    last_seen: str = ""                     # real date last played, ISO
    hours_left: float = 8.0

    def ensure_started(self, today: date) -> None:
        if not self.started_on:
            self.started_on = today.isoformat()
            self.last_seen = today.isoformat()

    def catch_up(self, today: date) -> int:
        """Advance the world by however many real days passed. Returns the number."""
        if not self.last_seen:
            self.last_seen = today.isoformat()
            return 0
        gap = (today - date.fromisoformat(self.last_seen)).days
        gap = max(0, min(gap, 30))          # a long absence is capped, not punished
        # `desk_day` is deliberately untouched. It counts days you sat down, and an
        # absence is the opposite of that. Everything that must not expire while you are
        # away counts in desk days, so this one omission is what makes that true.
        if gap:
            self.world_day += gap
            self.hours_left = 8.0
        self.last_seen = today.isoformat()
        return gap

    def advance(self, days: int, hours_per_day: float) -> None:
        self.world_day += days
        self.hours_left = hours_per_day

    @property
    def week_index(self) -> int:
        """Weeks since the campaign opened. Five working days to a week."""
        return self.world_day // 5

    def world_date(self, start: date = date(2027, 1, 11)) -> date:
        return start + timedelta(days=self.world_day)

    def label(self) -> str:
        d = self.world_date()
        return d.strftime("%A %d %B %Y")


# --------------------------------------------------------------------------- inbox
@dataclass
class Message:
    day: int
    kind: str                  # "news" | "desk" | "ic" | "group" | "decision" | "system"
    sender: str
    subject: str
    body: str
    case_id: str | None = None
    unread: bool = True
    parked: bool = False       # a decision waiting for you; never expires while parked


# --------------------------------------------------------------------------- knowledge
# What each piece of research unlocks. The step pages read this.
UNLOCKS = {
    "filings": "Statements, the add-back schedule and the cash flow build (Steps 1, 3a, 3b)",
    "capstruct": "The full capital structure, off balance sheet items and leverage (Step 3c)",
    "industry": "Industry and competitive context, and the management read (Step 2)",
    "model": "Your own forecast, base and downside (Step 4)",
    "comps": "Comparables, precedents and asset values (Step 5)",
    "docs": "The credit agreement: covenants, baskets, sacred rights (Step 6)",
    "group": "Restricted materials from the lender group",
}


@dataclass
class Knowledge:
    """What you have actually done the work on, per name."""
    unlocked: dict[str, list[str]] = field(default_factory=dict)

    def has(self, case_id: str, key: str) -> bool:
        return key in self.unlocked.get(case_id, [])

    def unlock(self, case_id: str, key: str) -> None:
        self.unlocked.setdefault(case_id, [])
        if key not in self.unlocked[case_id]:
            self.unlocked[case_id].append(key)

    def count(self, case_id: str) -> int:
        return len(self.unlocked.get(case_id, []))


# --------------------------------------------------------------------------- the save
@dataclass
class Career:
    version: int = SAVE_VERSION
    character: Character = field(default_factory=Character)
    clock: Clock = field(default_factory=Clock)
    knowledge: Knowledge = field(default_factory=Knowledge)
    inbox: list[Message] = field(default_factory=list)
    watchlist: list[str] = field(default_factory=list)
    covered: list[str] = field(default_factory=list)     # names you have been assigned or picked up
    ic_approved: dict[str, float] = field(default_factory=dict)   # case_id -> approved size $M
    book_data: dict[str, Any] = field(default_factory=dict)       # the book, serialised
    drills: dict[str, dict[str, Any]] = field(default_factory=dict)  # case -> drill -> result
    calls: dict[str, dict[str, Any]] = field(default_factory=dict)   # case -> the memo's calls
    # case -> comps you have thrown out of the set. A comp set is a judgement, not a
    # list, and the one the game hands you always contains at least one name that does
    # not belong in it.
    excluded: dict[str, list[str]] = field(default_factory=dict)
    verdicts: dict[str, dict[str, Any]] = field(default_factory=dict)  # case -> marked at resolution
    commitments: dict[str, int] = field(default_factory=dict)     # case_id -> world day it resolves
    # Decisions that arrived at you rather than being taken by you: a consent
    # solicitation, a tender, a plan vote. Keyed by offer key. See career/decisions.py.
    decisions: dict[str, Any] = field(default_factory=dict)
    week: "Week" = field(default_factory=lambda: __import__(
        "career.week", fromlist=["Week"]).Week())
    log: list[str] = field(default_factory=list)
    seed: int = 20270111

    # ---- the book
    @property
    def book(self):
        """The positions, loaded once and kept live for the session.

        Committing to a recommendation and then having the case resolve months later is
        not a decision taken while you are away — you already took it. So resolutions do
        fire on the clock, and only for cases you committed to yourself.
        """
        from analysis.portfolio import Book
        if getattr(self, "_book", None) is None:
            self._book = Book.from_dict(self.book_data) if self.book_data else Book()
        return self._book

    def flush_book(self) -> None:
        if getattr(self, "_book", None) is not None:
            self.book_data = self._book.to_dict()

    # ---- messages
    def post(self, kind: str, sender: str, subject: str, body: str,
             case_id: str | None = None, parked: bool = False) -> Message:
        m = Message(self.clock.world_day, kind, sender, subject, body, case_id, True, parked)
        self.inbox.append(m)
        return m

    def unread(self) -> list[Message]:
        return [m for m in self.inbox if m.unread]

    def parked(self) -> list[Message]:
        return [m for m in self.inbox if m.parked]

    def resolve_parked(self, msg: Message) -> None:
        msg.parked = False
        msg.unread = False

    # ---- persistence
    def to_dict(self) -> dict[str, Any]:
        self.flush_book()
        return {"version": self.version, "character": asdict(self.character),
                "clock": asdict(self.clock), "knowledge": asdict(self.knowledge),
                "inbox": [asdict(m) for m in self.inbox], "watchlist": self.watchlist,
                "covered": self.covered, "ic_approved": self.ic_approved,
                "log": self.log[-400:], "seed": self.seed,
                "book_data": self.book_data, "commitments": self.commitments,
                "drills": self.drills, "calls": self.calls,
                "excluded": self.excluded, "decisions": self.decisions,
                "verdicts": self.verdicts, "week": asdict(self.week)}

    @classmethod
    def from_dict(cls, d: dict[str, Any]) -> "Career":
        c = cls()
        c.version = d.get("version", 1)
        c.character = Character(**d.get("character", {}))
        c.clock = Clock(**d.get("clock", {}))
        c.knowledge = Knowledge(**d.get("knowledge", {}))
        c.inbox = [Message(**m) for m in d.get("inbox", [])]
        c.watchlist = list(d.get("watchlist", []))
        c.covered = list(d.get("covered", []))
        c.ic_approved = dict(d.get("ic_approved", {}))
        c.log = list(d.get("log", []))
        c.seed = d.get("seed", 20270111)
        c.book_data = dict(d.get("book_data", {}))
        c.commitments = {k: int(v) for k, v in d.get("commitments", {}).items()}
        c.drills = {k: dict(v) for k, v in d.get("drills", {}).items()}
        c.calls = {k: dict(v) for k, v in d.get("calls", {}).items()}
        c.excluded = {k: list(v) for k, v in d.get("excluded", {}).items()}
        c.decisions = {k: dict(v) for k, v in d.get("decisions", {}).items()}
        c.verdicts = {k: dict(v) for k, v in d.get("verdicts", {}).items()}
        from career.week import Week
        c.week = Week(**d.get("week", {})) if d.get("week") else Week(
            index=c.clock.week_index)
        return c

    def save(self, path: Path = SAVE_PATH) -> Path:
        path.parent.mkdir(parents=True, exist_ok=True)
        path.write_text(json.dumps(self.to_dict(), indent=1))
        return path

    @classmethod
    def archive(cls, path: Path = SAVE_PATH, stamp: str = "") -> Path | None:
        """Move the save aside under a datestamped name and return where it went.

        Starting again is a reasonable thing to want and deleting someone's record is
        not a reasonable way to give it to them. A mistyped reset should cost nothing
        but the rename, so the old campaign is kept and can be restored by renaming it
        back. Nothing in the game ever removes one of these.
        """
        if not path.exists():
            return None
        stamp = stamp or datetime.now().strftime("%Y%m%d-%H%M%S")
        dest = path.with_name(f"{path.stem}-{stamp}{path.suffix}")
        path.rename(dest)
        return dest

    @classmethod
    def archives(cls, path: Path = SAVE_PATH) -> list[Path]:
        """Every campaign set aside by a reset, newest first."""
        return sorted(path.parent.glob(f"{path.stem}-*{path.suffix}"), reverse=True)

    @classmethod
    def load(cls, path: Path = SAVE_PATH) -> "Career | None":
        if not path.exists():
            return None
        try:
            return cls.from_dict(json.loads(path.read_text()))
        except Exception:
            return None
