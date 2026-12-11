"""The MD beside the workbook (drills/coach.py) and the Excel link (web/server.py `drill`).

What has to hold:
- every source pointer names a section the filing really prints, on an authored and a
  generated name, and screens that exist;
- the exported sheet carries her pointer on every input row, with no figure in it;
- coaching raises one thing, a gate first, gets more specific each time, and never quotes
  the grader's expected value;
- a check records nothing; XL never rewrites a workbook that exists; SUBMIT records.
"""
from __future__ import annotations

import re

import pytest
from openpyxl import load_workbook

from drills import ALL
from drills import coach as C
from drills.core import export, grade
from drills.ltm import R as LR, SHEET as LSHEET
from situations.filing import annual_report, quarterly_report
from situations.library import get_case

CASE = get_case("CALD")
FIGURE = re.compile(r"\d+\.\d|\d{3,}")      # "Note 4", "10-K" are fine; 162.1 or 540 are not


def _generated():
    from career.world import World, _index
    w = World()
    return next(iter(_index(w.seed, w.n_proc).values()))


@pytest.mark.parametrize("s", [CASE, _generated()], ids=["authored", "generated"])
def test_every_source_names_a_section_the_filing_prints_and_a_screen_that_exists(s):
    from web.terminal import SCREENS
    heads = {"10-K": {x.heading for x in annual_report(s).sections},
             "10-Q": {x.heading for x in quarterly_report(s, 1).sections}}
    for dk, rows in C.SOURCES.items():
        R = C._rows(dk)
        for row, so in rows.items():
            assert row in R, (dk, row)
            assert all(sc in SCREENS for sc in so.screens), (dk, row, so.screens)
            if so.form == C.DERIVED:
                continue
            assert so.section in heads[so.form], (dk, row, so.form, so.section)


def test_every_check_has_a_source():
    for dk in C.SOURCES:
        for ch in ALL[dk].checks(CASE):
            assert C.source_for(dk, ch.key) is not None, (dk, ch.key)


def test_the_exported_sheet_carries_her_pointer_on_every_input_row_and_no_figure(tmp_path,
                                                                                 monkeypatch):
    import drills.core as core
    monkeypatch.setattr(core, "MODELS_DIR", tmp_path)
    ws = load_workbook(export(ALL["ltm"], CASE))[LSHEET]
    for row, so in C.SOURCES["ltm"].items():
        cm = ws.cell(row=LR[row], column=1).comment
        assert cm is not None, row
        assert so.where() in cm.text and C.MD == cm.author
        assert not FIGURE.search(cm.text), cm.text


def test_coaching_takes_a_gate_first_and_gets_more_specific_without_quoting_a_figure(tmp_path,
                                                                                    monkeypatch):
    import drills.core as core
    monkeypatch.setattr(core, "MODELS_DIR", tmp_path)
    r = grade(ALL["ltm"], CASE, export(ALL["ltm"], CASE))   # empty: everything fails
    tries: dict[str, int] = {}
    lines = []
    for _ in range(4):
        line, ck, tier = C.coach("ltm", r, tries)
        tries[ck] = tries.get(ck, 0) + 1
        lines.append((line, ck, tier))
    first = next(m for m in r.marks if m.key == lines[0][1])
    assert first.gate and first.weight == max(m.weight for m in r.marks if m.gate)
    assert [t for _l, _c, t in lines] == [1, 2, 3, 3]
    assert C.source_for("ltm", first.key).where() in lines[1][0]
    assert first.teaches in lines[2][0]
    for line, _c, _t in lines:
        assert not FIGURE.search(line), line
        assert first.detail not in line


def test_a_clean_result_has_nothing_to_say():
    from types import SimpleNamespace as NS
    assert C.coach("ltm", NS(marks=[NS(ok=True)]))[0] == ""


def test_check_records_nothing_xl_never_rewrites_and_submit_records(tmp_path, monkeypatch):
    import drills.core as core
    from web import server
    from tests.test_extraction_drills import _fill_ltm
    monkeypatch.setattr(core, "MODELS_DIR", tmp_path)
    g = server.Game()
    g.models_dir = None
    assert g.drill("CALD", "ltm", "export")["ok"]
    p = core.path_for(CASE, ALL["ltm"])
    _fill_ltm(CASE, p)
    built = p.read_bytes()

    again = g.drill("CALD", "ltm", "export")
    assert again["ok"] and "Opened" in again["msg"]
    assert p.read_bytes() == built, "XL rewrote a workbook the player had built"
    assert g.drill("CALD", "ltm", "stat")["mtime"] == p.stat().st_mtime

    before = dict(g.career.drills.get("CALD", {}))
    hours = g.career.clock.hours_used if hasattr(g.career.clock, "hours_used") else None
    chk = g.drill("CALD", "ltm", "check")
    assert chk["ok"] and "not recorded" in chk["msg"]
    assert g.career.drills.get("CALD", {}) == before
    if hours is not None:
        assert g.career.clock.hours_used == hours

    sub = g.drill("CALD", "ltm", "grade")
    assert sub["ok"] and g.career.drills["CALD"]["ltm"]["pct"] == sub["pct"]


def test_the_xl_screen_and_help_name_check_and_submit(tmp_path, monkeypatch):
    import json
    import drills.core as core
    from web import server
    from web.terminal import render
    monkeypatch.setattr(core, "MODELS_DIR", tmp_path)
    g = server.Game()
    blob = json.dumps(render(g, "XL", "CALD")) + json.dumps(render(g, "HELP", "CALD"))
    assert "XL 1 SUBMIT" in blob and "XL 1 CHECK" in blob
