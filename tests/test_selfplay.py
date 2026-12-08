"""Self-play: a player's path through a whole case, walked headlessly.

Every bug found in this project before December 2026 was found by Vinh playing, not by the
suite, because the suite tested units and the bugs lived on the paths a player walks. This
file walks them: an authored case and a generated one, from the screen to the debrief, at a
non-zero point in the credit cycle, rendering every screen before the work, after it, after
COMMIT and after resolution, and probing every pre-resolution render for the answer.
"""
from __future__ import annotations

from datetime import date

import pytest

RESEARCH = ("screen", "filings", "capstruct", "industry", "model", "comps", "docs",
            "call_sellside", "call_in")


def _game(tmp_path, monkeypatch):
    from career import model
    from web import server
    save = tmp_path / "career.json"
    monkeypatch.setattr(model, "SAVE_PATH", save)
    monkeypatch.setattr(server, "SAVE_PATH", save, raising=False)
    g = server.Game()
    g.career.clock.ensure_started(date.today())
    return g


def _render_all(g, cid):
    from web import terminal as T
    g.current = cid
    out, broken = {}, []
    for fn in T.SCREENS:
        if fn in ("RESET",):
            continue
        try:
            r = T.render(g, fn, cid)
            if not isinstance(r.get("blocks"), list):
                broken.append(f"{cid} {fn}: no blocks")
            out[fn] = repr(r)
        except Exception as e:                           # noqa: BLE001 - the point
            broken.append(f"{cid} {fn}: {type(e).__name__}: {e}")
    return out, broken


def _work(g, cid):
    """Every piece of research, ending days when the hours run out."""
    done = []
    for key in RESEARCH:
        for _ in range(6):
            r = g.act(cid, key)
            if r["ok"]:
                done.append(key)
                break
            if "hour" in (r["headline"] + r["detail"]).lower() or "day" in r["detail"].lower():
                g.end_day()
                continue
            break
    return done


def _calls(g, cid):
    s = g.world.case(cid)
    ebitda = s.years[-1].ebitda if hasattr(s, "years") else 100.0
    msgs = [g.call(cid, "fulcrum", ["2" if len(s.tranches) > 1 else "1"]),
            g.call(cid, "ebitda", [f"{ebitda:.1f}"]),
            g.call(cid, "ev", [f"{ebitda * 4:.0f}", f"{ebitda * 7:.0f}", "80"]),
            g.call(cid, "lme", ["none"]),
            g.call(cid, "view", ["long", "3"])]
    return msgs


def _total_loss(g):
    """A live generated name with a class the resolution pays nothing on."""
    day = g.career.clock.world_day
    for l in g.world.live(day):
        s = g.world.case(l.case_id)
        if l.authored or s.hidden.equity_final is None:
            continue
        for t in s.tranches:
            if s.hidden.final_prices.get(t.id, 1.0) == 0.0 and not s.hidden.participated_bonus:
                return s, t
    raise AssertionError("no total loss in the live universe")


def test_a_total_loss_has_an_irr_and_a_benchmark_on_the_debrief(tmp_path, monkeypatch):
    """A long that pays nothing printed IRR as a dash and dropped AGAINST THE INDEX.

    `case_irr` wanted a positive flow and the resolution's zero proceeds were filtered out
    before the dates were read, so the one case where the comparison matters most (you lost
    everything; what would the index have done?) showed none. The IRR of a total loss is
    -100%, and the index over the same dates is still a number.
    """
    from web import terminal as T
    g = _game(tmp_path, monkeypatch)
    g.advance(150)
    s, t = _total_loss(g)
    for k in ("screened", "filings", "capstruct", "memo"):
        g.career.knowledge.unlock(s.id, k)
    g.career.ic_approved[s.id] = 20.0
    assert g.trade(s.id, t.id, "buy", 4.0)["ok"]
    assert g.commit(s.id)["ok"]
    for _ in range(40):
        if s.id in g.career.book.closed:
            break
        g.advance(14)
    rec = g.career.book.closed[s.id]
    assert rec["moic"] == pytest.approx(0.0)
    assert rec["irr"] == pytest.approx(-1.0)
    text = repr(T.render(g, "DBRF", s.id))
    assert "AGAINST THE INDEX" in text
    assert "-100.0%" in text


def test_the_index_over_a_total_loss_is_the_index_over_the_same_days():
    """PME+ scales distributions; a total loss has none, so the index account is paid out
    whole on the last date. Its rate is then the index's own over the holding period."""
    from analysis.benchmark import compare, level
    r = compare([(10, -100.0), (200, 0.0)])
    assert r["irr"] == pytest.approx(-1.0) and r["pme"] == pytest.approx(0.0)
    grown = level(200) / level(10)
    assert r["index_irr"] == pytest.approx(grown ** (365 / 190) - 1, abs=1e-6)


def test_the_double_dip_waterfall_built_as_the_engine_pays_it_scores_full_marks(tmp_path):
    """Tamarind's two first-rank loans are paid in the order listed: the double dip first,
    which is the case's lesson and how `credit.waterfall` pays them. The drill's priority
    check demanded they recover alike, so the model the engine itself would build scored
    85% and was told "rank 2 is not pari passu", on the one case about double dips."""
    from situations.library import get_case
    from drills.core import grade
    from drills.waterfall import DRILL as WF
    from openpyxl import load_workbook
    import tests.test_drills as TD
    s = get_case("TAMA")
    lines, fulc, ev, cash = TD._solve_wf(s)
    p = TD._write_wf(tmp_path, s, lines, TD._answer(fulc), ev, cash)
    r = grade(WF, s, p)
    assert [(m.key, m.detail) for m in r.marks if not m.ok] == [] and r.pct == 100
    # and the stub says so, or the player cannot know to build it that way
    ws = load_workbook(p)[WF.sheet]
    text = " ".join(str(c.value) for row in ws.iter_rows() for c in row if c.value)
    assert "order listed" in text


def test_unsecured_claims_of_one_rank_must_still_recover_alike(tmp_path):
    """The relaxation is for secured claims of one rank only: Tamarind's notes and its
    trade claims share rank 5 unsecured and must still be paid pari passu."""
    from situations.library import get_case
    from drills.core import grade
    from drills.waterfall import DRILL as WF
    import tests.test_drills as TD
    s = get_case("TAMA")
    lines, fulc, ev, cash = TD._solve_wf(s)
    (p3, _), (p4, _) = lines[3], lines[4]
    amt3, amt4 = 180.0, 118.0
    moved = 5.0
    lines[3] = (p3 + moved, (p3 + moved) / amt3)
    lines[4] = (p4 - moved, (p4 - moved) / amt4)
    r = grade(WF, s, TD._write_wf(tmp_path, s, lines, TD._answer(fulc), ev, cash))
    prio = next(m for m in r.marks if m.key == "prio")
    assert not prio.ok and prio.detail.startswith("rank 5 is not pari passu")


def _walk(g, cid):
    """Screen to debrief on one name, asserting each step moved something."""
    s = g.world.case(cid)
    h = s.hidden
    # The answer, in words a screen would print. The path label is not probed: it is a
    # generic phrase another, already closed, name can legitimately share on PORT.
    probes = [x for x in (h.narrative[:60], h.narrative[-60:], h.lesson[:60]) if x]
    seen, broken = [], []

    def look(stage):
        out, b = _render_all(g, cid)
        broken.extend(f"{stage}: {x}" for x in b)
        seen.append((stage, out))

    look("before any work")
    done = _work(g, cid)
    assert done == list(RESEARCH), f"{cid}: research stopped at {done}"
    for key in ("screened", "filings", "capstruct", "industry", "model", "comps", "docs"):
        assert g.career.knowledge.has(cid, key), f"{cid}: {key} not unlocked"
    assert all(r["ok"] for r in _calls(g, cid))
    for key in ("memo", "ic"):
        for _ in range(3):
            if g.act(cid, key)["ok"]:
                break
            g.end_day()
    assert g.career.ic_approved.get(cid), f"{cid}: the committee approved nothing"
    look("after the work")
    t = s.tranches[-1]
    assert g.trade(cid, t.id, "buy", 3.0)["ok"]
    assert g.commit(cid)["ok"]
    look("after COMMIT")
    for stage, out in seen:
        for fn, text in out.items():
            for p in probes:
                assert p not in text, f"{cid} {fn} {stage} carries the resolution: {p!r}"
    for _ in range(40):
        if cid in g.career.book.closed:
            break
        g.advance(14)
    assert cid in g.career.book.closed, f"{cid} never resolved"
    assert cid in g.career.verdicts, f"{cid}: the calls were never marked"
    look("after resolution")
    assert not broken, "screens that throw:\n  " + "\n  ".join(broken)
    dbrf = seen[-1][1]["DBRF"]
    assert "YOUR CALLS, MARKED" in dbrf and "AGAINST THE INDEX" in dbrf


def test_an_authored_and_a_generated_case_walk_from_screen_to_debrief(tmp_path, monkeypatch):
    """At a non-zero point in the cycle, with the book holding another name's position."""
    g = _game(tmp_path, monkeypatch)
    g.advance(150)
    assert abs(g.world.macro(g.career).cycle) > 1e-3, "walk it off cycle zero"
    gen = next(l.case_id for l in g.world.live(g.career.clock.world_day) if not l.authored)
    for cid in ("PINE", gen):
        _walk(g, cid)


def test_a_generated_ending_never_claims_a_screen_price_the_screen_did_not_show():
    """Every printed price is the mark. A generated ending said each class was "quoted at X
    when it reached your screen" with X the authored anchor, but the screen marks the anchor
    to the credit cycle of the day it arrives: Orchard's unsecured notes read 87.8 in the
    ending and 94.7 on the screen. A price an ending attributes to the screen must be the
    mark the screen showed on arrival; better, the ending makes no such claim."""
    import re
    from analysis.portfolio import Book
    from career.world import World
    from situations.macro import at_week
    w = World()
    wrong = []
    for l in w.schedule():
        if l.authored:
            continue
        s = w.case(l.case_id)
        b = Book()
        b.macro = at_week(l.arrival_day // 5, w.seed)
        for t in s.tranches:
            m = re.search(rf"The {re.escape(t.name)}, quoted at ([\d.]+) when it reached "
                          r"your screen", s.hidden.narrative)
            if m:
                lo, hi = b.mark(s, t.bid, t.ask)
                if abs(float(m.group(1)) - (lo + hi) / 2) > 0.06:
                    wrong.append(f"{s.id} {t.name}: says {m.group(1)}, screen {(lo + hi) / 2:.1f}")
    assert not wrong, "\n  ".join(wrong[:10])


def test_a_correct_model_of_every_drill_passes_on_every_name_it_applies_to(tmp_path, monkeypatch):
    """The graders were each tested on one or two authored names. Built by the reference
    builders, a right model must score 100% on all 54, or the grader and the engine
    disagree somewhere a player will find it (Tamarind's waterfall did)."""
    import tests.test_drills as TD
    import tests.test_extraction_drills as TE
    import tests.test_val_drill as TV
    from career.world import World, _index
    from drills import ALL, core
    from drills.core import export, grade
    from situations.library import register
    monkeypatch.setattr(core, "MODELS_DIR", tmp_path)
    w = World()
    idx = _index(w.seed, w.n_proc)
    register(idx.values())                  # as `Game._boot` does; the band reads it
    wrong = []
    for cid, s in idx.items():
        for key, d in ALL.items():
            if d.why_not(s):
                continue
            sub = tmp_path / f"{cid}_{key}"
            sub.mkdir()
            if key == "debt":
                p = TD._write(sub, s, TD._solve(s))
            elif key == "wf":
                lines, f, ev, cash = TD._solve_wf(s)
                p = TD._write_wf(sub, s, lines, TD._answer(f), ev, cash)
            elif key == "fin":
                p = TD._write_fin(sub, s)
            elif key == "ltm":
                p = export(d, s)
                TE._fill_ltm(s, p)
            elif key == "cov":
                p = export(d, s)
                TE._fill_cov(s, p)
            else:
                p = TV._fill(s, export(d, s))
            r = grade(d, s, p)
            if r.pct < 100:
                wrong += [f"{cid} {key}: {m.key} {m.detail}" for m in r.marks if not m.ok]
    assert not wrong, "\n  ".join(wrong)
