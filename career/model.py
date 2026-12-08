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

import atexit
import json
import os
import time
from dataclasses import asdict, dataclass, field
from datetime import date, datetime, timedelta
from pathlib import Path
from typing import Any

SAVE_PATH = Path(__file__).resolve().parents[1] / "data" / "career.json"
KEEP_ARCHIVES = 3          # finished campaigns kept after a new game; older ones go

# How long to wait before reading a save a second time. A read can land while another
# process is writing (the server restarts itself on every source change), and the second
# look is what tells a torn read apart from a file that is genuinely broken.
LOAD_RETRY_SECONDS = 0.25


class SaveLocked(RuntimeError):
    """Another game, still running, holds this save.

    Two servers ran against one save for a day, each restarting on every source change
    and saving on boot; whichever acted last wrote its own memory over the other's
    progress. One game per save is now enforced rather than hoped for.
    """


def lock_path(path: Path | None = None) -> Path:
    """`career.lock` beside the save it guards. Resolved at call time, so a redirected
    save — the test sandbox, a disposable copy — is guarded by its own lock."""
    path = path or SAVE_PATH
    return path.with_name(path.stem + ".lock")


def _alive(pid: int) -> bool:
    if pid <= 0:
        return False
    try:
        os.kill(pid, 0)
        return True
    except ProcessLookupError:
        return False
    except PermissionError:
        return True
    except OSError:
        return False


def _lock_record(path: Path | None = None) -> dict | None:
    try:
        return json.loads(lock_path(path).read_text())
    except (OSError, ValueError):
        return None


def _other_holder(path: Path | None = None) -> dict | None:
    """The lock record if a different, still-running process holds it; None otherwise.

    A record whose process has gone is stale: a crash must never lock the player out.
    """
    rec = _lock_record(path)
    if not rec:
        return None
    pid = int(rec.get("pid") or 0)
    if pid == os.getpid() or not _alive(pid):
        return None
    return rec


def _locked_message(rec: dict, path: Path | None = None) -> str:
    where = f"http://localhost:{rec['port']}" if rec.get("port") else "a server still starting"
    return (f"The game is already running on this save (process {rec.get('pid')}, at "
            f"{where}, started {rec.get('started', '?')}). Use that one, or close it first: "
            f"two games on one save overwrite each other's progress. If nothing is "
            f"running, delete {lock_path(path)}.")


_RELEASE_REGISTERED: set[str] = set()


def acquire_lock(path: Path | None = None) -> None:
    """Hold the save for this process, or raise `SaveLocked` naming the game that does.

    The auto-reload restarts by exec in the same process, so taking it again is allowed,
    and the port already recorded is kept.
    """
    path = path or SAVE_PATH
    rec = _other_holder(path)
    if rec:
        raise SaveLocked(_locked_message(rec, path))
    mine = _lock_record(path) or {}
    keep_port = mine.get("port") if int(mine.get("pid") or 0) == os.getpid() else None
    lp = lock_path(path)
    lp.parent.mkdir(parents=True, exist_ok=True)
    tmp = lp.with_name(lp.name + ".tmp")
    tmp.write_text(json.dumps({"pid": os.getpid(), "port": keep_port,
                               "started": datetime.now().strftime("%d %b %H:%M")}))
    os.replace(tmp, lp)
    if str(lp) not in _RELEASE_REGISTERED:
        _RELEASE_REGISTERED.add(str(lp))
        atexit.register(release_lock, path)


def record_port(port: int, path: Path | None = None) -> None:
    """Once the server has bound its port, say where it is, so a second one can say so."""
    rec = _lock_record(path)
    if rec and int(rec.get("pid") or 0) == os.getpid():
        rec["port"] = port
        lp = lock_path(path)
        tmp = lp.with_name(lp.name + ".tmp")
        tmp.write_text(json.dumps(rec))
        os.replace(tmp, lp)


def release_lock(path: Path | None = None) -> None:
    """Give the save up on exit. Only ever our own lock."""
    rec = _lock_record(path)
    if rec and int(rec.get("pid") or 0) == os.getpid():
        try:
            lock_path(path).unlink()
        except OSError:
            pass


class UnreadableSave(RuntimeError):
    """A save exists and cannot be read. Never answered by starting a new campaign.

    `load` once returned None here, the same answer as "there is no save", and the server
    took that as licence to write a fresh campaign over the file it had failed to read.
    That is how a campaign was lost on 21 Nov 2026. Now the file is left exactly as it was,
    a copy is set aside beside it, and the game refuses to start until a person looks.
    """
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
    # The first morning: the intro, the interview-to-lift cutscene, Ferrance's walk round the
    # floor, and her tour of the terminal, each watched or skipped. Presentation only: they open nothing and close
    # nothing, so they are not among the three stats.
    intro_seen: bool = False
    scene_seen: bool = False
    tour_seen: bool = False
    terminal_seen: bool = False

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
    # The people on the floor: rapport with each colleague, and who you have already
    # spoken to today. See career/floor.py. Access only, like the three stats.
    floor: dict[str, Any] = field(default_factory=dict)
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
                "verdicts": self.verdicts, "week": asdict(self.week),
                "floor": self.floor}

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
        c.floor = {k: (dict(v) if isinstance(v, dict) else v)
                   for k, v in d.get("floor", {}).items()}
        from career.week import Week
        c.week = Week(**d.get("week", {})) if d.get("week") else Week(
            index=c.clock.week_index)
        return c

    def save(self, path: Path = SAVE_PATH) -> Path:
        """Written beside the save and swapped into place in one step.

        `write_text` empties the file before it fills it, so anything reading in between
        saw half a campaign. `os.replace` is atomic on one filesystem: a reader sees the
        old save or the new one, never a torn one.
        """
        rec = _other_holder(path)
        if rec:
            raise SaveLocked(_locked_message(rec, path))
        path.parent.mkdir(parents=True, exist_ok=True)
        tmp = path.with_name(path.name + ".tmp")
        tmp.write_text(json.dumps(self.to_dict(), indent=1))
        os.replace(tmp, path)
        return path

    @classmethod
    def archive(cls, path: Path = SAVE_PATH, stamp: str = "") -> Path | None:
        """Move the save aside under a datestamped name and return where it went.

        Starting again is a reasonable thing to want and deleting someone's record is
        not a reasonable way to give it to them. A mistyped reset should cost nothing
        but the rename, so the old campaign is kept and can be restored by renaming it
        back. Only `prune` removes one, and only beyond the newest KEEP_ARCHIVES.
        """
        if not path.exists():
            return None
        stamp = stamp or datetime.now().strftime("%Y%m%d-%H%M%S")
        dest = path.with_name(f"{path.stem}-{stamp}{path.suffix}")
        # Two resets in one second share a stamp, and `rename` replaces what is at the
        # destination without asking: the first archive would be lost. Count up instead.
        n = 1
        while dest.exists():
            n += 1
            dest = path.with_name(f"{path.stem}-{stamp}-{n}{path.suffix}")
        path.rename(dest)
        return dest

    @staticmethod
    def _archive_order(p: Path) -> tuple:
        """Newest-first sort key for an archive name: the stamp, then the same-second count."""
        import re
        m = re.search(r"-(\d{8}-\d{6})(?:-(\d+))?$", p.stem)
        return (m.group(1), int(m.group(2) or 1)) if m else (p.stem, 0)

    @classmethod
    def prune(cls, path: Path = SAVE_PATH, keep: int | None = None) -> list[Path]:
        """Delete the campaigns a reset set aside, beyond the newest `keep`; return them.

        Vinh asked (3 December 2026) for the last three games to be kept and older ones
        removed. Only the names `archive` writes (career-YYYYMMDD-HHMMSS[-N].json) are
        candidates: a copy set aside by hand under any other name is never touched.
        """
        import re
        keep = KEEP_ARCHIVES if keep is None else keep
        pat = re.compile(rf"^{re.escape(path.stem)}-\d{{8}}-\d{{6}}(-\d+)?{re.escape(path.suffix)}$")
        stamped = sorted((p for p in path.parent.glob(f"{path.stem}-*{path.suffix}")
                          if pat.match(p.name)), key=cls._archive_order, reverse=True)
        gone = stamped[keep:]
        for p in gone:
            p.unlink()
        return gone

    @classmethod
    def archives(cls, path: Path = SAVE_PATH) -> list[Path]:
        """Every campaign set aside by a reset, newest first."""
        return sorted(path.parent.glob(f"{path.stem}-*{path.suffix}"),
                      key=cls._archive_order, reverse=True)

    @classmethod
    def load(cls, path: Path = SAVE_PATH) -> "Career | None":
        """The campaign on disk, None if there is none, and an error if it cannot be read.

        None means only that no save exists. A save that exists and fails to load is
        read once more after a moment, in case the first read landed mid-write, and if it
        still fails a copy is set aside and `UnreadableSave` is raised. Nothing here or in
        the caller may answer that by writing a new campaign over it.
        """
        if not path.exists():
            return None
        last: Exception | None = None
        for attempt in range(3):
            try:
                return cls.from_dict(json.loads(path.read_text()))
            except Exception as e:                    # noqa: BLE001 - reported, not swallowed
                last = e
                time.sleep(LOAD_RETRY_SECONDS)
        stamp = datetime.now().strftime("%Y%m%d-%H%M%S")
        kept = path.with_name(f"{path.stem}-unreadable-{stamp}{path.suffix}")
        try:
            kept.write_bytes(path.read_bytes())
        except OSError:
            kept = path
        raise UnreadableSave(
            f"{path} exists but could not be read ({type(last).__name__}: {last}). It has "
            f"not been changed; a copy is at {kept.name}. Nothing will be overwritten "
            f"until this is looked at.") from last
