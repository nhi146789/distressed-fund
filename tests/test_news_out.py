"""No screen and no inbox message carries a tape item dated after today.

A case's news is dated from its arrival, and the later items are what is still to come:
the solicitation, the filing, the court. NEWS once printed the whole list and "the latest
in full" was the case's last item, so a player read the future on day one. Everything that
shows the tape now goes through `World.news_out`.
"""
from __future__ import annotations

import json
from datetime import date

import pytest

from situations.library import CASES


def _game(tmp_path, monkeypatch):
    from career import model
    from web import server
    save = tmp_path / "career.json"
    monkeypatch.setattr(model, "SAVE_PATH", save)
    monkeypatch.setattr(model.Career.save, "__defaults__", (save,))
    monkeypatch.setattr(model.Career.load.__func__, "__defaults__", (save,))
    g = server.Game()
    g.career.clock.ensure_started(date(2027, 1, 11))
    return g


def _cases(g):
    # Two authored cases arriving on different days. Generated names carry no item dated
    # after their arrival (held below), so only the authored six can leak.
    return ["CALD", "HALC"]


def _future(g, cid, today):
    s = g.world.case(cid)
    out = {id(n) for n in g.world.news_out(s, today)}
    future = [n for n in s.news if id(n) not in out]
    assert future, f"{cid} has nothing still to come on day {today}; the test proves nothing"
    return s, future


@pytest.mark.parametrize("which", [0, 1], ids=["CALD", "HALC"])
def test_no_screen_prints_a_headline_from_after_today(tmp_path, monkeypatch, which):
    from web.terminal import SCREENS, render
    g = _game(tmp_path, monkeypatch)
    cid = _cases(g)[which]
    today = g.world.arrival_of(cid) + 20
    g.career.clock.world_day = today
    for k in ("capstruct", "docs", "filings", "screened"):
        g.career.knowledge.unlock(cid, k)
    s, future = _future(g, cid, today)
    seen_news = False
    for key in SCREENS:
        try:
            blob = json.dumps(render(g, key, cid))
        except Exception:
            continue
        for n in future:
            assert n.headline[:40] not in blob, f"{key} shows {n.headline!r} on day {today}"
            assert n.body[:60] not in blob, f"{key} prints the body of a future item"
        if key == "NEWS":
            latest = g.world.news_out(s, today)[-1]
            assert latest.body[:60] in blob, "the latest in full is not the latest out"
            seen_news = True
    assert seen_news


def test_the_inbox_is_only_posted_what_is_out(tmp_path, monkeypatch):
    g = _game(tmp_path, monkeypatch)
    c = g.career
    cids = _cases(g)
    today = max(g.world.arrival_of(x) for x in cids) + 5
    c.clock.world_day = today
    c.covered = list(cids)
    posted = []
    # catch_up draws from a stream seeded on (seed, day, days); vary the seed so the
    # forty draws are forty different draws, not one repeated.
    for k in range(40):
        c.seed = 1000 + k
        n_before = len(c.inbox)
        g.world.catch_up(c, 6)
        posted += [m for m in c.inbox[n_before:] if m.kind == "news"]
    assert posted, "nothing was posted; the test proves nothing"
    for cid in cids:
        s, future = _future(g, cid, today)
        for m in posted:
            for n in future:
                assert n.headline not in m.subject, f"posted a future item: {n.headline!r}"


def test_generated_names_have_nothing_dated_after_arrival():
    """Why the generated names are not in the leak tests: their tape ends on arrival day.
    If that changes, they need the same tests as the authored six."""
    from career.world import World
    w = World()
    for l in w.schedule():
        if not l.authored:
            assert all(n.day <= 0 for n in w.case(l.case_id).news), l.case_id


# ------------------------------------------------------------ the single-source flag
#
# Which tape item is the unsupported claim is the player's to find. The check: flip every
# item's flag and render again. Before resolution nothing on any screen may change; after
# it, the debrief must, and must name the item.

def _render_all(g, cid):
    from web.terminal import SCREENS, render
    out = {}
    for key in SCREENS:
        try:
            out[key] = json.dumps(render(g, key, cid), sort_keys=True)
        except Exception:
            continue
    return out


def _flipped(monkeypatch, s):
    for n in s.news:
        monkeypatch.setattr(n, "signal", not n.signal)


@pytest.mark.parametrize("cid", ["CALD", "HALC"])
def test_no_screen_shows_the_single_source_flag_before_resolution(tmp_path, monkeypatch, cid):
    g = _game(tmp_path, monkeypatch)
    g.career.clock.world_day = g.world.arrival_of(cid) + 20
    for k in ("capstruct", "docs", "filings", "screened"):
        g.career.knowledge.unlock(cid, k)
    s = g.world.case(cid)
    assert any(not n.signal for n in g.world.news_out(s, g.career.clock.world_day))
    before = _render_all(g, cid)
    with monkeypatch.context() as m:
        _flipped(m, s)
        after = _render_all(g, cid)
    assert before.keys() == after.keys() and "NEWS" in before
    changed = [k for k in before if before[k] != after[k]]
    assert not changed, f"the flag shows on {changed} before {cid} resolves"


def test_the_debrief_marks_the_single_source_items(tmp_path, monkeypatch):
    from web.terminal import render
    g = _game(tmp_path, monkeypatch)
    cid = "CALD"
    g.career.clock.world_day = g.world.arrival_of(cid) + 20
    g.career.book.execute(cid, "CALD_UN", "buy", 5)
    g.career.book.resolve(cid, g.career.clock.world_day)
    s = g.world.case(cid)
    blob = json.dumps(render(g, "DBRF", cid))
    for n in s.news:
        if not n.signal:
            assert n.headline[:40] in blob, n.headline
    with monkeypatch.context() as m:
        _flipped(m, s)
        assert json.dumps(render(g, "DBRF", cid)) != blob
