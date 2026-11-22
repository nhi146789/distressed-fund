"""The before-and-after picture on DOCS: what a transaction does to the waterfall.

It is held to the standard every drawn thing here is held to. The "before" is the waterfall
the WF screen already draws, so the two can never disagree; the "after" conserves value;
a holdout never does better than a participant holding the same paper; nothing is drawn
that the document does not permit; and the picture is built from public inputs only, so
it cannot become an answer key.
"""
from __future__ import annotations

import ast
import inspect
import json

import pytest

import analysis.lme_view as LV
from analysis.lme_view import not_drawn, scenarios
from analysis.metrics import market_implied_ev, recovery_at
from credit.lme import available_structures
from situations.library import case_ids, get_case
from tests.test_density import walk


def _universe():
    from career.world import World
    from situations.library import register
    w = World(n_proc=48)
    register(w.case(l.case_id) for l in w.schedule())
    return [get_case(l.case_id) for l in w.schedule()]


UNIVERSE = _universe()


def test_before_is_exactly_the_waterfall_the_wf_screen_draws():
    for s in UNIVERSE:
        ev = market_implied_ev(s)
        wf = recovery_at(s, ev)
        want = {str(r["claim"]): round(float(r["recovery_pct"]), 1)
                for _, r in wf.iterrows() if r["claim"] != "Equity"}
        for sc in scenarios(s, ev):
            got = {b.name: b.pct for b in sc.before}
            assert got == want, f"{s.id} {sc.key}: before {got} vs WF {want}"


def test_nothing_is_drawn_that_the_document_forbids():
    for s in UNIVERSE:
        allowed = {x.key for x in available_structures(s.docs) if x.available}
        drawn = {sc.key for sc in scenarios(s, market_implied_ev(s))}
        assert drawn <= allowed, f"{s.id} draws {drawn - allowed}, which its document blocks"
    assert not scenarios(get_case("NRTH"), 800.0), "Northwind's document blocks everything"
    assert not scenarios(get_case("MERI"), 700.0)


def test_value_is_conserved_after_the_transaction():
    """Paid after, plus what walked out, never exceeds what the estate held."""
    for s in UNIVERSE:
        ev = market_implied_ev(s)
        avail = ev + max(s.ltm.cash, 0.0)
        for sc in scenarios(s, ev):
            paid = sum(b.amount * b.pct / 100 for b in sc.after)
            assert paid + sc.outside <= avail + 0.5, f"{s.id} {sc.key} pays out more than exists"


def test_a_holdout_never_beats_a_participant_holding_the_same_paper():
    for s in UNIVERSE:
        for sc in scenarios(s, market_implied_ev(s)):
            part = [b for b in sc.after if b.tag == "participant"]
            out = [b for b in sc.after if b.tag == "excluded"]
            for p in part:
                for x in out:
                    if p.origin == x.origin:
                        assert p.pct >= x.pct - 0.05, f"{s.id} {sc.key}: holdout beat the group"


def test_the_drop_down_takes_calderon_s_term_loan_out_of_the_money():
    """The lesson of the case, in its own terms: covered before, not after."""
    s = get_case("CALD")
    sc = next(x for x in scenarios(s, market_implied_ev(s)) if x.key == "dropdown")
    tl = {b.name: b.pct for b in sc.before}["Term Loan B"]
    after = {b.name: b.pct for b in sc.after}["Term Loan B"]
    assert tl >= 99.9 and after < 95, (tl, after)
    assert sc.outside == pytest.approx(s.docs.unrestricted_basket)


def test_every_available_structure_is_drawn_or_said_not_to_be():
    for s in UNIVERSE:
        allowed = {x.key for x in available_structures(s.docs) if x.available}
        drawn = {sc.key for sc in scenarios(s, market_implied_ev(s))}
        missing = allowed - drawn
        said = " ".join(not_drawn(s)).lower()
        for k in missing:
            assert ("double dip" if k == "double_dip" else k) in said, f"{s.id}: {k} vanished"


def test_the_picture_is_built_from_public_inputs_only():
    """Strip the docstrings and the comments; the code must never touch the resolution."""
    tree = ast.parse(inspect.getsource(LV))
    for node in ast.walk(tree):
        if isinstance(node, (ast.FunctionDef, ast.Module)) and ast.get_docstring(node):
            node.body = node.body[1:]
    code = ast.unparse(tree).lower()
    for word in ("hidden", "final_prices", "ev_at_resolution", "lme_truth", "fulcrum_truth",
                 "narrative", "path_label"):
        assert word not in code, f"lme_view reads {word}"


def _game(tmp_path, monkeypatch):
    from web import server
    return server.Game()


def test_docs_draws_it_at_the_market_then_at_your_own_value(tmp_path, monkeypatch):
    from web.terminal import render
    g = _game(tmp_path, monkeypatch)
    g.career.knowledge.unlock("CALD", "docs")
    blk = next(b for b in walk(render(g, "DOCS", "CALD")["blocks"]) if b["type"] == "lmeview")
    implied = market_implied_ev(get_case("CALD"), g.career.book)
    assert blk["ev"] == round(implied) and "market" in blk["basis"]
    assert {s["key"] for s in blk["scenarios"]} == {"dropdown", "uptier", "exchange"}

    g.call("CALD", "ev", ["600", "700", "80"])
    blk = next(b for b in walk(render(g, "DOCS", "CALD")["blocks"]) if b["type"] == "lmeview")
    assert blk["ev"] == 650 and "your" in blk["basis"]


def test_docs_never_carries_the_resolution(tmp_path, monkeypatch):
    from web.terminal import render
    g = _game(tmp_path, monkeypatch)
    for s in [get_case(c) for c in case_ids()]:
        g.career.knowledge.unlock(s.id, "docs")
        blob = json.dumps(render(g, "DOCS", s.id))
        for secret in (s.hidden.path_label, s.hidden.lesson[:60], s.hidden.narrative[:60]):
            assert secret not in blob, f"{s.id}: DOCS carries the answer"


def test_a_locked_docs_screen_draws_nothing(tmp_path, monkeypatch):
    from web.terminal import render
    g = _game(tmp_path, monkeypatch)
    g.career.knowledge.unlocked = {}
    assert not [b for b in walk(render(g, "DOCS", "CALD")["blocks"]) if b["type"] == "lmeview"]
