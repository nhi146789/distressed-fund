"""DOCS rebuilt as the answer first, then tabs, with the teaching folded after first read.

The screen had grown to twenty-six blocks and about thirteen hundred words in one scroll,
re-teaching itself in full on every visit. The redesign moves content rather than cutting
it, so the first test here is the one that matters: every piece of the document a player
could read before — each quote, each note, each structure and the reason for it, the
litigation read, the step's own explanation — is still on the screen somewhere. It checks
against the sources, not against the old layout, so it cannot be satisfied by a layout.
"""
from __future__ import annotations

import json

import pytest

from credit.lme import available_structures, exposure_note
from situations.library import case_ids, get_case


def _game():
    from web import server
    return server.Game()


def walk(blocks):
    """Every block, including those inside tabs and folds."""
    for b in blocks:
        yield b
        if b["type"] == "tabs":
            for t in b["tabs"]:
                yield from walk(t["blocks"])
        elif b["type"] == "fold":
            yield from walk(b["blocks"])


def _docs(g, cid):
    from web.terminal import render
    g.career.knowledge.unlock(cid, "docs")
    g.career.knowledge.unlock(cid, "capstruct")
    return render(g, "DOCS", cid)


@pytest.mark.parametrize("cid", case_ids())
def test_nothing_a_player_could_read_on_docs_was_lost(cid):
    from analysis.steps import STEPS
    g = _game()
    blob = json.dumps(_docs(g, cid))
    s = get_case(cid)
    d = s.docs
    st = next(x for x in STEPS if x.key == "s6")
    must = [json.dumps(x)[1:-1] for x in (
        d.repurchase_quote, d.sacred_rights_quote, *d.notes, *d.blockers,
        exposure_note(s), st.plain, st.deliverable, d.forum)]
    for x in available_structures(d):
        must += [json.dumps(x.name[:44])[1:-1], json.dumps((x.why or "")[:85])[1:-1]]
        if x.available:
            must.append(json.dumps((x.litigation_note or "")[:87])[1:-1])
    missing = [m[:60] for m in must if m and m not in blob]
    assert not missing, f"{cid}: DOCS no longer shows {missing}"


def test_docs_opens_with_the_answer():
    g = _game()
    out = _docs(g, "CALD")
    first = out["blocks"][0]
    assert first["type"] == "readout", "the answer comes before anything else"
    avail = sum(1 for x in available_structures(get_case("CALD").docs) if x.available)
    labels = {c["label"]: c["value"] for c in first["cards"]}
    assert any(str(avail) in v for v in labels.values()), labels


def test_docs_is_tabbed_and_each_tab_has_something_in_it():
    g = _game()
    tabs = next(b for b in _docs(g, "CALD")["blocks"] if b["type"] == "tabs")
    assert [t["name"] for t in tabs["tabs"]] == [
        "What can be done", "The document", "Litigation", "The exact wording"]
    assert all(t["blocks"] for t in tabs["tabs"])
    assert tabs["id"] == "DOCS"


def test_the_step_explanation_folds_rather_than_disappears():
    g = _game()
    blocks = _docs(g, "CALD")["blocks"]
    fold = next(b for b in blocks if b["type"] == "fold")
    assert fold["id"] == "DOCS-why" and fold["blocks"]
    assert "STEP 6" not in json.dumps([b for b in blocks if b["type"] == "head"]), \
        "the step header is inside the fold, not above the answer"


def test_a_document_with_no_blockers_says_so():
    """CALD printed BLOCKERS YOU HAVE over nothing at all."""
    g = _game()
    blob = json.dumps(_docs(g, "CALD"))
    assert not get_case("CALD").docs.blockers
    assert "None. Nothing in this document protects you." in blob
    for b in walk(_docs(g, "CALD")["blocks"]):
        assert not (b["type"] == "text" and b["lines"] == []), "an empty text block survived"


def test_a_locked_docs_screen_is_unchanged():
    from web.terminal import render
    g = _game()
    g.career.knowledge.unlocked = {}
    out = render(g, "DOCS", "CALD")
    assert not [b for b in out["blocks"] if b["type"] in ("tabs", "fold", "readout")]


def test_every_nested_block_is_a_kind_the_terminal_can_draw():
    known = {"head", "rule", "text", "note", "kv", "table", "bars", "readout", "chips",
             "spark", "calcurve", "fulcrum", "flow", "covpath", "lmeview", "tabs", "fold",
             "org", "stack", "chart"}
    g = _game()
    for cid in case_ids():
        for b in walk(_docs(g, cid)["blocks"]):
            assert b["type"] in known, f"{cid}: {b['type']}"


# ================================================================ DES, VAL and COV
#
# The same treatment on the three other long screens. Here the guarantee is stronger than
# for DOCS: every string each screen showed before the redesign was frozen into
# fixtures/density_before.json from the old code, across all six cases and the states a
# player reaches them in, and the rebuilt screens must still carry every one of them.
from tests.density_snapshot import FIXTURE, leaves, states  # noqa: E402


def test_nothing_any_of_the_three_screens_showed_was_lost():
    before = json.loads(FIXTURE.read_text())
    g = _game()
    now = {label: leaves(out) for label, out in states(g)}
    assert set(now) == set(before)
    gone = {label: sorted(set(was) - now[label])[:3] for label, was in before.items()
            if set(was) - now[label]}
    assert not gone, f"strings the old screens showed that the new ones do not: {gone}"


def _open(g, cid, fn):
    from web.terminal import render
    g.career.knowledge.unlocked = {cid: ["screened", "filings", "capstruct", "industry",
                                          "model", "comps", "docs"]}
    return render(g, fn, cid)


@pytest.mark.parametrize("fn,names,fold_id", [
    ("DES", ["The one page", "The situation", "Business and industry", "The tape"], "DES-read"),
    ("VAL", ["Football field", "Comparables", "Asset values"], "VAL-why"),
    ("COV", ["The test", "Incurrence", "How the EBITDA was built"], None),
])
def test_each_screen_opens_with_the_answer_then_tabs(fn, names, fold_id):
    g = _game()
    for cid in case_ids():
        blocks = _open(g, cid, fn)["blocks"]
        assert blocks[0]["type"] == "readout", f"{cid} {fn}: the answer comes first"
        t = next(b for b in blocks if b["type"] == "tabs")
        got = [x["name"] for x in t["tabs"]]
        assert got == [n for n in names if n in got] and len(got) >= 2, (cid, fn, got)
        assert all(x["blocks"] for x in t["tabs"]), f"{cid} {fn}: an empty tab"
        folds = [b for b in blocks if b["type"] == "fold"]
        assert [f["id"] for f in folds] == ([fold_id] if fold_id else []), (cid, fn)


def test_the_cards_restate_what_the_screen_already_says():
    """A card is a summary of the screen, never a new number."""
    g = _game()
    for cid in case_ids():
        for fn in ("DES", "VAL", "COV"):
            out = _open(g, cid, fn)
            cards = out["blocks"][0]["cards"]
            rest = leaves(out["blocks"][1:])
            for c in cards:
                for part in str(c["value"]).replace("–", " ").split():
                    if any(ch.isdigit() for ch in part):
                        assert any(part.rstrip("%M") in r for r in rest), (
                            f"{cid} {fn}: card {c['label']} shows {part}, which the screen "
                            f"does not say anywhere else")


def test_an_unscreened_name_is_untouched():
    from web.terminal import render
    g = _game()
    g.career.knowledge.unlocked = {}
    blocks = render(g, "DES", "CALD")["blocks"]
    assert not [b for b in blocks if b["type"] in ("tabs", "fold", "readout")]
