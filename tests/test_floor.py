"""The floor: colleagues who talk, rapport that opens doors, and nothing that decides.

The rules under test are the career layer's own, applied to people:

* talking costs the day's hours and the week's, once per colleague per day;
* rapport moves with what you say, stays between 0 and 3, and survives a save;
* rapport buys time on one piece of work and nothing else;
* no line anyone on the floor says carries a case's resolution, on any of the 54 names;
* every price a colleague quotes is the mark, at a non-zero cycle too.
"""
from __future__ import annotations

import inspect
import re

import pytest

from career import floor
from career.actions import do, offers, talk
from career.model import Career
from situations.library import get_case


def _with_news(case_id: str, upto: int | None = None) -> Career:
    """A career whose tape carries a case's news, in order, as the world posts it."""
    c = Career()
    s = get_case(case_id)
    for item in s.news[:upto]:
        c.post("news", item.source, f"{s.name}: {item.headline}", item.body, case_id=s.id)
    return c


# ----------------------------------------------------------------------------- the day
def test_a_conversation_costs_a_quarter_hour_of_the_day_and_the_week():
    c = Career()
    h, w = c.clock.hours_left, c.week.hours_used
    r = talk(c, "hana", 0)
    assert r.ok
    assert c.clock.hours_left == pytest.approx(h - floor.TALK_HOURS)
    assert c.week.hours_used == pytest.approx(w + floor.TALK_HOURS)


def test_once_a_day_each_and_the_hours_gate_holds():
    c = Career()
    assert talk(c, "tom", 2).ok
    again = talk(c, "tom", 0)
    assert not again.ok and again.headline == "Already spoke today"
    assert talk(c, "ade", 1).ok                       # someone else is fine
    c.clock.world_day += 1
    assert talk(c, "tom", 0).ok                       # tomorrow is fine

    c2 = Career()
    c2.clock.hours_left = floor.TALK_HOURS - 0.01
    r = talk(c2, "marcus", 0)
    assert not r.ok and "hours" in r.headline.lower()
    assert c2.floor.get("talked", {}).get("marcus") is None


def test_nobody_and_no_answer_are_refused_without_cost():
    c = Career()
    h = c.clock.hours_left
    assert not talk(c, "the_cleaner", 0).ok
    assert not talk(c, "hana", 7).ok
    assert c.clock.hours_left == h


# ----------------------------------------------------------------------------- rapport
def test_rapport_moves_with_the_answer_is_clamped_and_survives_a_save():
    c = Career()
    assert floor.rapport(c, "marcus") == floor.RAPPORT_START
    for day in range(6):                              # six good mornings in a row
        c.clock.world_day = day
        talk(c, "marcus", 0)
    assert floor.rapport(c, "marcus") == floor.RAPPORT_MAX
    for day in range(6, 12):                          # then six brush-offs
        c.clock.world_day = day
        talk(c, "marcus", 2)
    assert floor.rapport(c, "marcus") == 0

    c.clock.world_day = 20
    talk(c, "hana", 0)
    back = Career.from_dict(c.to_dict())
    assert floor.rapport(back, "hana") == floor.RAPPORT_START + 1
    assert floor.rapport(back, "marcus") == 0
    assert floor.talked_today(back, "hana")


def test_the_mds_have_no_rapport_and_talking_to_them_moves_nothing():
    for who in ("ferrance", "kamensky"):
        c = Career()
        before = dict(floor.state(c)["rapport"])
        assert talk(c, who, 0).ok
        assert floor.state(c)["rapport"] == before
        assert who not in before


def test_the_co_head_is_on_the_floor_and_seated():
    """Kamensky is a colleague the room draws and the office has a chair for."""
    from pathlib import Path
    from web.server import COHEAD
    c = Career()
    v = floor.view(c)
    assert v["kamensky"]["look"]["style"] == "bald" and v["kamensky"]["present"]
    assert COHEAD["key"] == "kamensky"
    iso = (Path(__file__).resolve().parent.parent / "web" / "iso.js").read_text()
    assert "kamensky: [" in iso and "S.cohead" in iso


def test_rapport_buys_time_on_one_piece_of_work_and_nothing_else():
    c = Career()
    do(c, "CALD", "Calderon Stores", "screen")
    do(c, "CALD", "Calderon Stores", "capstruct")
    base = {o.action.key: o.hours for o in offers(c, "CALD", "Early stress")}
    floor.state(c)["rapport"]["hana"] = floor.RAPPORT_MAX
    helped = {o.action.key: o.hours for o in offers(c, "CALD", "Early stress")}
    saved = floor.HELPS["hana"][1]
    assert helped["docs"] == pytest.approx(base["docs"] - saved)
    assert {k: v for k, v in helped.items() if k != "docs"} == \
           {k: v for k, v in base.items() if k != "docs"}

    h = c.clock.hours_left
    r = do(c, "CALD", "Calderon Stores", "docs")
    assert r.ok
    assert c.clock.hours_left == pytest.approx(h - (base["docs"] - saved))

    # The same agreement, read in less time: what it unlocks is identical.
    plain = Career()
    for k in ("screen", "capstruct", "docs"):
        do(plain, "CALD", "Calderon Stores", k)
    assert plain.knowledge.unlocked == c.knowledge.unlocked
    assert plain.character.standing == c.character.standing
    assert plain.character.credibility == c.character.credibility


def test_short_of_full_rapport_nothing_changes():
    c = Career()
    for who in floor.MATES:
        floor.state(c)["rapport"][who] = floor.RAPPORT_MAX - 1
    from career.actions import ACTIONS
    for a in ACTIONS:
        assert floor.hours(c, a.key, a.hours) == a.hours


def test_the_floor_never_reaches_an_answer():
    """Reputation gates access, not correctness. The floor is reputation with a face."""
    src = inspect.getsource(floor)
    for forbidden in ("final_prices", "recovery", "waterfall", "ev_at_resolution", "fulcrum",
                      ".hidden", ".narrative", ".lesson", ".signal", ".impact"):
        assert forbidden not in src, f"the floor must not read {forbidden}"


# ----------------------------------------------------------------------------- no leaks
def _norm(t):
    return re.sub(r"[^a-z0-9 ]+", " ", t.lower()).split()


def _shingles(t, n=6):
    w = _norm(t)
    return {" ".join(w[i:i + n]) for i in range(max(0, len(w) - n + 1))}


def _everything_said(c) -> str:
    out = []
    for who in floor.COLLEAGUES:
        b = floor.beat(c, who)
        out += list(b.lines)
        for ch in b.choices:
            out.append(ch.text)
            out += list(ch.reply)
    v = floor.view(c)
    for k in v.values():
        out += k["chatter"] + [k["temper"], k["helps"]]
    return "\n".join(out)


@pytest.fixture(scope="module")
def all_cases():
    from career.world import World
    from situations.library import register
    w = World(n_proc=48)
    register(w.case(l.case_id) for l in w.schedule())
    ids = [l.case_id for l in w.schedule()]
    assert len(ids) == 54
    return ids


def test_nobody_on_the_floor_says_how_a_case_ends(all_cases):
    for cid in all_cases:
        s = get_case(cid)
        h = s.hidden
        public = set().union(*(_shingles(f"{n.headline} {n.body}") for n in s.news))
        # The stack is public (CAP): a class's name, six words long with its article, is not
        # a secret because an ending also uses it.
        public |= set().union(*(_shingles(f"the {t.name} and the {t.name}") for t in s.tranches))
        secret = set().union(*(_shingles(p) for p in (h.narrative, h.lesson))) - public
        for upto in range(len(s.news) + 1):
            said = _everything_said(_with_news(cid, upto))
            low = said.lower()
            assert h.path_label.lower() not in low, (cid, upto)
            for w in ("recovers at", "at resolution", "the fulcrum is", "ev_at_resolution"):
                assert w not in low, (cid, upto, w)
            hit = _shingles(said) & secret
            assert not hit, (cid, upto, sorted(hit)[:3])


def test_every_price_on_the_floor_is_the_mark_at_a_live_cycle():
    from situations.macro import Macro
    c = _with_news("CALD")
    s = get_case("CALD")
    for cyc in (0.0, -0.7, 0.7):
        c.book.macro = Macro(0, 0.0395, cyc)
        first = floor.beat(c, "marcus").lines[0]
        bid, ask = c.book.quote(s, s.tranches[0].id)
        assert f"{bid:.1f} bid, {ask:.1f} offered" in first, (cyc, first)
        printed = {float(x) for x in re.findall(r"\d+\.\d", first)}
        assert printed == {round(bid, 1), round(ask, 1)}


def test_the_conversation_is_fixed_for_the_day():
    c = _with_news("HALC")
    assert floor.beat(c, "ade") == floor.beat(c, "ade")


def test_the_house_style_holds_on_the_floor():
    c = _with_news("PINE")
    said = _everything_said(c) + _everything_said(Career())
    assert "!" not in said


# ----------------------------------------------------------------------------- the room
def test_the_server_hears_then_answers_through_the_action_layer():
    import web.server as S
    g = S.Game()
    conv = g.conversation("hana")
    assert conv["choices"] and conv["lines"] and not conv["talked"]
    h = g.career.clock.hours_left
    out = g.talk("hana", 0)
    assert out["ok"] and out["reply"]
    assert g.career.clock.hours_left == pytest.approx(h - floor.TALK_HOURS)
    st = g.state()
    assert st["floor"]["hana"]["talked"]
    assert st["floor"]["hana"]["rapport"] == floor.rapport(g.career, "hana")
    assert ({n["key"] for n in st["npcs"]} | {st["boss"]["key"], st["cohead"]["key"]} | {st["intern"]["key"]}
            == set(floor.COLLEAGUES))
    assert g.conversation("nobody").get("error")


def test_no_character_is_the_author_of_the_book_the_game_cites():
    """Every person in the game is invented (principle 4). The handbook's author is cited as a
    book, never cast as a character: not a colleague, the MD, a speaker or a nameplate."""
    from career import guided
    from web import server
    author = ("gatto",)
    people = [(k.key, k.name, k.role) for k in floor.COLLEAGUES.values()]
    people += [(guided.MENTOR, guided.MENTOR_ROLE)]
    people += [tuple(str(v) for v in d.values()) for d in (server.BOSS, server.COHEAD)]
    said = " ".join(" ".join(p) for p in people).lower()
    assert not any(a in said for a in author), people
    js = open("web/index.html").read() + open("web/iso.js").read()
    for quoted in re.findall(r"""['"]([^'"]*Gatto[^'"]*)['"]""", js):
        assert "Handbook" in quoted or "handbook" in quoted, quoted
