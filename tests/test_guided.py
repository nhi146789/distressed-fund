"""The guided case: a practice campaign on Calderon, coached step by step.

Four things are held here, each the reason the feature is safe to have:

1. Practice never writes the real save or `models/`. The suite's fingerprint guard in
   conftest covers the player's real files; these tests cover the sandboxed equivalents,
   byte for byte, through a full walk, a restart and a reset typed inside practice.
2. Every step of the script is reachable and advances, in order, through the same
   `career.actions.do` the desk uses, from screening to the debrief.
3. Nothing the MD says before the commit contains Calderon's resolution: not the path,
   not a final price, not the enterprise value, not a sentence of the narrative or lesson,
   not a line of her own debrief. After resolution the same probe must find the answer,
   or the probe proves nothing.
4. Every new screen and block renders, in practice and out of it.
"""
from __future__ import annotations

import hashlib
import json
import re

import pytest

from career import guided
from career.judgement import Calls, _fulcrum_at, review
from situations.library import get_case


# ------------------------------------------------------------------ helpers
def _files(root):
    if not root.exists():
        return {}
    return {str(p.relative_to(root)): hashlib.md5(p.read_bytes()).hexdigest()
            for p in sorted(root.rglob("*")) if p.is_file()}


def _game():
    import web.server as S
    g = S.Game()
    assert not g.practice
    return g


def _line_of(s, tranche_id):
    return next(i for i, t in enumerate(s.tranches, 1) if t.id == tranche_id)


def _walk_game(g, probe=None):
    """Walk the guided case end to end through the server's own verbs.

    `probe(g, stage)` is called after every move, with 'pre' before the commit and
    'post' after it, so a test can read every state a player could see.
    """
    s = get_case(guided.CASE_ID)
    cid = guided.CASE_ID
    seen_keys = []

    def note(stage):
        st = guided.current(g.career)
        seen_keys.append(st.key if st else None)
        if probe:
            probe(g, stage)

    def act(key):
        r = g.act(cid, key)
        assert r["ok"], (key, r)
        note("pre")

    def view(fn):
        out = g.view(fn, cid)
        assert "error" not in out, (fn, out)
        note("pre" if not guided.committed(g.career) else "post")
        return out

    def call(field, *args):
        r = g.call(cid, field, [str(a) for a in args])
        assert r["ok"], (field, r)
        note("pre")

    def xl(key):
        # The tab as the player hands it in: written, then submitted. A stub left empty
        # still counts as handed in; whether it passed is the grader's business.
        for action in ("export", "submit"):
            r = g.drill(cid, key, action)
            assert r["ok"], (key, action, r)
        note("pre")

    note("pre")
    act("screen"); view("DES")
    act("filings"); view("SU")
    act("industry"); view("QA")
    view("FA"); xl("ltm"); xl("fin"); call("ebitda", 123)
    view("CF")
    act("capstruct"); view("CAP"); view("MAT"); xl("cov")
    act("model"); view("FCST"); xl("debt")
    act("comps"); view("VAL"); xl("val")
    call("ev", 650, 850, 80)
    xl("wf")
    call("fulcrum", _line_of(s, _fulcrum_at(s, 750.0)))
    act("docs"); view("DOCS"); call("lme", "dropdown", "exchange")
    # The trade as a pitch writes it: long the loan, short the notes, a target on each.
    # The leak probe reads every word the committee says about it before the commit.
    call("view", "pair", 3)
    call("long", 1, 95)
    call("short", 2, 20)
    act("memo"); act("ic")
    view("TRAD")
    for tid, side in ((s.tranches[0].id, "buy"), (s.tranches[1].id, "sell")):
        r = g.trade(cid, tid, side, 2.0)
        assert r["ok"], r
        note("pre")
    r = g.commit(cid)
    assert r["ok"], r
    note("post")
    for _ in range(6):
        if guided.resolved(g.career):
            break
        g.advance(30)
        note("post")
    assert guided.resolved(g.career), "the case never resolved"
    view("DBRF")
    return seen_keys


# ------------------------------------------------------------------ 1. separation
def test_practice_lives_beside_the_real_save_and_never_in_models():
    from career import model
    import drills.core as dc
    assert guided.practice_path() != model.SAVE_PATH
    assert guided.practice_path().parent == model.SAVE_PATH.parent
    assert guided.practice_path().name == "practice.json"
    assert dc.MODELS_DIR not in guided.practice_models_dir().parents
    assert guided.practice_models_dir() != dc.MODELS_DIR


def test_a_practice_career_refuses_to_write_the_real_save():
    from career import model
    c = guided.new_practice("Test")
    with pytest.raises(guided.PracticeSaveRefused):
        c.save(model.SAVE_PATH)
    assert c.save() == guided.practice_path()


def test_practice_from_entry_to_exit_never_touches_the_real_campaign():
    """The whole point of a separate save. A full walk, a drill exported, a restart and a
    RESET CONFIRM typed inside practice, and the real save and models folder are
    byte for byte what they were."""
    from career import model
    import drills.core as dc
    from drills import ALL as DRILLS

    g = _game()
    g.career.save()
    real_before = model.SAVE_PATH.read_bytes()
    models_before = _files(dc.MODELS_DIR)
    archives_before = sorted(p.name for p in model.SAVE_PATH.parent.glob("career-*"))
    main_career = g.career

    r = g.enter_practice()
    assert r["ok"] and g.practice
    assert g.career is not main_career
    assert isinstance(g.career, guided.PracticeCareer)

    xl = g.drill(guided.CASE_ID, next(iter(DRILLS)), "export")
    assert xl["ok"], xl
    assert _files(guided.practice_models_dir()), "the practice workbook went nowhere"

    _walk_game(g)
    g.restart_practice()
    assert g.reset(True)["ok"]
    assert g.practice, "RESET inside practice left practice"

    assert g.exit_practice()["ok"]
    assert g.career is main_career and not g.practice

    assert model.SAVE_PATH.read_bytes() == real_before, "practice wrote the real save"
    assert _files(dc.MODELS_DIR) == models_before, "practice touched models/"
    assert sorted(p.name for p in model.SAVE_PATH.parent.glob("career-*")) == archives_before, \
        "practice archived the real campaign"
    assert guided.practice_path().exists()
    assert list(model.SAVE_PATH.parent.glob("practice-2*")), "a restart must keep the old run"


def test_practice_resumes_where_it_was_left():
    g = _game()
    g.enter_practice()
    g.restart_practice()
    g.act(guided.CASE_ID, "screen")
    g.exit_practice()
    g.enter_practice()
    assert g.career.knowledge.has(guided.CASE_ID, "screened")
    g.exit_practice()


# ------------------------------------------------------------------ 2. the walk
def test_every_step_is_reachable_and_advances_in_order_through_the_action_layer():
    """Headless, with no web layer: `guided.act` is `actions.do` with the hours topped up."""
    c = guided.new_practice("Test")
    w = guided.PracticeWorld()
    w.mark_book(c)
    s = get_case(guided.CASE_ID)
    order = [guided.current(c).key]

    def tick():
        st = guided.current(c)
        key = st.key if st else None
        if key != order[-1]:
            order.append(key)

    def act(key):
        r = guided.act(c, key)
        assert r.ok, (key, r.headline, r.detail)
        tick()

    def seen(fn):
        guided.note_seen(c, fn)
        tick()

    def xl(*keys):
        for key in keys:
            c.drills.setdefault(guided.CASE_ID, {})[key] = {
                "score": 1, "total": 2, "pct": 50, "passed": False, "day": 0,
                "attempts": 1}
        tick()

    def calls(**kw):
        k = Calls.from_dict(c.calls.get(guided.CASE_ID))
        for a, v in kw.items():
            setattr(k, a, v)
        c.calls[guided.CASE_ID] = k.to_dict()
        tick()

    act("screen"); seen("DES")
    act("filings"); seen("SU")
    act("industry"); seen("QA")
    seen("FA"); xl("ltm", "fin"); calls(ebitda=123.0)
    seen("CF")
    act("capstruct"); seen("CAP"); seen("MAT"); xl("cov")
    act("model"); seen("FCST"); xl("debt")
    act("comps"); seen("VAL"); xl("val")
    calls(ev_low=650.0, ev_high=850.0, ev_conf=80)
    xl("wf")
    calls(fulcrum=_fulcrum_at(s, 750.0))
    act("docs"); seen("DOCS")
    calls(lme=["dropdown"]); guided.note_call(c, "lme"); tick()
    calls(direction="pass", conviction=2)
    act("memo"); act("ic")
    assert w.commit(c, guided.CASE_ID)["ok"]; tick()
    w.advance(c, 7 * s.hidden.weeks_to_resolution + 1); tick()
    seen("DBRF")

    assert order == [st.key for st in guided.SCRIPT] + [None], order
    assert guided.position(c) == len(guided.SCRIPT)


def test_a_step_waits_for_its_own_work():
    """Opening the screen is not doing the work, and doing the work is not reading it."""
    c = guided.new_practice("Test")
    guided.note_seen(c, "DES")
    assert guided.current(c).key == "screen", "a screen opened is not a name screened"
    guided.act(c, "screen")
    assert guided.current(c).key == "s1"
    guided.act(c, "filings")
    assert guided.current(c).key == "s1", "Step 1 passed without SU being read"
    guided.note_seen(c, "SU")
    assert guided.current(c).key == "s2"


def test_a_locked_screen_does_not_count_as_read():
    g = _game()
    g.enter_practice(); g.restart_practice()
    g.act(guided.CASE_ID, "screen")
    g.view("CAP", guided.CASE_ID)             # locked: the capital structure is not mapped
    assert "CAP" not in g.career.guide["seen"]
    g.exit_practice()


def test_the_lme_call_is_noticed_even_when_it_is_none():
    """`Calls.lme` is [] before the call and after CALL LME NONE, so the guide notes it."""
    g = _game()
    g.enter_practice(); g.restart_practice()
    assert not guided.met(g.career, "call:lme")
    assert g.call(guided.CASE_ID, "lme", ["NONE"])["ok"]
    assert guided.met(g.career, "call:lme")
    g.exit_practice()


def test_the_server_walk_reaches_the_debrief_and_the_mentor_says_so():
    g = _game()
    g.enter_practice(); g.restart_practice()
    keys = _walk_game(g)
    order = [k for i, k in enumerate(keys) if i == 0 or k != keys[i - 1]]
    assert order == [st.key for st in guided.SCRIPT] + [None], order
    assert guided.CASE_ID in g.career.verdicts, "the calls were never marked"
    g.exit_practice()


def test_finishing_a_step_tells_the_player_what_comes_next():
    g = _game()
    g.enter_practice(); g.restart_practice()
    r = g.act(guided.CASE_ID, "screen")
    assert guided.MENTOR.split()[-1] not in r["detail"], "screening alone finishes nothing"
    out = g.view("DES", guided.CASE_ID)
    assert out.get("guide_msg", "").startswith(guided.MENTOR.split()[-1])
    assert "Sources and Uses" in out["guide_msg"]
    g.exit_practice()


# ------------------------------------------------------------------ hours and gates
def test_hours_never_block_the_next_step_and_the_gates_still_hold():
    c = guided.new_practice("Test")
    r = guided.act(c, "memo")
    assert not r.ok and "first" in r.detail, "a gate was removed"
    for key in ("screen", "filings", "capstruct", "industry", "model", "comps", "docs"):
        r = guided.act(c, key)
        assert r.ok, (key, r.headline, r.detail)
        assert c.clock.hours_left >= 4.0
    assert c.week.burnout == 0.0
    # Standing still decides whether counsel calls back: access, never correctness.
    c2 = guided.new_practice("Test")
    guided.act(c2, "screen"); guided.act(c2, "capstruct")
    r = guided.act(c2, "call_counsel")
    assert not r.ok and r.headline == "Refused"


def test_nothing_else_arrives_in_practice():
    g = _game()
    g.enter_practice(); g.restart_practice()
    g.advance(60)
    st = g.state()
    assert [r["id"] for r in st["screen"]] == [guided.CASE_ID]
    assert st["practice"] and st["guide"]
    assert not g.career.parked(), "a decision arrived in practice"
    g.exit_practice()
    assert not g.state()["practice"]


# ------------------------------------------------------------------ 3. no answer key
def _secrets():
    s = get_case(guided.CASE_ID)
    h = s.hidden
    words = ["fulcrum_truth", "lme_truth", "at resolution", "recovers at", "ev_at_resolution",
             "the fulcrum is", "was the fulcrum", "all four", h.path_label.lower()]
    numbers = {h.ev_at_resolution, h.admin_costs}
    numbers |= set(h.final_prices.values()) | set(h.participated_bonus.values())
    numbers |= set(h.excluded_penalty.values())
    numbers = {n for n in numbers if n >= 10}           # 5 and below are everywhere
    prose = [h.narrative, h.lesson, *s.teaches] + [st.debrief for st in guided.SCRIPT]
    return words, numbers, prose


def _norm(t):
    return re.sub(r"[^a-z0-9 ]+", " ", t.lower()).split()


def _shingles(t, n=6):
    w = _norm(t)
    return {" ".join(w[i:i + n]) for i in range(max(0, len(w) - n + 1))}


def _leaks(blob):
    words, numbers, prose = _secrets()
    low = blob.lower()
    found = [w for w in words if w in low]
    for n in numbers:
        if re.search(rf"(?<![\d.,]){n:,.0f}(?:\.0)?(?![\d,])", blob):
            found.append(f"{n:g}")
    have = _shingles(blob)
    for p in prose:
        hit = have & _shingles(p)
        if hit:
            found.append(sorted(hit)[0])
    return found


def _guide_blob(g):
    """Everything coaching-shaped a player can see: the script as it stands, GUIDE, and
    the strip on top of every screen."""
    from web.terminal import SCREENS, render
    parts = guided.coaching_text(g.career)
    parts.append(json.dumps(render(g, "GUIDE", guided.CASE_ID)))
    for fn in SCREENS:
        out = render(g, fn, guided.CASE_ID)
        parts += [json.dumps(b) for b in out.get("blocks", []) if b.get("type") == "guide"]
    return "\n".join(parts)


def test_the_coaching_never_tells_him_the_answer_before_he_commits():
    checked = {"pre": 0, "post": 0}
    after = []

    def probe(g, stage):
        checked[stage] += 1
        if stage == "pre":
            leaks = _leaks(_guide_blob(g))
            assert not leaks, f"before commit, at {guided.current(g.career).key}: {leaks}"
        elif guided.resolved(g.career):
            after.append(_leaks(_guide_blob(g)))

    g = _game()
    g.enter_practice(); g.restart_practice()
    _walk_game(g, probe)
    assert checked["pre"] >= 25, "the probe did not see the walk"
    # The control: once resolved, the same probe must find the answer, or it proves nothing.
    assert after and after[-1], "the probe cannot see the answer even after resolution"
    g.exit_practice()


def test_the_script_alone_carries_no_answer():
    """Every field but `debrief`, regardless of state."""
    for st in guided.SCRIPT:
        blob = "\n".join([st.title, st.gatto, st.brief, st.good, st.done, *st.opens,
                          *st.commands, *st.look_for])
        assert not _leaks(blob), (st.key, _leaks(blob))


def test_the_debrief_is_withheld_until_resolution():
    c = guided.new_practice("Test")
    assert guided.debrief_facts(c) == []
    text = "\n".join(guided.coaching_text(c))
    for st in guided.SCRIPT:
        if st.debrief:
            assert st.debrief not in text, st.key


# ------------------------------------------------------------------ feedback
def test_feedback_on_the_calls_is_the_committees_own():
    """No second grader: the guide's read of the memo is `judgement.review`, exactly."""
    c = guided.new_practice("Test")
    guided.act(c, "screen"); guided.act(c, "filings"); guided.act(c, "capstruct")
    assert guided.committee_view(c) == ([], None)
    k = Calls(ebitda=160.0, ev_low=400.0, ev_high=1200.0, ev_conf=50, conviction=5,
              direction="long")
    c.calls[guided.CASE_ID] = k.to_dict()
    mine = guided.committee_view(c)
    from career import own_model
    s = get_case(guided.CASE_ID)
    theirs = review(s, k, c.knowledge.has, own_model.figures(c, s))
    assert mine == theirs
    assert any(f.ok is False for f in mine[0])


# ------------------------------------------------------------------ 4. it renders
def test_guide_renders_outside_practice_as_an_invitation():
    from web.terminal import render
    g = _game()
    out = render(g, "GUIDE", None)
    blob = json.dumps(out)
    assert "PRACTICE" in blob and "Calderon" in blob
    assert not any(b["type"] == "guide" for b in render(g, "SCRN", None)["blocks"]), \
        "the strip belongs to practice only"


def test_every_screen_renders_in_practice_with_the_strip_on_top():
    from web.terminal import SCREENS, render
    g = _game()
    g.enter_practice(); g.restart_practice()

    def probe(g_, stage):
        pass

    for phase in ("fresh", "walked"):
        if phase == "walked":
            _walk_game(g, probe)
        for fn, (_f, _l, _needs) in SCREENS.items():
            out = render(g, fn, guided.CASE_ID)
            assert "error" not in out, (phase, fn, out)
            first = out["blocks"][0]
            if fn == "GUIDE":
                assert first["type"] == "guide"
            else:
                assert first["type"] == "guide", (phase, fn)
            for k in ("who", "step", "title", "line", "next"):
                assert first.get(k), (phase, fn, k)
    reset = json.dumps(render(g, "RESET", None))
    assert "PRACTICE EXIT" in reset and "career.json" not in reset
    g.exit_practice()


def test_guide_shows_the_brief_then_the_committee_then_the_answer():
    from web.terminal import render
    g = _game()
    g.enter_practice(); g.restart_practice()
    first = json.dumps(render(g, "GUIDE", None))
    assert "LOOK FOR" in first and "A GOOD ANSWER" in first and "Gatto" in first
    assert "THE ANSWER" not in first and "COMMITTEE" not in first

    def probe(g_, stage):
        st = guided.current(g_.career)
        if st and st.key == "s7":
            assert "THE COMMITTEE'S READ" in json.dumps(render(g_, "GUIDE", None))

    _walk_game(g, probe)
    done = json.dumps(render(g, "GUIDE", None))
    assert "THE ANSWER" in done and "WHAT EACH STEP SHOULD HAVE FOUND" in done
    assert "YOUR CALLS, MARKED" in done
    g.exit_practice()


# ------------------------------------------------------------------ the script itself
def test_each_numbered_step_cites_the_chapter_the_process_uses():
    from analysis.steps import STEPS
    chapter = {st.number: st.chapter for st in STEPS}
    numbered = [st for st in guided.SCRIPT if st.number]
    assert [st.number for st in numbered] == [st.number for st in STEPS], \
        "the guide skips or reorders one of the seven steps"
    for st in numbered:
        assert st.gatto.startswith(f"ch. {chapter[st.number]},"), st.key
        assert re.search(r"pp?\. \d+", st.gatto), st.key


def test_the_script_is_written_to_the_house_style():
    from web.terminal import SCREENS
    for st in guided.SCRIPT:
        for t in (st.brief, st.good, st.done, st.debrief, *st.look_for, *st.commands):
            assert "!" not in t, (st.key, t)
        for fn in st.opens:
            assert fn in SCREENS, (st.key, fn)
        assert st.needs, st.key


def test_the_mentor_is_the_md_in_the_corner_office():
    import web.server as S
    assert S.BOSS["name"] == guided.MENTOR


def test_the_guide_does_not_import_the_web_layer():
    import inspect
    src = inspect.getsource(guided)
    assert "from web" not in src and "import web" not in src


# ------------------------------------------------------------------ the first log-on
def _fresh_game():
    """A game on a campaign nobody has logged on to: the state the offer is made in."""
    g = _game()
    assert g.reset(True)["ok"]
    assert g.career.character.name == "New analyst"
    return g


def test_the_first_logon_can_start_in_the_guided_case_without_touching_the_campaign():
    from career import model
    g = _fresh_game()
    st = g.login("Ana Test", "guided")
    assert g.practice and st["practice"], "choosing the guided case did not open it"
    assert isinstance(g.career, guided.PracticeCareer)
    assert g.career.character.name == "Ana Test", "the practice save lost the name"
    real = model.SAVE_PATH.read_bytes()
    saved = json.loads(real)
    assert saved["character"]["name"] == "Ana Test", "the real campaign was not named"
    assert "practice" not in saved and "guide" not in saved

    g.restart_practice()
    g.act(guided.CASE_ID, "screen")
    g.call(guided.CASE_ID, "ebitda", ["150"])
    g.exit_practice()
    assert model.SAVE_PATH.read_bytes() == real, "the guided start wrote the real save"
    assert not g.practice and g.career.character.name == "Ana Test"


def test_choosing_the_desk_or_choosing_nothing_opens_the_desk():
    for start in ("desk", None, ""):
        g = _fresh_game()
        st = g.login("Ana Test", start)
        assert not g.practice and not st["practice"], start
        assert g.career.character.name == "Ana Test"


def test_the_desk_tells_a_new_analyst_the_guided_case_exists():
    g = _fresh_game()
    assert "Type PRACTICE" in json.dumps(g.career.to_dict()), \
        "the welcome never mentions the guided case"


# ------------------------------------------------------------------ feedback on each call
def _practice_game():
    g = _game()
    g.enter_practice(); g.restart_practice()
    for k in ("screen", "filings", "capstruct", "comps", "docs"):
        assert g.act(guided.CASE_ID, k)["ok"], k
    return g


def _finding(g, key):
    calls = Calls.from_dict(g.career.calls.get(guided.CASE_ID))
    found = review(get_case(guided.CASE_ID), calls, g.career.knowledge.has)[0]
    return next(f for f in found if f.key == key)


def test_every_call_in_practice_is_answered_with_the_committees_own_finding():
    s = get_case(guided.CASE_ID)
    lo, hi = __import__("analysis.scorecard", fromlist=["x"]).ebitda_band(guided.CASE_ID)
    g = _practice_game()
    moves = [("ebitda", [str(hi * 1.5)], "ebitda", False),
             ("ebitda", [str((lo + hi) / 2)], "ebitda", True),
             ("ev", ["400", "1600", "50"], "ev", False),
             ("ev", ["700", "800", "80"], "ev", True),
             ("fulcrum", [str(_line_of(s, _fulcrum_at(s, 750.0)))], "fulcrum", True),
             ("lme", ["NONE"], "lme", True),
             ("view", ["long", "5"], "conv", False),
             ("view", ["long", "2"], "conv", True)]
    for field, args, key, ok in moves:
        r = g.call(guided.CASE_ID, field, args)
        assert r["ok"], (field, r)
        f = _finding(g, key)
        assert f.ok is ok, (field, args, f)
        assert r["feedback"] == guided.say(f), (field, r["feedback"])
        assert r["feedback_ok"] is ok
        assert f.detail in r["feedback"]
    g.exit_practice()


def test_on_the_desk_a_call_is_only_noted():
    g = _game()
    assert not g.practice
    r = g.call(guided.CASE_ID, "ebitda", ["1"])
    assert r["ok"] and r["feedback"] == "" and r["feedback_ok"] is None
    assert "Committee" not in r["msg"]


def test_the_flag_is_up_exactly_while_the_committee_would_argue():
    from analysis.scorecard import ebitda_band
    from web.terminal import render
    lo, hi = ebitda_band(guided.CASE_ID)
    g = _practice_game()
    assert guided.strip(g.career)["flag"] == ""
    g.call(guided.CASE_ID, "ebitda", [str(hi * 1.5)])
    flag = guided.strip(g.career)["flag"]
    assert "defensible EBITDA" in flag
    strip_on_screen = render(g, "CAP", guided.CASE_ID)["blocks"][0]
    assert strip_on_screen["type"] == "guide" and strip_on_screen["flag"] == flag
    # It does not hold the guide back: the step moved on regardless.
    assert guided.met(g.career, "call:ebitda")
    g.call(guided.CASE_ID, "ebitda", [str((lo + hi) / 2)])
    assert guided.strip(g.career)["flag"] == "", "the flag outlived the fix"
    assert [f.key for f in guided.arguing(g.career)] == [
        f.key for f in guided.committee_view(g.career)[0] if f.ok is False]
    g.exit_practice()


def test_guide_puts_the_committee_first_and_one_question_at_a_time():
    from web.terminal import render
    g = _game()
    g.enter_practice(); g.restart_practice()
    blocks = render(g, "GUIDE", None)["blocks"]
    page = next(b for b in blocks if b["type"] == "tabs")["tabs"][0]["blocks"]
    st = guided.current(g.career)
    shown = json.dumps([b for b in page if b["type"] != "fold"])
    assert st.look_for[0] in shown
    assert not any(x in shown for x in st.look_for[1:]), "the whole list is back on screen"
    folds = [b for b in page if b["type"] == "fold"]
    assert folds and all(b.get("closed") for b in folds)
    assert all(x in json.dumps(folds) for x in [*st.look_for[1:], *st.commands])

    g.call(guided.CASE_ID, "ebitda", ["150"])
    types = [b["type"] for b in render(g, "GUIDE", None)["blocks"]]
    assert types[0] == "guide" and types.index("table") < types.index("tabs"), \
        "the committee's read is not above the brief"
    g.exit_practice()


# ------------------------------------------------------------------ one step at a time
def test_the_corner_card_and_guide_never_show_a_step_before_it_is_reached():
    """Ferrance hands over the guided case a step at a time: neither the strip the corner
    card reads nor the GUIDE screen names a step the player has not reached yet."""
    from web.terminal import render
    g = _game()
    g.enter_practice(); g.restart_practice()
    seen = []

    def probe(g_, stage):
        st = guided.current(g_.career)
        if st is None:
            return
        i = guided.SCRIPT.index(st)
        if seen and seen[-1] == i:
            return
        seen.append(i)
        strip = json.dumps(guided.strip(g_.career))
        page = json.dumps(render(g_, "GUIDE", None))
        assert st.title in strip and st.title in page
        for later in guided.SCRIPT[i + 1:]:
            assert later.title not in strip, (st.key, later.key, "strip")
            assert later.title not in page, (st.key, later.key, "GUIDE")
            assert later.brief not in strip and later.brief not in page

    _walk_game(g, probe)
    assert len(seen) == len(guided.SCRIPT), "not every step was handed over"
    g.exit_practice()


def test_the_strip_carries_what_the_corner_card_needs():
    g = _game()
    g.enter_practice(); g.restart_practice()
    s = guided.strip(g.career)
    for k in ("key", "n", "of", "brief", "part", "parts", "prev", "look"):
        assert k in s, k
    assert s["n"] == 1 and s["of"] == len(guided.SCRIPT) and s["prev"] == ""
    from career.floor import COLLEAGUES
    assert s["look"] == COLLEAGUES["ferrance"].look, "the portrait is not Ferrance's"
    g.act(guided.CASE_ID, "screen"); g.view("DES", guided.CASE_ID)
    s2 = guided.strip(g.career)
    assert s2["n"] == 2 and s2["prev"] == guided.SCRIPT[0].done
    g.exit_practice()


def test_the_guide_block_is_said_from_the_corner():
    from pathlib import Path
    html = (Path(__file__).resolve().parents[1] / "web" / "index.html").read_text()
    assert "b.type==='guide') COACH.feed(b)" in html
    assert 'id="coach"' in html and "COACH.init()" in html


# ------------------------------------------------------------------ a blank page
def test_nothing_is_on_the_desk_until_she_has_brought_it_in():
    """A new analyst starts with a blank page: screens, keys, HELP and the work list show
    only what the steps reached so far have brought in."""
    from web.terminal import fkeys, render
    g = _game()
    g.enter_practice(); g.restart_practice()
    c, cid = g.career, guided.CASE_ID
    early = render(g, "CAP", cid)
    assert early.get("locked") and "NOT YET" in json.dumps(early)
    g.view("CAP", cid)
    assert "CAP" not in c.guide["seen"], "a screen not brought in counted as read"
    assert fkeys(g) == ["GUIDE", "ACT", "DES"]
    assert '"CAP"' not in json.dumps(render(g, "HELP", None))
    act = render(g, "ACT", cid)
    rows = next(b for b in act["blocks"] if b["type"] == "table")["rows"]
    assert len(rows) == 1 and "Screen" in rows[0][1][0], rows
    assert len(act["act_keys"]) > 1 and sum(k is not None for k in act["act_keys"]) == 1
    assert "EXCEL" not in json.dumps(act), "the drills arrived before the steps did"

    g.act(cid, "screen"); g.view("DES", cid)
    assert guided.current(c).key == "s1"
    assert {"FIL", "SU"} <= set(fkeys(g))
    assert "NOT YET" not in json.dumps(render(g, "FIL", cid))
    assert "NOT YET" in json.dumps(render(g, "QA", cid))
    g.exit_practice()
    assert "NOT YET" not in json.dumps(render(g, "CAP", "CALD")), "the desk is gated"


def test_every_screen_she_brings_in_is_taught_section_by_section():
    from web.terminal import render
    g = _game()
    g.enter_practice(); g.restart_practice()
    taught: dict[str, int] = {}
    screens = {fn for st in guided.SCRIPT for fn in st.opens} | {"SCRN", "GUIDE"}
    assert screens <= set(guided.LESSONS), screens - set(guided.LESSONS)

    def probe(g_, stage):
        for fn in screens:
            out = render(g_, fn, guided.CASE_ID)
            if out.get("locked"):
                continue
            ls = out.get("lessons") or []
            taught[fn] = max(taught.get(fn, 0), len(ls))
            for ln in ls:
                b = out["blocks"][ln["block"]]
                assert b["type"] != "guide"
                if ln["tab"] is not None:
                    assert b["type"] == "tabs" and ln["tab"] < len(b["tabs"])

    _walk_game(g, probe)
    for fn in screens:
        assert taught.get(fn) == len(guided.LESSONS[fn]), \
            (fn, taught.get(fn), "a lesson found no section to sit on")
    g.exit_practice()


def test_once_she_has_been_through_a_screen_it_opens_whole():
    from web.terminal import render
    g = _game()
    g.enter_practice(); g.restart_practice()
    assert render(g, "GUIDE", None).get("lessons")
    g.toured("GUIDE")
    assert not render(g, "GUIDE", None).get("lessons")
    again = guided.PracticeCareer.from_dict(g.career.to_dict())
    assert guided.toured(again, "GUIDE"), "the save forgot she had been through it"
    g.exit_practice()
    assert not render(g, "SCRN", None).get("lessons"), "the desk is taught like practice"


def test_her_lessons_carry_no_answer_and_keep_the_house_style():
    for fn, ls in guided.LESSONS.items():
        for ln in ls:
            blob = ln.title + "\n" + ln.text
            assert not _leaks(blob), (fn, ln.title, _leaks(blob))
            assert "!" not in blob, (fn, ln.title)
            assert len(ln.text) < 420, (fn, ln.title, "a lesson is a few sentences")


def test_the_page_builds_the_screen_through_her_lesson():
    from pathlib import Path
    html = (Path(__file__).resolve().parents[1] / "web" / "index.html").read_text()
    assert "LESSON.html(d)" in html and "LESSON.after()" in html
    assert "action: 'toured'" in html


# ------------------------------------------------------------------ the Excel comes first
def test_profitability_asks_for_the_excel_tabs_before_the_ebitda_call():
    """Vinh, 12 December 2026, the third time of asking: Calderon asked for CALL EBITDA
    before any Excel. Gatto builds the adjusted income statement, then states the figure
    (ch. 7, pp. 191, 200). A call typed early is kept, but the step waits for the tabs."""
    import web.server as S
    g = S.Game()
    g.enter_practice()
    cid = guided.CASE_ID
    for key, fn in (("screen", "DES"), ("filings", "SU"), ("industry", "QA")):
        assert g.act(cid, key)["ok"]
        g.view(fn, cid)
    g.view("FA", cid)
    st = guided.current(g.career)
    assert st.key == "s3a"
    assert guided.next_command(g.career, st) == "XL 1"
    assert "Excel" in guided.strip(g.career)["line"]
    assert "CALL EBITDA" not in guided.strip(g.career)["line"]
    assert g.call(cid, "ebitda", ["123"])["ok"]
    assert guided.current(g.career).key == "s3a", "the call moved on with no tab behind it"
    for key in ("ltm", "fin"):
        for action in ("export", "submit"):
            assert g.drill(cid, key, action)["ok"]
    assert guided.current(g.career).key == "s3b"


def test_every_call_in_the_script_comes_after_the_tab_it_stands_on():
    pairs = {"call:ebitda": ("xl:ltm", "xl:fin"), "call:ev": ("xl:val",),
             "call:fulcrum": ("xl:wf",)}
    for st in guided.SCRIPT:
        for call, tabs in pairs.items():
            if call in st.needs:
                for tab in tabs:
                    assert tab in st.needs and st.needs.index(tab) < st.needs.index(call), (
                        st.key, call, tab)


def test_the_send_off_congratulates_and_sums_up_the_players_own_run():
    """At the end Ferrance said only 'That is the whole process, once': no well done, no
    word on how the run went (Vinh, 12 December 2026)."""
    from career import guided
    c = guided.PracticeCareer()
    c.verdicts[guided.CASE_ID] = {"score": 70, "findings": [
        {"key": "fulcrum", "label": "The fulcrum", "ok": True},
        {"key": "ebitda", "label": "Your EBITDA", "ok": True},
        {"key": "ev", "label": "Your valuation range", "ok": False}]}
    c.book.closed[guided.CASE_ID] = {"legs": [{"pnl": 1.25}], "pnl": 1.25}
    line = guided.send_off(c)
    assert line.startswith("Well done.")
    assert "scored 70%: 2 of 3 held, and you were wrong on your valuation range." in line
    assert "The position made +$1.2M." in line or "The position made +$1.3M." in line
    assert "ready for the desk" in line
    c.book.closed[guided.CASE_ID] = {"legs": [{"pnl": -0.4}], "pnl": -0.4}
    assert "The position lost $0.4M." in guided.send_off(c)
    c.book.closed[guided.CASE_ID] = {"legs": [], "pnl": 0.0}
    assert "You took no position" in guided.send_off(c)
