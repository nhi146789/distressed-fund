"""A thin HTTP layer over the engine, for the pixel front end.

This exists so the office can be drawn on a canvas instead of assembled out of Streamlit
widgets. It adds no behaviour: every decision is still taken by `career.actions.do`, every
number still comes out of `analysis` and `credit`, and the save file is the same one the
Streamlit app reads, so a career started in either is continued in the other.

Standard library only, deliberately. A prototype that needs `pip install` before it runs is
a prototype that does not get run.
"""
from __future__ import annotations

import json
import os
import sys
import threading
import time
from datetime import date
from http.server import SimpleHTTPRequestHandler, ThreadingHTTPServer
from pathlib import Path
from urllib.parse import parse_qs, urlparse

ROOT = Path(__file__).resolve().parent
sys.path.insert(0, str(ROOT.parent))

try:                                                             # noqa: E402
    from career.actions import call_management, ACTIONS, RESEARCH, do, offers, talk, watch_intro
    from career import floor
    from career.model import Career
    from career.world import World
    from situations.library import register
    from drills import ALL as DRILLS
    from drills.core import grade as xl_grade, path_for, workbook_for
    from career.judgement import CONFIDENCES, DIRECTIONS, SIDES, Calls, LME_KEYS, mark, review
    from web import terminal as TERM
    from career import guided, own_model
except ImportError as e:
    print(f"\n  The engine will not import: {e}\n"
          "\n  This almost always means the wrong Python. The engine needs numpy and"
          "\n  pandas, which live in the project's own .venv, not in the system Python."
          "\n  Start it with play.command, which activates that environment, or:"
          "\n"
          "\n      cd ~/Documents/DistressedFund"
          "\n      source .venv/bin/activate"
          "\n      python web/server.py"
          "\n\n  Nothing was started.\n", file=sys.stderr)
    raise SystemExit(1)

N_PROCEDURAL = 48
MD_NAME = "Ferrance"


def _no_model(field_: str) -> str:
    """What CALL says when asked to take a figure from a tab that is not there."""
    from drills import ALL
    from drills.handoff import drill_no
    key = own_model.SOURCES["ebitda" if field_ == "ebitda" else "ev_low"][1]
    what = "EBITDA" if field_ == "ebitda" else "range"
    usage = ("CALL EBITDA <figure>" if field_ == "ebitda"
             else "CALL EV <low> <high> <confidence>")
    return (f"No {what} of yours to take: hand in your {ALL[key].sheet} tab "
            f"(XL {drill_no(key)} SUBMIT), or type it: {usage}.")


def _open_in_excel(p: Path) -> None:
    """Bring the workbook up in Excel (or whatever opens .xlsx). Never under the tests."""
    if sys.platform != "darwin" or "PYTEST_CURRENT_TEST" in os.environ \
            or os.environ.get("DISTRESSED_NO_OPEN"):
        return
    import subprocess
    try:
        subprocess.Popen(["open", str(p)], stdout=subprocess.DEVNULL, stderr=subprocess.DEVNULL)
    except OSError:
        pass

# Where in the office each verb happens. The room is the action list, laid out in space:
# walking to the filing cabinet to read a credit agreement is the same decision as clicking
# a button, and the point of the prototype is to find out whether it feels different.
STATIONS = [
    {"key": "board",     "name": "Screen",        "sub": "what is being shown today",
     "x": 56,  "y": 118, "kind": "board",   "actions": []},
    {"key": "research",  "name": "Research",      "sub": "industry and comparables",
     "x": 150, "y": 118, "kind": "shelf",   "actions": ["industry", "comps"]},
    {"key": "legal",     "name": "Documents",     "sub": "credit agreements, counsel",
     "x": 214, "y": 118, "kind": "cabinet", "actions": ["docs", "call_counsel"]},
    {"key": "boardroom", "name": "Committee",     "sub": "they approve the size",
     "x": 286, "y": 118, "kind": "door",    "actions": ["ic"]},
    {"key": "group",     "name": "Group",         "sub": "restricted, if they have you",
     "x": 348, "y": 118, "kind": "door",    "actions": ["join_group", "hearing"]},
    {"key": "desk",      "name": "Your desk",     "sub": "filings, the model, the memo",
     "x": 56,  "y": 206, "kind": "desk",
     "actions": ["screen", "filings", "capstruct", "model", "memo"]},
    {"key": "phones",    "name": "Dealers",       "sub": "the street, and lender calls",
     "x": 310, "y": 206, "kind": "phones",  "actions": ["call_sellside", "call_in"]},
    {"key": "exit",      "name": "Go home",       "sub": "end the day",
     "x": 410, "y": 118, "kind": "exit",    "actions": []},
]
STATION_OF = {k: s["key"] for s in STATIONS for k in s["actions"]}

# The floor around you. Scenery, every one of them: nothing here decides anything, which
# is the rule the whole career layer is built on. They have desks because an analyst who
# is the only person on the floor with a monitor is not on a floor, they are in a room.
#
# `seat` is which way the desk faces — 'n' means the monitor is at the back of the desk
# and the person sits in front of it, facing you.
NPCS = [
    {"key": "marcus", "x": 146, "y": 172, "shirt": "#3f6cc0", "hair": "#2b1d14",
     "skin": "#a8744a", "name": "Marcus", "role": "trading"},
    {"key": "hana", "x": 228, "y": 172, "shirt": "#4c9e74", "hair": "#4a3a28",
     "skin": "#e6c3a0", "name": "Hana", "role": "legal"},
    {"key": "tom", "x": 146, "y": 236, "shirt": "#8a5fc0", "hair": "#1d1510",
     "skin": "#d8a579", "name": "Tom", "role": "analyst"},
    {"key": "ade", "x": 228, "y": 236, "shirt": "#c08a3f", "hair": "#9aa0ad",
     "skin": "#7a4e30", "name": "Ade", "role": "research"},
]

# The corner office, and the person in it. You do not interact with him yet; he is here
# because a floor without somebody who outranks everyone on it reads as a co-working
# space, and because the committee he chairs is already a door on this floor.
BOSS = {"key": "ferrance", "x": 412, "y": 182, "shirt": "#23242b", "hair": "#2a1f19", "skin": "#d6a384",
        "beard": "#54504c", "plate": "M. FERRANCE",
        "name": guided.MENTOR, "role": guided.MENTOR_ROLE}

# The other corner office: the co-head. He talks like everyone else on the floor
# (career.floor), and like the MD has no rapport to win.
COHEAD = {"key": "kamensky", "x": 452, "y": 182, "shirt": "#27324a", "hair": "#b4977a", "skin": "#ecc3a4",
          "bald": True, "plate": "KAMENSKY", "name": "Kamensky", "role": "co-head"}


# The intern perches on the corner of your desk in the two intern seasons. No desk of
# their own, which is accurate.
INTERN = {"key": "intern", "x": 98, "y": 214, "shirt": "#5a8fd0", "hair": "#1a1210",
          "skin": "#b9835a", "name": "Priya", "role": "intern"}


class Game:
    """One career, one world, loaded once and saved after anything that changes it."""

    def __init__(self) -> None:
        # The guided case swaps in its own career and world and puts these back on the
        # way out. The real campaign is never saved, renamed or archived while it is away.
        self.practice = False
        self.models_dir = None
        self._main = None
        self._boot()
        self._resume_practice()

    def _resume_practice(self) -> None:
        """Back in the guided case if the game stopped in it and it is not finished.

        The game is held in memory, so a restart of the server (and `--reload` restarts it
        on every code change) used to drop the player onto the desk mid-lesson. Leaving
        with PRACTICE EXIT (SKIP on Ferrance's card) clears the mark, so a skipped case
        stays skipped (Vinh, 12 December 2026).
        """
        try:
            c = guided.load_practice()
        except Exception:
            return              # an unreadable practice save is never replaced; the desk opens
        if c is not None and c.guide.get("active") and guided.current(c) is not None:
            self.enter_practice()

    def _boot(self) -> None:
        """Load the save, or start a campaign if there is none. Used by reset too."""
        self.world = World(n_proc=N_PROCEDURAL)
        register(self.world.case(l.case_id) for l in self.world.schedule())
        self.caught_up: list[str] = []
        self.last_marks: dict[str, list] = {}
        self.coach_tries: dict[tuple[str, str], dict[str, int]] = {}
        # One game per save. Taken before anything is read, so a second server stops here
        # with a message naming the first instead of booting and writing over it.
        from career import model as _model
        _model.acquire_lock(_model.SAVE_PATH)
        self.career = Career.load()
        today = date.today()
        if self.career is None:
            self.career = Career()
            self.career.clock.ensure_started(today)
            self.world.open_campaign(self.career)
        else:
            days = self.career.clock.catch_up(today)
            if days:
                self.caught_up = self.world.catch_up(self.career, days)
        # Mark the book to the cycle the campaign is actually in, before anything reads
        # a price. Derived from the week, so this is correct on a fresh campaign, on a
        # load, and after a catch-up.
        self.world.mark_book(self.career)
        self.career.save()
        live = self.world.live(self.career.clock.world_day)
        self.current = (self.career.covered[-1] if self.career.covered
                        else (live[0].case_id if live else None))

    def reset(self, confirmed: bool) -> dict:
        """Start again. The old campaign is archived, never deleted.

        Two steps on purpose. The first reports what is about to be lost, because the
        record is the whole point of a career layer and a single mistyped word should
        not end one. The second does it, and says where the old save went so it can be
        brought back by renaming it.
        """
        if not confirmed:
            return {"ok": False, "msg": "Type RESET CONFIRM to start again.",
                    "state": self.state()}
        if self.practice:
            # In practice RESET means the practice case, and only that. The branch is
            # here, ahead of everything below, because everything below archives the
            # real campaign and the real workbooks.
            return self.restart_practice()
        from datetime import datetime
        from drills.core import archive_models
        stamp = datetime.now().strftime("%Y%m%d-%H%M%S")
        dest = Career.archive(stamp=stamp)
        if dest:                    # a same-second reset counts up; the workbooks follow it
            stamp = dest.stem[len("career-"):]
        # The workbooks go with the save. Left in place, a model completed in the old
        # campaign still grades in the new one, which would make the reset cosmetic.
        books = archive_models(stamp)
        # The newest KEEP_ARCHIVES campaigns are kept; older ones go, with their workbooks.
        from drills.core import drop_model_archive
        # The folder the save was archived in, so a sandboxed game prunes only its own.
        gone = Career.prune(dest.with_name("career.json")) if dest else []
        for p in gone:
            drop_model_archive(p.stem[len("career-"):])
        self._boot()
        where = dest.name if dest else "nothing to archive"
        msg = (f"New campaign. The old one is kept as {where} — rename it to "
               f"career.json to bring it back.")
        if books:
            msg += (f" {books} graded workbook{'s' if books != 1 else ''} moved to "
                    f"models/archive-{stamp}.")
        if gone:
            msg += (f" {len(gone)} older campaign{'s' if len(gone) != 1 else ''} deleted; "
                    f"the last three are kept.")
        return {"ok": True, "archived": where, "workbooks": books,
                "deleted": [p.name for p in gone], "msg": msg, "state": self.state()}

    def new_game(self) -> dict:
        """The start screen's NEW GAME: out of the guided case if in it, then a reset.

        A new game is new everywhere, the guided case included. Left in place, the
        practice save would resume where the old game's analyst stopped (Vinh, 11 December
        2026). It is set aside like the campaign, its workbooks with it, last three kept.
        """
        if self.practice:
            self.exit_practice()
        out = self.reset(True)
        if out.get("ok"):
            self._set_practice_aside()
        return out

    def _set_practice_aside(self) -> None:
        from datetime import datetime
        from drills.core import archive_models, drop_model_archive
        stamp = datetime.now().strftime("%Y%m%d-%H%M%S")
        dest = Career.archive(guided.practice_path(), stamp)
        if not dest:
            return
        stamp = dest.stem[len("practice-"):]
        archive_models(stamp, base=guided.practice_models_dir())
        for p in Career.prune(guided.practice_path()):
            drop_model_archive(p.stem[len("practice-"):], base=guided.practice_models_dir())

    # ---- the guided case
    def enter_practice(self) -> dict:
        """Put the real campaign to one side, untouched, and open the practice one.

        Nothing is written to the real save on the way in or the way out: it was saved
        after the last thing that changed it, and it is held in memory exactly as it was.
        """
        if self.practice:
            return {"ok": False, "msg": "You are already in practice. GUIDE for the brief, "
                                        "PRACTICE EXIT to go back.", "state": self.state()}
        from career import model as _model
        _model.acquire_lock(guided.practice_path())
        world = guided.PracticeWorld(n_proc=N_PROCEDURAL)
        c = guided.load_practice()
        fresh = c is None
        if fresh:
            c = guided.new_practice(self.career.character.name)
        else:
            days = c.clock.catch_up(date.today())
            if days:
                world.catch_up(c, days)
            # The same analyst in both. A practice run left over from before a reset
            # would otherwise resume under the old campaign's name.
            c.character.name = self.career.character.name
        world.mark_book(c)
        guided.top_up(c)
        c.guide["active"] = True
        c.save()
        self._main = (self.world, self.career, self.current, self.caught_up)
        self.world, self.career, self.current = world, c, guided.CASE_ID
        self.caught_up, self.practice = [], True
        self.models_dir = guided.practice_models_dir()
        msg = (f"Practice. One name, Calderon Stores, with {guided.MENTOR} walking you "
               f"through it. Your campaign is set aside untouched." if fresh else
               "Back in practice, where you left it.")
        return {"ok": True, "msg": msg, "state": self.state()}

    def exit_practice(self) -> dict:
        if not self.practice:
            return {"ok": False, "msg": "You are not in practice. PRACTICE starts it.",
                    "state": self.state()}
        from career import model as _model
        self.career.guide["active"] = False         # left on purpose: a reload stays on the desk
        self.career.save()
        _model.release_lock(guided.practice_path())
        self.world, self.career, self.current, self.caught_up = self._main
        self._main, self.practice, self.models_dir = None, False, None
        return {"ok": True, "msg": "Back on the desk. Your campaign is as you left it.",
                "state": self.state()}

    def restart_practice(self) -> dict:
        """Calderon again from the top. The finished practice run is kept, renamed."""
        from datetime import datetime
        from drills.core import archive_models
        if not self.practice:
            return {"ok": False, "msg": "You are not in practice.", "state": self.state()}
        stamp = datetime.now().strftime("%Y%m%d-%H%M%S")
        dest = Career.archive(guided.practice_path(), stamp)
        archive_models(stamp, base=guided.practice_models_dir())
        c = guided.new_practice(self.career.character.name)
        self.world.mark_book(c)
        c.guide["active"] = True
        c.save()
        self.career, self.current, self.caught_up = c, guided.CASE_ID, []
        return {"ok": True, "practice": True,
                "msg": "Calderon again, from the top." + (
                    f" The last run is kept as {dest.name}." if dest else ""),
                "state": self.state()}

    def _guide_before(self):
        return guided.current(self.career) if self.practice else None

    def _guide_after(self, before) -> str:
        if not self.practice:
            return ""
        guided.top_up(self.career)
        return guided.advanced(before, self.career)

    def view(self, fn: str, case_id: str | None = None) -> dict:
        """Render a screen, and in practice note that it was read."""
        if case_id and case_id != self.current:
            self.select(case_id)
        before = self._guide_before()
        out = TERM.render(self, fn, self.current)
        if self.practice and not out.get("error") and not TERM.is_locked(out):
            if guided.note_seen(self.career, fn):
                self.career.save()
            said = self._guide_after(before)
            if said:
                out["guide_msg"] = said
                out = TERM.render(self, fn, self.current) | {"guide_msg": said}
        return out

    def toured(self, fn: str) -> dict:
        """In practice, he has been through this screen with you: it opens whole from now."""
        if self.practice and guided.note_toured(self.career, fn):
            self.career.save()
        return {"ok": True}

    # ---- views
    def state(self) -> dict:
        c, w = self.career, self.world
        ch = c.character
        nxt = ch.next_rank
        screen = []
        for l in w.live(c.clock.world_day):
            s = w.case(l.case_id)
            screen.append({
                "id": s.id, "name": s.name, "sector": s.sector, "stage": s.stage,
                # Marked, as every price must be: the board is the first place a price
                # is seen and it was the last still reading the case author's anchor.
                "px": round(min(sum(c.book.quote(s, t.id)) / 2 for t in s.tranches), 1),
                "done": sum(1 for k in RESEARCH if c.knowledge.has(s.id, k)),
                "approved": c.ic_approved.get(s.id),
                "authored": l.authored,
                "screened": c.knowledge.has(s.id, "screened")})
        screen.sort(key=lambda r: (-r["done"], r["px"]))
        if self.current not in {r["id"] for r in screen} and screen:
            self.current = screen[0]["id"]
        return {
            "name": ch.name,
            # Practice is only reached through the logon, so it has always followed it.
            "intro_seen": self.practice or ch.intro_seen,
            "scene_seen": self.practice or ch.scene_seen,
            "tour_seen": self.practice or ch.tour_seen,
            "terminal_seen": ch.terminal_seen or (self.practice and self._main is not None
                                                  and self._main[1].character.terminal_seen),
            # What covering one name properly costs in hours, for the intro to quote:
            # screening, the six pieces of work, the memo and the committee.
            "cover_hours": round(sum(a.hours for a in ACTIONS
                                     if a.key in ("screen", *RESEARCH, "memo", "ic")), 2),
            "day": c.clock.world_day, "date": c.clock.world_date().strftime("%a %d %b %Y"),
            "hours": round(c.clock.hours_left, 2), "hours_max": ch.hours_per_day,
            "rank": ch.rank, "xp": ch.xp,
            "next_rank": list(nxt) if nxt else None, "progress": round(ch.progress(), 3),
            "capital": ch.capital, "standing": ch.standing, "street": ch.street,
            "credibility": ch.credibility,
            "unread": len(c.unread()), "parked": len(c.parked()),
            "desk_day": c.clock.desk_day, "decision": self._decision_badge(),
            "caught_up": self.caught_up, "screen": screen, "current": self.current,
            "market": self._market(),
            "ticker": self.ticker(), "stations": STATIONS, "npcs": NPCS, "boss": BOSS, "cohead": COHEAD,
            "floor": floor.view(c), "room": floor.room(c),
            "intern": INTERN if floor.present(c, "intern") else None,
            "practice": self.practice,
            "guide": guided.strip(c) if self.practice else None,
        }

    def _market(self) -> dict | None:
        """The weather outside the window: the cycle as a word and a sky, nothing more."""
        m = getattr(self.career.book, "macro", None)
        if m is None:
            return None
        word, line, _ = m.weather
        return {"word": word, "line": line, "sky": m.sky}

    def ticker(self) -> list[str]:
        c, w = self.career, self.world
        out = []
        for m in reversed(c.inbox[-30:]):
            if m.kind in ("news", "desk"):
                out.append(f"{m.sender.upper()}  {m.subject}")
            if len(out) >= 8:
                break
        if not out:
            out = ["DESK   Paper is being shown. Screen a name to begin."]
        return out

    def case(self, case_id: str) -> dict:
        c, w = self.career, self.world
        s = w.case(case_id)
        offs = {o.action.key: o for o in offers(c, case_id, s.stage)}
        by_station: dict[str, list] = {st["key"]: [] for st in STATIONS}
        for a in ACTIONS:
            o = offs.get(a.key)
            if o is None:
                continue
            by_station[STATION_OF[a.key]].append({
                "key": a.key, "label": a.label, "hours": o.hours, "blurb": a.blurb,
                "available": o.available, "reason": o.reason})
        return {
            "id": s.id, "name": s.name, "sector": s.sector, "stage": s.stage,
            "one_liner": s.one_liner, "as_of": s.as_of,
            "done": [k for k in RESEARCH if c.knowledge.has(case_id, k)],
            "research": list(RESEARCH),
            "approved": c.ic_approved.get(case_id),
            "by_station": by_station}

    # ---- changes
    def act(self, case_id: str, key: str) -> dict:
        s = self.world.case(case_id)
        before = self._guide_before()
        if self.practice:
            r = guided.act(self.career, key)
        else:
            r = do(self.career, case_id, s.name, key, s.stage)
        if r.ok and key == "join_group":
            self.career.log.append(f"d{self.career.clock.world_day}: restricted on {case_id}")
        extra = ""
        if r.ok and key == "model":
            # Building the model is building it: the hours open FCST and your workbook's
            # Debt schedule tab, which starts from the EBITDA on your Three statement tab.
            extra = self._open_model_tab(s, "debt")
        said = self._guide_after(before)
        self.career.save()
        self.caught_up = []
        return {"ok": r.ok, "headline": r.headline,
                "detail": r.detail + (f"\n\n{extra}" if extra else "")
                + (f"\n\n{said}" if said else ""),
                "notes": r.notes, "approved": r.approved}

    def _open_model_tab(self, s, key: str) -> str:
        """Open (or first write) the workbook holding this drill's tab; say where it is."""
        from drills.handoff import drill_no
        d = DRILLS.get(key)
        if d is None or d.why_not(s):
            return ""
        p, fresh = workbook_for(d, s, self.models_dir)
        _open_in_excel(p)
        return (f"{'Written and opened' if fresh else 'Opened'} {p.name}: the "
                f"'{d.sheet}' tab is yours to build. XL {drill_no(key)} SUBMIT grades it.")

    # ---- the floor
    def conversation(self, who: str) -> dict:
        """Today's conversation with one person, before you answer. Costs nothing to hear."""
        if who not in floor.COLLEAGUES or not floor.present(self.career, who):
            return {"error": f"nobody called {who!r} on this floor today"}
        p, b = floor.COLLEAGUES[who], floor.beat(self.career, who)
        role = floor.view(self.career)[who]["role"]
        return {"who": who, "name": p.name, "role": role, "look": p.look,
                "talked": floor.talked_today(self.career, who),
                "minutes": round(floor.TALK_HOURS * 60),
                "lines": list(b.lines), "choices": [ch.text for ch in b.choices]}

    def management(self, case_id: str | None, picks: list) -> dict:
        try:
            picks = [int(p) for p in picks]
        except (TypeError, ValueError):
            picks = []
        r = call_management(self.career, case_id or self.current or "", picks)
        if r.ok:
            self.career.save()
        msg = r.headline if r.ok else f"{r.headline}. {r.detail}"
        if r.notes:
            msg += "   [" + "  ".join(r.notes) + "]"
        return {"ok": r.ok, "msg": msg, "state": self.state()}

    def talk(self, who: str, choice: int) -> dict:
        r = talk(self.career, who, choice)
        if r.ok:
            self.career.save()
        return {"ok": r.ok, "headline": r.headline, "reply": r.detail.split("\n"),
                "notes": r.notes}

    def advance(self, days: int) -> dict:
        before = self._guide_before()
        self.caught_up = self.world.advance(self.career, days)
        said = self._guide_after(before)
        if said:
            self.caught_up = self.caught_up + [said]
        self.career.save()
        return {"caught_up": self.caught_up, "days": days}

    def end_day(self) -> dict:
        from career.world import roll_day
        c = self.career
        notes = roll_day(c, c.character.hours_per_day)
        self.caught_up = notes + self.world.catch_up(c, 1)
        self._guide_after(None)
        c.save()
        return {"caught_up": self.caught_up}

    def work_late(self) -> dict:
        """Four more hours tonight. Two a week, and they are what burnout is made of."""
        c = self.career
        ok, msg = c.week.work_late(c.clock.world_day)
        if ok:
            from career.week import HOURS_PER_DAY
            c.clock.hours_left = round(min(HOURS_PER_DAY + 4.0, c.week.hours_left), 2)
            c.save()
        return {"ok": ok, "msg": msg, "state": self.state()}

    def _decision_badge(self) -> dict | None:
        """The most urgent decision waiting, for the status bar.

        A clock the player cannot see is not a deadline. This is the only place in the
        interface allowed to interrupt them about one, and it says the number that
        matters: working days, not calendar days.
        """
        from career import decisions as dec
        waiting = dec.live(self.career)
        if not waiting:
            return None
        o, p = min(waiting, key=lambda pair: dec.desk_days_left(
            self.career, pair[0], pair[1]))
        return {"case": o.case_id, "left": dec.desk_days_left(self.career, o, p),
                "fee": dec.tier_now(self.career, o, p).label}

    def decide(self, choice: str, key: str = "") -> dict:
        """Answer the decision in front of you. Costs no hours: deciding is not research.

        No case id is needed. A solicitation is addressed to you, not to a screen, and
        there is at most a handful open at once, so the oldest unanswered one is the one
        SIGN and DECLINE mean unless a key is given.
        """
        from career import decisions as dec
        c = self.career
        waiting = dec.live(c)
        if not waiting:
            return {"ok": False, "msg": "Nothing is waiting on you.",
                    "state": self.state()}
        if key:
            pick = next((pair for pair in waiting if pair[0].key == key), None)
            if pick is None:
                return {"ok": False, "msg": f"No open decision called {key}.",
                        "state": self.state()}
        else:
            pick = waiting[0]
        r = dec.answer(c, pick[0].key, choice)
        c.save()
        return {"ok": r.ok, "msg": r.headline + (" \u2014 " + r.detail.split("\n")[0]
                                                 if r.detail else ""),
                "headline": r.headline, "detail": r.detail, "notes": r.notes,
                "state": self.state()}

    def table(self, action: str, value: str = "") -> dict:
        """A move at the negotiating table. The engine is `career/table.py`; this only
        picks the open table and saves."""
        from career import decisions as dec
        from career import table as tb
        c = self.career
        key = next((o.key for o, p in dec.live(c) if tb.script_for(o.key)), None)
        if key is None:
            return {"ok": False, "msg": "No solicitation with a table is open.",
                    "state": self.state()}
        m = tb.move(c, key, action, value)
        c.save()
        msg = m.headline + (" \u2014 " + m.lines[-1] if m.lines else "")
        if m.notes:
            msg += "   [" + "  ".join(m.notes) + "]"
        return {"ok": m.ok, "msg": msg, "lines": m.lines, "state": self.state()}

    def exclude_comp(self, case_id: str, n: int) -> dict:
        """Throw a comparable out of the set, or put it back.

        The set a case hands you always contains at least one name that is not a fair
        comparison, and the note says so. Saying so and acting on it were two different
        things until now: the football field used every comp in the list whatever the
        note underneath it read.
        """
        c = self.career
        s = self.world.case(case_id)
        if not 1 <= n <= len(s.comps):
            return {"ok": False, "msg": f"There are {len(s.comps)} comparables. EX 1 to "
                                        f"EX {len(s.comps)}."}
        name = s.comps[n - 1].name
        out = list(c.excluded.get(case_id, []))
        if name in out:
            out.remove(name)
            msg = f"{name} is back in the set."
        else:
            out.append(name)
            msg = f"{name} is out of the set. The field is redrawn without it."
        if len(out) >= len(s.comps):
            return {"ok": False, "msg": "You cannot throw out every comparable. A field "
                                        "with nothing in it is not a view."}
        c.excluded[case_id] = out
        c.save()
        return {"ok": True, "msg": msg, "state": self.state()}

    def trade(self, case_id: str, tranche_id: str, side: str, size: float) -> dict:
        c = self.career
        approved = c.ic_approved.get(case_id)
        if not approved:
            return {"ok": False, "msg": "The committee has not approved a size in this "
                                        "name. Write a memo and take it to them."}
        exposure = c.book.case_exposure(case_id)
        s = self.world.case(case_id)
        px = c.book.fill_price(s, tranche_id, side, size)
        adding = size * (px / (1 if tranche_id == "EQUITY" else 100))
        if exposure + adding > approved * 1.02:
            return {"ok": False, "msg": f"That would take you to "
                    f"${exposure + adding:,.1f}M against ${approved:,.1f}M approved."}
        ok, msg = c.book.execute(case_id, tranche_id, side, size, day=c.clock.world_day)
        if ok:
            c.log.append(f"d{c.clock.world_day}: {case_id} {side} {size} {tranche_id}")
            c.save()
        return {"ok": ok, "msg": msg}

    def commit(self, case_id: str) -> dict:
        before = self._guide_before()
        out = self.world.commit(self.career, case_id)
        said = self._guide_after(before)
        if said:
            out["msg"] = out["msg"] + "  " + said
        self.career.save()
        return out

    def drill(self, case_id: str, key: str, action: str) -> dict:
        """Export a stub, or grade the workbook sitting in the models folder.

        A pass unlocks the research it stands in for, without charging the hours. You
        did that work \u2014 harder, and in the tool the job actually uses.
        """
        d = DRILLS.get(key)
        s = self.world.case(case_id)
        if d is None:
            return {"ok": False, "msg": f"No drill {key!r}."}
        if d.why_not(s):
            return {"ok": False, "msg": d.why_not(s)}
        path = path_for(s, d, self.models_dir)
        if action == "stat":
            # Polled by the page while a workbook is open, so a save can be checked.
            return {"ok": True, "mtime": path.stat().st_mtime if path.exists() else 0.0}
        if action == "export":
            # Never over your work: an existing workbook is opened, not rewritten. The
            # first XL on a name writes its whole model, a tab per step (`drills.model`).
            p, fresh = workbook_for(d, s, self.models_dir)
            _open_in_excel(p)
            where = "data/practice-models" if self.practice else "models"
            tab = f" Your tab is '{d.sheet}'." if p.name.endswith("_model.xlsx") else ""
            return {"ok": True, "mtime": p.stat().st_mtime,
                    "msg": (f"{'Written to' if fresh else 'Opened'} {where}/{s.id}/{p.name}."
                            f"{tab} Every save is checked; SUBMIT when you are done.")}
        if action == "check":
            # Coaching only: nothing recorded, no hours, no unlock.
            r = xl_grade(d, s, path)
            if r.error:
                return {"ok": False, "msg": r.error}
            line = self._coach(case_id, key, r)
            return {"ok": True, "pct": r.pct, "msg": (f"Check, not recorded: {r.pct}%. "
                    + (f"{MD_NAME}: {line}" if line else f"{MD_NAME}: nothing I would stop "
                       f"you on. SUBMIT when you are ready."))}
        before = self._guide_before()
        r = xl_grade(d, s, path)
        if r.error:
            return {"ok": False, "msg": r.error}
        line = self._coach(case_id, key, r)
        c = self.career
        prev = c.drills.get(case_id, {}).get(key, {})
        c.drills.setdefault(case_id, {})[key] = {
            "score": r.score, "total": r.total, "pct": r.pct, "passed": r.passed,
            "day": c.clock.world_day, "attempts": int(prev.get("attempts", 0)) + 1}
        notes = []
        if r.passed and not prev.get("passed"):
            if d.unlocks:
                c.knowledge.unlock(case_id, "screened")
                c.knowledge.unlock(case_id, d.unlocks)
            notes = c.character.award(xp=70, credibility=4)
            if case_id not in c.covered:
                c.covered.append(case_id)
            c.log.append(f"d{c.clock.world_day}: {case_id} passed the {key} drill")
        said = self._guide_after(before)
        if said:
            notes = list(notes) + [said]
        c.save()
        self.last_marks[case_id] = [
            {"label": m.label, "ok": m.ok, "weight": m.weight, "detail": m.detail,
             "teaches": m.teaches, "gate": m.gate} for m in r.marks]
        return {"ok": True, "passed": r.passed, "pct": r.pct, "notes": notes,
                "marks": [{"label": m.label, "ok": m.ok, "weight": m.weight,
                           "detail": m.detail, "teaches": m.teaches, "gate": m.gate}
                          for m in r.marks],
                "msg": (f"{r.pct}% \u2014 passed" if r.passed else f"{r.pct}% \u2014 not yet")
                       + (f"  {MD_NAME}: {line}" if line else "")}

    def _coach(self, case_id: str, key: str, r) -> str:
        """Her one note on this result, more specific each time the same check fails."""
        from drills.coach import coach
        tries = self.coach_tries.setdefault((case_id, key), {})
        line, ck, _tier = coach(key, r, tries)
        if ck:
            tries[ck] = tries.get(ck, 0) + 1
        return line

    def call(self, case_id: str, field: str, args: list[str]) -> dict:
        """Record one of the five calls. Nothing here is marked yet."""
        s = self.world.case(case_id)
        c = self.career
        calls = Calls.from_dict(c.calls.get(case_id))
        f = (field or "").lower()
        if c.book.committed.get(case_id) or case_id in c.book.closed:
            # The memo is what was written before the outcome; once you have committed
            # it is closed, or a call could be rewritten while the answer comes in.
            return {"ok": False, "msg": "You have committed on this name. The memo is closed."}
        try:
            if f == "fulcrum":
                a = (args[0] or "").upper()
                if a in ("NONE", "0"):
                    calls.fulcrum = "NONE"
                else:
                    i = int(a)
                    if not 1 <= i <= len(s.tranches):
                        return {"ok": False, "msg": f"Line 1 to {len(s.tranches)}, or NONE."}
                    calls.fulcrum = s.tranches[i - 1].id
            elif f == "ebitda":
                if args and args[0]:
                    calls.ebitda = float(args[0])
                else:
                    # No figure typed: the one on your own Three statement tab, as an
                    # analyst writes the exhibit's number into the memo.
                    mine = own_model.figures(c, s).get("ebitda")
                    if mine is None:
                        return {"ok": False, "msg": _no_model("ebitda")}
                    calls.ebitda = round(mine, 1)
            elif f == "ev":
                if len(args) >= 2:
                    lo, hi = float(args[0]), float(args[1])
                    conf_arg = args[2:]
                else:
                    # CALL EV, or CALL EV <confidence>: the range on your Valuation tab.
                    mine = own_model.figures(c, s)
                    if "ev_low" not in mine or "ev_high" not in mine:
                        return {"ok": False, "msg": _no_model("ev")}
                    lo, hi = round(mine["ev_low"]), round(mine["ev_high"])
                    conf_arg = args[:1]
                calls.ev_low, calls.ev_high = min(lo, hi), max(lo, hi)
                args = [lo, hi] + list(conf_arg)
                if len(args) > 2:
                    # The third argument is how sure you say you are. It is the whole
                    # input to CAL: a range without one cannot be scored for calibration,
                    # only for whether it happened to contain the answer.
                    conf = int(float(str(args[2]).rstrip("%")))
                    if conf not in CONFIDENCES:
                        return {"ok": False,
                                "msg": "Confidence is one of "
                                       + ", ".join(f"{c}" for c in CONFIDENCES) + "."}
                    calls.ev_conf = conf
            elif f == "lme":
                picks = [a.lower() for a in args]
                if picks and picks[0] in ("none", "-"):
                    calls.lme = []
                else:
                    bad = [a for a in picks if a not in LME_KEYS]
                    if bad:
                        return {"ok": False, "msg": f"Not a structure: {bad[0]}. "
                                                    f"One or more of {', '.join(LME_KEYS)}, "
                                                    f"or NONE."}
                    calls.lme = sorted(set(picks))
            elif f == "view":
                d = args[0].lower()
                if d not in DIRECTIONS:
                    return {"ok": False, "msg": "long, short, pair or pass."}
                calls.direction = d
                if len(args) > 1:
                    calls.conviction = max(1, min(5, int(args[1])))
            elif f in SIDES:
                # One leg of the trade: CALL LONG <line> <target>, or CALL LONG NONE.
                # The entry is the mark as the book quotes it now, recorded with the leg.
                a = (args[0] or "").upper()
                if a in ("NONE", "-"):
                    calls.set_leg(f, None)
                else:
                    i = int(a)
                    if not 1 <= i <= len(s.tranches):
                        return {"ok": False, "msg": f"Line 1 to {len(s.tranches)}, or NONE."}
                    if len(args) < 2:
                        return {"ok": False, "msg": f"CALL {f.upper()} <line> <target price>."}
                    tid = s.tranches[i - 1].id
                    bid, ask = c.book.quote(s, tid)
                    refused = calls.set_leg(f, tid, (bid + ask) / 2, float(args[1]))
                    if refused:
                        return {"ok": False, "msg": refused}
            else:
                return {"ok": False, "msg": "FULCRUM, EBITDA, EV, LME, VIEW, LONG or SHORT."}
        except (ValueError, IndexError):
            return {"ok": False, "msg": "Could not read that. See MEMO for the form."}
        before = self._guide_before()
        calls.day = c.clock.world_day
        c.calls[case_id] = calls.to_dict()
        if self.practice:
            guided.note_call(c, f)
        said = self._guide_after(before)
        c.save()
        left = calls.missing()
        # In practice the committee's read of this call comes back at once, from
        # `judgement.review` via the guide. On the desk you find out at the committee.
        heard, verdict = guided.call_feedback(c, f) if self.practice else ("", None)
        return {"ok": True, "feedback": heard, "feedback_ok": verdict,
                "msg": f"{f.upper()} noted." +
                (f" Still to call: {', '.join(left)}." if left else
                 " The memo is complete \u2014 take it to the committee.")
                + (f"  {said}" if said else "")}

    def select(self, case_id: str) -> None:
        self.current = case_id

    def stations_in_order(self):
        return STATIONS

    def intro(self, part: str = "intro") -> dict:
        """A part of the first morning was watched or skipped. Recorded on the real
        campaign only: practice never writes it, and the browser marks the terminal tour
        before the logon that may open practice."""
        if not self.practice:
            r = watch_intro(self.career, part)
            if r.ok:
                self.career.save()
        return self.state()

    def login(self, name: str, start: str | None = None) -> dict:
        """Sign on. A first log-on chooses where to begin: the guided case or the desk.

        `start="guided"` goes through `enter_practice`, the same door `PRACTICE` uses, after
        the name is on the real campaign, so the practice save carries it too. Nothing new
        happens to the real campaign: it is named, saved, and set aside in memory.
        """
        name = (name or "").strip()[:28] or "New analyst"
        self.career.character.name = name
        self.career.save()
        if (start or "").lower() == "guided" and not self.practice:
            self.enter_practice()
        return self.state()


# Built at import. If anything in here throws, the process dies before it binds a port and
# the browser says only "cannot connect", so say what actually went wrong, loudly.
try:
    GAME = Game()
except Exception as _e:
    from career.model import SaveLocked, UnreadableSave
    if isinstance(_e, (SaveLocked, UnreadableSave)):
        # Not a crash: the game is protecting the save. Say so plainly and stop.
        print(f"\n  The office did not open.\n\n  {_e}\n", file=sys.stderr)
        raise SystemExit(1)
    import traceback
    print("\n  The office could not open. The engine raised:\n", file=sys.stderr)
    traceback.print_exc()
    print("\n  Nothing was started. If this mentions numpy or pandas, the launcher is"
          "\n  using the wrong Python: run play.command rather than the file"
          "\n  directly, so it uses the project's own .venv.\n", file=sys.stderr)
    raise SystemExit(1)


class Handler(SimpleHTTPRequestHandler):
    def __init__(self, *a, **kw):
        super().__init__(*a, directory=str(ROOT), **kw)

    def log_message(self, *a):           # the console is for errors, not every GET
        pass

    def end_headers(self):
        """Never let the browser cache anything this server serves.

        This cost an evening. `--reload` restarts the server when a source file changes,
        so the Python side is always current — but `index.html` is a static file served
        with default headers, and Safari happily kept serving yesterday's copy from disk
        cache. The result is the worst kind of confusing: the station layout updates
        (that comes from the server) while the drawing does not (that comes from the
        cached page), so the office looks half-changed and nothing in the console says
        why. A development server has no business caching at all.
        """
        self.send_header("Cache-Control", "no-store, no-cache, must-revalidate, max-age=0")
        self.send_header("Pragma", "no-cache")
        self.send_header("Expires", "0")
        super().end_headers()

    def _json(self, payload, code=200) -> None:
        body = json.dumps(payload).encode()
        self.send_response(code)
        self.send_header("Content-Type", "application/json")
        self.send_header("Content-Length", str(len(body)))
        self.end_headers()
        self.wfile.write(body)

    def do_GET(self):
        u = urlparse(self.path)
        q = parse_qs(u.query)
        try:
            if u.path == "/api/state":
                return self._json(GAME.state())
            if u.path == "/api/term":
                fn = q.get("fn", ["SCRN"])[0]
                cid = q.get("id", [GAME.current])[0] or GAME.current
                out = GAME.view(fn, cid)
                out["fn"] = fn.upper()
                out["fkeys"] = TERM.fkeys(GAME)
                out["current"] = GAME.current
                out["name"] = GAME.career.character.name
                out["tickers"] = [r["id"] for r in GAME.state()["screen"]]
                return self._json(out)
            if u.path == "/api/table":
                return self._json(GAME.table(data.get("action", ""), data.get("value", "")))
            if u.path == "/api/talk":
                return self._json(GAME.conversation(q.get("who", [""])[0]))
            if u.path == "/api/case":
                cid = q.get("id", [GAME.current])[0]
                if not cid:
                    return self._json({"error": "no names on the screen yet"}, 404)
                return self._json(GAME.case(cid))
        except Exception as e:                      # a prototype should say what broke
            return self._json({"error": f"{type(e).__name__}: {e}"}, 500)
        if u.path == "/":
            self.path = "/index.html"
        return super().do_GET()

    def do_POST(self):
        u = urlparse(self.path)
        n = int(self.headers.get("Content-Length", 0))
        data = json.loads(self.rfile.read(n) or b"{}")
        try:
            if u.path == "/api/do":
                out = GAME.act(data["id"], data["key"])
                out["state"] = GAME.state()
                return self._json(out)
            if u.path == "/api/endday":
                out = GAME.end_day()
                out["state"] = GAME.state()
                return self._json(out)
            if u.path == "/api/advance":
                out = GAME.advance(int(data.get("days", 1)))
                out["state"] = GAME.state()
                return self._json(out)
            if u.path == "/api/call":
                out = GAME.call(data["id"], data["field"], data.get("args", []))
                out["state"] = GAME.state()
                return self._json(out)
            if u.path == "/api/drill":
                out = GAME.drill(data["id"], data["key"], data.get("action", "grade"))
                out["state"] = GAME.state()
                return self._json(out)
            if u.path == "/api/trade":
                out = GAME.trade(data["id"], data["tranche_id"], data["side"],
                                 float(data["size"]))
                out["state"] = GAME.state()
                return self._json(out)
            if u.path == "/api/commit":
                out = GAME.commit(data["id"])
                out["state"] = GAME.state()
                return self._json(out)
            if u.path == "/api/decide":
                return self._json(GAME.decide(data.get("choice", ""),
                                              data.get("key", "")))
            if u.path == "/api/table":
                return self._json(GAME.table(data.get("action", ""), data.get("value", "")))
            if u.path == "/api/talk":
                out = GAME.talk(data.get("who", ""), int(data.get("choice", -1)))
                out["state"] = GAME.state()
                return self._json(out)
            if u.path == "/api/excomp":
                return self._json(GAME.exclude_comp(data["id"], int(data["n"])))
            if u.path == "/api/mgmt":
                return self._json(GAME.management(data.get("id"), data.get("picks") or []))
            if u.path == "/api/late":
                return self._json(GAME.work_late())
            if u.path == "/api/practice":
                a = (data.get("action") or "enter").lower()
                if a == "exit":
                    return self._json(GAME.exit_practice())
                if a == "restart":
                    return self._json(GAME.restart_practice())
                if a == "toured":
                    return self._json(GAME.toured(data.get("fn", "")))
                return self._json(GAME.enter_practice())
            if u.path == "/api/newgame":
                return self._json(GAME.new_game())
            if u.path == "/api/reset":
                return self._json(GAME.reset(bool(data.get("confirmed"))))
            if u.path == "/api/intro":
                return self._json(GAME.intro(data.get("part") or "intro"))
            if u.path == "/api/login":
                return self._json(GAME.login(data.get("name", ""), data.get("start")))
            if u.path == "/api/select":
                GAME.select(data["id"])
                return self._json(GAME.state())
        except Exception as e:
            return self._json({"error": f"{type(e).__name__}: {e}"}, 500)
        return self._json({"error": "unknown endpoint"}, 404)


def _watch_and_restart(poll: float = 1.0) -> None:
    """Restart the process when a source file changes.

    Python reads a module once, so an edit to the engine or to a terminal screen does
    nothing until the server starts again. Doing that by hand for every change is the
    kind of friction that stops you making small changes at all.
    """
    watched = {}
    # `drills` belongs here as much as any of the others: it builds the workbook the
    # player is handed and grades the one they build back. Leaving it out meant a
    # corrected stub sat on disk while the running server went on exporting the old one,
    # which looks exactly like the fix not working.
    roots = [ROOT, ROOT.parent / "career", ROOT.parent / "situations",
             ROOT.parent / "analysis", ROOT.parent / "credit",
             ROOT.parent / "drills"]

    def stamps():
        out = {}
        for r in roots:
            if not r.is_dir():
                continue
            for f in r.rglob("*.py"):
                if "__pycache__" in f.parts:
                    continue
                try:
                    out[f] = f.stat().st_mtime
                except OSError:
                    pass
        return out

    watched = stamps()
    while True:
        time.sleep(poll)
        now = stamps()
        changed = [f for f, m in now.items() if watched.get(f) != m]
        if changed:
            names = ", ".join(sorted(f.name for f in changed)[:3])
            print(f"\n  {names} changed \u2014 restarting. Refresh the browser.\n", flush=True)
            time.sleep(0.4)                      # let an in-flight request finish
            os.execv(sys.executable, [sys.executable, *sys.argv])


def main(port: int = 8777, reload: bool = False) -> None:
    srv = ThreadingHTTPServer(("127.0.0.1", port), Handler)
    from career import model as _model
    _model.record_port(port, _model.SAVE_PATH)
    if reload:
        threading.Thread(target=_watch_and_restart, daemon=True).start()
    print(f"The office is open at http://localhost:{port}  (Control-C to close)"
          + ("\n  Watching for changes: edit a file and just refresh the browser." if reload else ""))
    try:
        srv.serve_forever()
    except KeyboardInterrupt:
        print("\nClosed.")


if __name__ == "__main__":
    args = [a for a in sys.argv[1:] if not a.startswith("-")]
    main(int(args[0]) if args else 8777, reload="--reload" in sys.argv)
