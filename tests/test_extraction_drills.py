"""The two extraction drills, graded against a correct model and then broken on purpose.

Same standard as the other three: a grader that has never been shown a right answer is
worse than no grader, because it marks confidently and wrongly. Each test here builds the
model the drill is asking for, asserts full marks, then breaks exactly one thing and
asserts the mark that claims to catch it does.
"""
from __future__ import annotations

from openpyxl import load_workbook
from openpyxl.utils import get_column_letter

from analysis.covenants import cap_for, schedule
from drills.core import export, grade
from drills.covenant import COLS, DRILL as COV, R as CR, SHEET as CSHEET, _primary
from drills.ltm import CQ, DRILL as LTM, R as LR, SHEET as LSHEET
from situations.library import get_case
from situations.reporting import quarters, run_rate
from tests.xlsx_fixture import add_formulas

CASE = get_case("CALD")
# The covenant drill is tested on a name whose add-back cap actually bites. On a loose
# document it never does, which is a true thing about that document and a useless test.
COV_CASE = get_case("HALC")


def _ref(row: int, col: int) -> str:
    return f"{get_column_letter(col)}{row}"


# --------------------------------------------------------------------------- LTM drill
def _fill_ltm(s, path, break_: str | None = None):
    """A correct LTM build, written as values with formulas injected where required."""
    qs = quarters(s)
    cur = [q for q in qs if q.fy == 0]
    pri = [q for q in qs if q.fy == -1]
    rr = run_rate(s)
    y = s.years[-1]
    net_debt = s.total_debt - y.cash

    wb = load_workbook(path)
    ws = wb[LSHEET]
    formulas: dict[str, str] = {}

    def put(row, col, value, formula=None):
        ws.cell(row=row, column=col, value=round(float(value), 4))
        if formula:
            formulas[_ref(row, col)] = formula

    for rowkey, periods, field in (("c_rev", cur, "revenue"),
                                   ("c_ebitda", cur, "ebitda"),
                                   ("c_adj", cur, "adjusted_ebitda"),
                                   ("p_rev", pri, "revenue"),
                                   ("p_ebitda", pri, "ebitda"),
                                   ("p_adj", pri, "adjusted_ebitda")):
        r = LR[rowkey]
        vals = [getattr(p, field) for p in periods]
        for i, key in enumerate(("q1", "q2", "q3")):
            put(r, CQ[key], vals[i])
        put(r, CQ["fy"], sum(vals))
        # The fourth quarter is the year less the nine months, and it is a formula.
        q4_formula = (f"={_ref(r, CQ['fy'])}-SUM({_ref(r, CQ['q1'])}:{_ref(r, CQ['q3'])})")
        if break_ == "q4_typed" and rowkey in ("c_rev", "c_ebitda", "p_ebitda"):
            put(r, CQ["q4"], vals[3])                     # typed, no formula
        else:
            put(r, CQ["q4"], vals[3], q4_formula)

    put(LR["q4_yoy"], 3, rr.q4_yoy / 100,
        f"={_ref(LR['c_ebitda'], CQ['q4'])}/{_ref(LR['p_ebitda'], CQ['q4'])}-1")
    put(LR["h2_cur"], 3, rr.h2_ebitda,
        f"=SUM({_ref(LR['c_ebitda'], CQ['q3'])}:{_ref(LR['c_ebitda'], CQ['q4'])})")
    put(LR["h2_pri"], 3, rr.h2_ebitda_ly,
        f"=SUM({_ref(LR['p_ebitda'], CQ['q3'])}:{_ref(LR['p_ebitda'], CQ['q4'])})")
    put(LR["h2_yoy"], 3, rr.h2_yoy / 100 + (0.10 if break_ == "rate_off" else 0.0),
        f"={_ref(LR['h2_cur'], 3)}/{_ref(LR['h2_pri'], 3)}-1")

    put(LR["rr_fy_adj"], 3, rr.fy_adjusted, f"={_ref(LR['c_adj'], CQ['fy'])}")
    implied = (rr.q4_adjusted * 4 if break_ == "annualised" else rr.implied_run_rate)
    put(LR["rr_implied"], 3, implied,
        f"={_ref(LR['rr_fy_adj'], 3)}*(1+{_ref(LR['h2_yoy'], 3)})")
    put(LR["rr_gap"], 3, implied / rr.fy_adjusted - 1,
        f"={_ref(LR['rr_implied'], 3)}/{_ref(LR['rr_fy_adj'], 3)}-1")

    put(LR["netdebt"], 3, net_debt)
    put(LR["lev_mgmt"], 3, net_debt / rr.fy_adjusted,
        f"={_ref(LR['netdebt'], 3)}/{_ref(LR['rr_fy_adj'], 3)}")
    put(LR["lev_rr"], 3, net_debt / implied + (0.4 if break_ == "lev_off" else 0.0),
        f"={_ref(LR['netdebt'], 3)}/{_ref(LR['rr_implied'], 3)}")

    wb.save(path)
    add_formulas(path, 2, formulas)      # sheet 1 is the Read me tab
    return path


def test_ltm_correct_model_scores_full():
    p = export(LTM, CASE)
    _fill_ltm(CASE, p)
    r = grade(LTM, CASE, p)
    assert r.score == r.total, [(m.key, m.detail) for m in r.marks if not m.ok]
    assert r.passed


def test_ltm_empty_workbook_scores_nothing():
    p = export(LTM, CASE)
    r = grade(LTM, CASE, p)
    assert r.score == 0 and not r.passed


def test_ltm_typed_fourth_quarter_fails_the_gate():
    p = export(LTM, CASE)
    _fill_ltm(CASE, p, break_="q4_typed")
    r = grade(LTM, CASE, p)
    mark = next(m for m in r.marks if m.key == "q4_derived")
    assert not mark.ok and mark.gate
    assert not r.passed, "every number right but the quarter typed in: still a fail"


def test_ltm_annualising_the_quarter_is_marked_wrong():
    """Q4 times four is the error the drill exists to prevent."""
    p = export(LTM, CASE)
    _fill_ltm(CASE, p, break_="annualised")
    r = grade(LTM, CASE, p)
    assert not next(m for m in r.marks if m.key == "implied").ok
    assert not next(m for m in r.marks if m.key == "lev_rr").ok


def test_ltm_rates_and_multiples_are_marked_to_their_own_scale():
    """near()'s default floor allows half a unit: fine for $M, but for a rate it passed
    anything from -75% to +25%, and half a turn of leverage on a 5.8x name."""
    for break_, key in (("rate_off", "h2_yoy"), ("lev_off", "lev_rr")):
        p = export(LTM, CASE)
        _fill_ltm(CASE, p, break_=break_)
        assert not next(m for m in grade(LTM, CASE, p).marks if m.key == key).ok, break_


def test_ltm_extraction_is_marked_against_the_filings():
    """A figure that is not in the document is wrong, however well it is used later."""
    p = export(LTM, CASE)
    _fill_ltm(CASE, p)
    wb = load_workbook(p)
    ws = wb[LSHEET]
    for key in ("q1", "q2", "q3"):
        ws.cell(row=LR["c_rev"], column=CQ[key], value=1.0)
    wb.save(p)
    r = grade(LTM, CASE, p)
    assert not next(m for m in r.marks if m.key == "c_rev").ok


# --------------------------------------------------------------------------- covenant drill
def _fill_cov(s, path, break_: str | None = None):
    cov = _primary(s)
    rows = schedule(s, cov).rows
    wb = load_workbook(path)
    ws = wb[CSHEET]
    formulas: dict[str, str] = {}

    def put(row, col, value, formula=None):
        ws.cell(row=row, column=col, value=round(float(value), 4))
        if formula:
            formulas[_ref(row, col)] = formula

    for i, r in enumerate(rows):
        c = COLS[i]
        put(CR["reported"], c, r.ltm_reported)
        put(CR["onetime"], c, r.ca.one_time)
        put(CR["runrate"], c, r.ca.run_rate_claimed)
        put(CR["uncapped"], c, r.ca.reported + r.ca.one_time + r.ca.run_rate_claimed,
            f"=SUM({_ref(CR['reported'], c)}:{_ref(CR['runrate'], c)})")
        cap = cap_for(s.docs)
        put(CR["cap"], c, cap * r.ca.value, f"={cap}*{_ref(CR['ca'], c)}")
        put(CR["disallowed"], c, r.ca.disallowed,
            f"=MAX(0,{_ref(CR['runrate'], c)}-{_ref(CR['cap'], c)})")
        ca_value = r.ca.value
        if break_ == "no_cap":
            ca_value = r.ca.reported + r.ca.one_time + r.ca.run_rate_claimed
        put(CR["ca"], c, ca_value,
            None if break_ == "ca_typed"
            else f"={_ref(CR['uncapped'], c)}-{_ref(CR['disallowed'], c)}")

        put(CR["netdebt"], c, r.net_debt)
        put(CR["actual"], c, r.net_debt / ca_value if ca_value else 99.0,
            f"={_ref(CR['netdebt'], c)}/{_ref(CR['ca'], c)}")
        level = rows[-1].level if break_ == "flat_level" else r.level
        put(CR["level"], c, level)
        put(CR["headroom"], c, (level - r.metric_value) / level if level else 0.0,
            f"=({_ref(CR['level'], c)}-{_ref(CR['actual'], c)})/{_ref(CR['level'], c)}")
        cushion = ca_value - (r.net_debt / level if level else 0.0)
        put(CR["cushion"], c, cushion,
            f"={_ref(CR['ca'], c)}-{_ref(CR['netdebt'], c)}/{_ref(CR['level'], c)}")
        put(CR["cushion_pct"], c, cushion / ca_value if ca_value else 0.0,
            f"={_ref(CR['cushion'], c)}/{_ref(CR['ca'], c)}")

    wb.save(path)
    add_formulas(path, 2, formulas)
    return path


def test_covenant_correct_model_scores_full():
    p = export(COV, COV_CASE)
    _fill_cov(COV_CASE, p)
    r = grade(COV, COV_CASE, p)
    assert r.score == r.total, [(m.key, m.detail) for m in r.marks if not m.ok]
    assert r.passed


def test_covenant_empty_workbook_scores_nothing():
    p = export(COV, COV_CASE)
    r = grade(COV, COV_CASE, p)
    assert r.score == 0 and not r.passed


def test_covenant_ignoring_the_cap_is_caught():
    """Taking every claimed synergy is the error the definition exists to stop."""
    p = export(COV, COV_CASE)
    _fill_cov(COV_CASE, p, break_="no_cap")
    r = grade(COV, COV_CASE, p)
    assert not next(m for m in r.marks if m.key == "ca").ok


def test_covenant_flat_level_is_caught():
    """Testing every period against today's level hides the quarter it catches them."""
    p = export(COV, COV_CASE)
    _fill_cov(COV_CASE, p, break_="flat_level")
    r = grade(COV, COV_CASE, p)
    assert not next(m for m in r.marks if m.key == "level").ok


def test_covenant_typed_ebitda_fails_the_gate():
    p = export(COV, COV_CASE)
    _fill_cov(COV_CASE, p, break_="ca_typed")
    r = grade(COV, COV_CASE, p)
    mark = next(m for m in r.marks if m.key == "ca_built")
    assert not mark.ok and mark.gate
    assert not r.passed


def test_the_cap_bites_somewhere_in_the_universe():
    """If no document in the world caps a synergy, the drill teaches nothing by it."""
    from situations.library import case_ids
    from analysis.covenants import summary
    from situations.procedural import universe
    cases = [get_case(c) for c in case_ids()] + list(universe(20270111, 48))
    bind = [s.id for s in cases if any(r.ca.capped for r in summary(s)[0].rows)]
    assert len(bind) >= 8, f"only {len(bind)} of {len(cases)} names have a cap that binds"
    assert len(bind) <= len(cases) - 8, "a cap that always binds is not a finding either"


def test_cap_varies_with_how_the_document_was_negotiated():
    from analysis.covenants import cap_for
    from situations.library import case_ids
    caps = {cap_for(get_case(c).docs) for c in case_ids()}
    assert len(caps) > 1, "every agreement capping savings identically is not a document"


# ------------------------------------------- a drill offered where its template is wrong
#
# The covenant stub is a leverage schedule: net debt over credit agreement EBITDA, a
# maximum level stepping down, a cushion in EBITDA. Two names do not have one. Meridian
# is in Chapter 11 and its covenants are not operative, so the drill built a schedule on
# the placeholder at 0.00x and divided by it. Tamarind's only financial test is a current
# ratio, a minimum; the stub told the player to divide net debt by EBITDA and the grader
# marked the answer against a current ratio of 2.04, so following the sheet's own
# instructions was wrong. The suite only ever ran the drill on HALC.
def test_the_covenant_drill_is_not_offered_where_there_is_no_leverage_test():
    from drills.core import Drill
    assert COV.why_not(get_case("MERI")), "MERI has no operative covenant to schedule"
    assert COV.why_not(get_case("TAMA")), "TAMA's test is a current ratio"
    for cid in ("CALD", "PINE", "HALC", "NRTH"):
        assert not COV.why_not(get_case(cid)), f"{cid} has a leverage test"
    assert all(not d.why_not(CASE) for d in __import__("drills").ALL.values())
    assert Drill.__dataclass_fields__["applies"].default is None


def test_where_the_drill_does_not_apply_the_game_says_so_rather_than_exporting(tmp_path,
                                                                               monkeypatch):
    import drills.core as core
    from career import model
    from web import server
    monkeypatch.setattr(core, "MODELS_DIR", tmp_path)
    g = server.Game()
    r = g.drill("TAMA", "cov", "export")
    assert not r["ok"] and "current ratio" in r["msg"].lower()
    assert not list(tmp_path.rglob("*.xlsx")), "a stub was written anyway"
    assert not g.drill("MERI", "cov", "grade")["ok"]
    from web.terminal import render
    import json
    blob = json.dumps(render(g, "XL", "TAMA"))
    assert "does not apply" in blob.lower()
