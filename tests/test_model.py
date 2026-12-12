"""One model per name, a tab per step, and calls that stand on it (design note parts 1-3).

What is held here, each the reason the feature is safe:

1. The model is one workbook, its tabs in the order the steps reach them, and `XL n` is the
   tab's place in it. A drill that declines a name has no tab.
2. The cross-tab links point at the cells they say they do: read from the target tab's own
   label, so a drill that moves a row cannot leave a link pointing at the wrong line.
3. The game never rewrites a workbook: the model is written once, whole; an old per-drill
   file keeps being the one graded.
4. Nothing in the model comes from the resolution (the waterfall's test value used to).
5. A call can come from the player's own submitted tab, the screens say whose EBITDA they
   run on, and the committee notices a call that argues with the analyst's own model, at
   no cost to size when there is simply no model behind it.
"""
from __future__ import annotations

import ast
import inspect
import re

import pytest
from openpyxl import load_workbook

from career import own_model
from career.judgement import Calls, review
from drills import ALL
from drills import core as dc
from drills import model as dm
from drills.handoff import drill_no
from situations.library import get_case

CASE = get_case("CALD")


def _strip_docstrings(src: str) -> str:
    tree = ast.parse(src)
    for node in ast.walk(tree):
        if isinstance(node, (ast.Module, ast.FunctionDef, ast.ClassDef)) and node.body and \
                isinstance(node.body[0], ast.Expr) and isinstance(node.body[0].value, ast.Constant):
            node.body = node.body[1:] or [ast.Pass()]
    return ast.unparse(tree)


# ------------------------------------------------------------------ 1. one workbook
def test_the_tabs_are_in_step_order_and_xl_numbers_them():
    assert [k for k, _ in dm.TABS] == list(ALL)
    steps = [st for _, st in dm.TABS]
    order = ["3(a)", "3(b)", "3(c)", "4", "5"]
    assert steps == sorted(steps, key=order.index)
    for i, key in enumerate(ALL, 1):
        assert drill_no(key) == i


def test_the_model_has_a_read_me_and_a_tab_for_every_drill_that_fits():
    wb = dm.build(CASE)
    want = [ALL[k].sheet for k in dm.tabs_for(CASE)]
    assert wb.sheetnames == ["Read me"] + want
    readme = " ".join(str(c.value) for row in wb["Read me"].iter_rows() for c in row if c.value)
    for k in dm.tabs_for(CASE):
        assert f"XL {drill_no(k)}" in readme and ALL[k].sheet in readme


def test_a_drill_that_declines_a_name_has_no_tab():
    from situations.library import CASES
    declined = [(s, k) for s in CASES for k in ALL if ALL[k].why_not(s)]
    assert declined, "no authored name declines a drill; the test proves nothing"
    s, k = declined[0]
    assert ALL[k].sheet not in dm.build(s).sheetnames


# ------------------------------------------------------------------ 2. the links
def _target(wb, formula):
    m = re.match(r"='([^']+)'!\$?([A-Z]+)\$?(\d+)", formula)
    assert m, formula
    sheet, _col, row = m.group(1), m.group(2), int(m.group(3))
    return sheet, wb[sheet].cell(row=row, column=1).value


@pytest.mark.parametrize("cid", ["CALD", "HALC", "PINE"])
def test_every_link_points_at_the_line_it_says(cid):
    s = get_case(cid)
    wb = dm.build(s)
    got = dm.links(s, set(dm.tabs_for(s)))
    assert got, "no links: the tabs are not a chain"
    want_label = {"Three statement": "Your defensible EBITDA", "Valuation": "Midpoint"}
    for sheet, row, col, formula, _says in got:
        cell = wb[sheet].cell(row=row, column=col)
        assert cell.value == formula
        src_sheet, label = _target(wb, formula)
        assert str(label).strip().startswith(want_label[src_sheet]), (sheet, row, label)


def test_the_forecast_valuation_and_waterfall_start_from_your_own_tabs():
    from drills import debt, valuation, waterfall
    wb = dm.build(CASE)
    ebitda = [wb[debt.SHEET].cell(row=debt.R["ebitda"], column=c).value for c in debt.YR]
    assert all(isinstance(v, str) and "'Three statement'" in v for v in ebitda)
    assert "'Three statement'" in wb[valuation.SHEET].cell(row=valuation.R["yours"], column=3).value
    assert "'Valuation'" in wb[waterfall.SHEET].cell(row=waterfall.R["ev"], column=3).value
    assert wb.calculation.fullCalcOnLoad


# ------------------------------------------------------------------ 3. never rewritten
def test_the_model_is_written_once_and_never_again(tmp_path):
    p, fresh = dc.workbook_for(ALL["ltm"], CASE, tmp_path)
    assert fresh and p == dm.model_path(CASE, tmp_path)
    wb = load_workbook(p)
    wb["LTM build"]["C5"] = 123.4
    wb.save(p)
    before = p.read_bytes()
    for key in ALL:
        q, fresh = dc.workbook_for(ALL[key], CASE, tmp_path)
        assert q == p and not fresh
    assert p.read_bytes() == before
    with pytest.raises(FileExistsError):
        dm.export(CASE, tmp_path)


def test_an_old_per_drill_file_keeps_being_the_one_graded(tmp_path):
    old = dc.export(ALL["fin"], CASE, tmp_path)
    assert dc.path_for(CASE, ALL["fin"], tmp_path) == old
    assert dc.path_for(CASE, ALL["ltm"], tmp_path) == dm.model_path(CASE, tmp_path)
    p, fresh = dc.workbook_for(ALL["fin"], CASE, tmp_path)
    assert p == old and not fresh


def test_every_tab_of_the_model_grades_on_its_own(tmp_path):
    p, _ = dc.workbook_for(ALL["ltm"], CASE, tmp_path)
    for key in dm.tabs_for(CASE):
        r = dc.grade(ALL[key], CASE, p)
        assert not r.error, (key, r.error)
        assert r.total > 0 and not r.passed


# ------------------------------------------------------------------ 4. no resolution
def test_the_model_reads_nothing_from_the_resolution():
    src = _strip_docstrings(inspect.getsource(dm))
    assert "hidden" not in src
    from drills import waterfall
    hidden_test_value = round(float(CASE.hidden.ev_at_resolution) * 0.92, 0)
    cell = dm.build(CASE)[waterfall.SHEET].cell(row=waterfall.R["ev"], column=3).value
    assert cell != hidden_test_value and isinstance(cell, str)


# ------------------------------------------------------------------ 5. calls on your model
def _hand_in(c, s, base, values):
    """A player's model as Excel saved it: write the cached figures into the tabs, and
    record the tabs as submitted."""
    from drills import handoff
    p, _ = dc.workbook_for(ALL["fin"], s, base)
    wb = load_workbook(p)
    for name, v in values.items():
        drill, text, cols, _kind = handoff.CELLS[name]
        ws = wb[ALL[drill].sheet]
        row = next(r[0].row for r in ws.iter_rows(min_col=1, max_col=1)
                   if isinstance(r[0].value, str) and r[0].value.strip().startswith(text))
        ws.cell(row=row, column=cols[0], value=v)
        c.drills.setdefault(s.id, {})[drill] = {"score": 1, "total": 2, "pct": 50,
                                                "passed": False, "day": 0, "attempts": 1}
    wb.save(p)


def _practice_game():
    """A practice campaign from the top, with no workbooks left by another test."""
    import shutil
    import web.server as S
    from career import guided
    shutil.rmtree(guided.practice_models_dir(), ignore_errors=True)
    g = S.Game()
    g.enter_practice()
    g.restart_practice()
    g.career.drills.pop(guided.CASE_ID, None)
    return g


def test_figures_come_only_from_tabs_handed_in():
    from career import guided
    g = _practice_game()
    c, s = g.career, get_case(guided.CASE_ID)
    assert own_model.figures(c, s) == {}
    _hand_in(c, s, guided.practice_models_dir(), {"ebitda": 121.5})
    assert own_model.figures(c, s) == {"ebitda": 121.5}
    del c.drills[s.id]["fin"]
    assert own_model.figures(c, s) == {}, "a tab not handed in was read"


def test_call_ebitda_with_no_figure_takes_your_tab_and_refuses_without_one():
    from career import guided
    g = _practice_game()
    c, cid = g.career, guided.CASE_ID
    r = g.call(cid, "ebitda", [])
    assert not r["ok"] and "XL 2 SUBMIT" in r["msg"]
    _hand_in(c, get_case(cid), guided.practice_models_dir(), {"ebitda": 121.5})
    assert g.call(cid, "ebitda", [])["ok"]
    assert Calls.from_dict(c.calls[cid]).ebitda == 121.5
    assert g.call(cid, "ebitda", ["130"])["ok"]
    assert Calls.from_dict(c.calls[cid]).ebitda == 130.0, "a typed figure must overwrite"


def test_call_ev_takes_your_valuation_tab_with_the_confidence_you_state():
    from career import guided
    g = _practice_game()
    c, cid = g.career, guided.CASE_ID
    _hand_in(c, get_case(cid), guided.practice_models_dir(), {"ev_low": 700.0, "ev_high": 900.0})
    assert g.call(cid, "ev", ["80"])["ok"]
    k = Calls.from_dict(c.calls[cid])
    assert (k.ev_low, k.ev_high, k.ev_conf) == (700.0, 900.0, 80)


def test_the_committee_notices_a_call_that_argues_with_your_own_model():
    s = CASE
    k = Calls(ebitda=150.0, ev_low=700.0, ev_high=900.0)
    has = lambda *_: False
    f = {x.key: x for x in review(s, k, has, {"ebitda": 120.0})[0]}["model"]
    assert f.ok is False and "150" in f.detail and "120" in f.detail and f.weight > 0
    f = {x.key: x for x in review(s, k, has, {"ebitda": 150.4})[0]}["model"]
    assert f.ok is True
    f = {x.key: x for x in review(s, k, has, {})[0]}["model"]
    assert f.ok is None and "no model" in f.detail
    # A caller that did not read the model adds nothing.
    assert "model" not in {x.key for x in review(s, k, has)[0]}


def test_no_model_behind_the_memo_costs_size_nothing():
    s = CASE
    k = Calls(ebitda=120.0, ev_low=700.0, ev_high=900.0)
    has = lambda *_: True
    assert review(s, k, has, {})[1] == review(s, k, has)[1]


def _desk_game():
    """The real campaign (sandboxed by conftest), where every screen is open."""
    import web.server as S
    return S.Game()


def test_forecast_starts_from_your_call_and_says_so():
    """Anchored to `forecast()` run on its own, not to the screen."""
    from analysis.metrics import ForecastAssumptions, forecast
    from web.terminal import render
    g = _desk_game()
    c, cid, s = g.career, CASE.id, CASE
    c.knowledge.unlock(cid, "model")
    c.calls[cid] = Calls(ebitda=117.0).to_dict()
    want = forecast(s, ForecastAssumptions(years=3, revenue_growth=-0.01, margin_change=0.0),
                    ebitda=117.0)
    blob = str(render(g, "FCST", cid))
    assert f"{want['EBITDA'].iloc[0]:,.0f}" in blob
    assert "the EBITDA you called, 117" in blob
    c.calls[cid] = Calls().to_dict()
    assert "management's adjusted EBITDA" in str(render(g, "FCST", cid))


def test_the_memo_shows_your_call_beside_your_model():
    from web.terminal import render
    g = _desk_game()
    c, cid = g.career, CASE.id
    _hand_in(c, CASE, None, {"ebitda": 121.5})
    c.calls[cid] = Calls(ebitda=130.0).to_dict()
    blob = str(render(g, "MEMO", cid))
    assert "your model: 122" in blob or "your model: 121" in blob
