"""The valuation drill, marked against a correct model and then against broken ones.

The project's standard for a grader, applied to the newest one: build a model that is
right, assert it scores full marks, then break it one way at a time and assert the right
check catches each break. An untested grader is worse than none — it teaches the wrong
lesson with authority.

The breaks below are the real ones. Subtracting net cash instead of adding it is the
single most common error in a first comps table. Keeping the comp the notes call out is
the judgement failure. Running the field on management's EBITDA is the one that quietly
undoes Step 3(a). And a range so wide it spans three fulcrums is the one that looks like
caution and is actually an absence of a view.
"""
from __future__ import annotations

import pathlib

import pytest
from openpyxl import load_workbook
from openpyxl.utils import get_column_letter

import drills.core as core
from drills.valuation import CC, DRILL, R, SHEET, _rank_of_fulcrum
from situations.library import get_case
from situations.reporting import with_components
from tests.xlsx_fixture import add_formulas

CASE = get_case("CALD")


def _ref(row: int, col: int) -> str:
    return f"{get_column_letter(col)}{row}"


@pytest.fixture
def models(tmp_path, monkeypatch):
    monkeypatch.setattr(core, "MODELS_DIR", tmp_path)
    return tmp_path


def _fill(s, path, break_: str | None = None):
    """A correct comp build and fulcrum read, with formulas where the drill demands them."""
    comps = with_components(s)
    priced = [(i, c) for i, c in enumerate(comps) if c.has_components]
    y = s.years[-1]
    honest = y.honest_ebitda
    richest = max(priced, key=lambda p: p[1].ev_ebitda)[0]

    wb = load_workbook(path)
    ws = wb[SHEET]
    formulas: dict[str, str] = {}

    def put(row, col, value, formula=None):
        ws.cell(row=row, column=col, value=round(float(value), 4))
        if formula:
            formulas[_ref(row, col)] = formula

    kept = []
    for i, cp in priced:
        row = R["first"] + i
        nd = cp.net_debt
        put(row, CC["mcap"], cp.market_cap)
        put(row, CC["nd"], nd)
        ev = cp.ev
        if break_ == "net_cash" and nd < 0:
            ev = cp.market_cap - nd                      # the sign error
        put(row, CC["ev"], ev,
            f"={_ref(row, CC['mcap'])}+{_ref(row, CC['nd'])}")
        put(row, CC["ebitda"], cp.ebitda)
        put(row, CC["mult"], ev / cp.ebitda,
            f"={_ref(row, CC['ev'])}/{_ref(row, CC['ebitda'])}")
        use = 0 if i == richest else 1
        if break_ == "kept_the_bad_comp":
            use = 1
        put(row, CC["use"], use)
        if use:
            kept.append(cp)

    if break_ == "priced_the_unpriced":
        for i, cp in enumerate(comps):
            if not cp.has_components:
                put(R["first"] + i, CC["mult"], 6.0)

    from analysis.metrics import is_precedent
    trade = [c.ev_ebitda for c in kept if not is_precedent(c)] or [1.0]
    prec = [c.ev_ebitda for c in kept if is_precedent(c)] or trade
    put(R["trade_lo"], 3, min(trade)); put(R["trade_hi"], 3, max(trade))
    put(R["prec_lo"], 3, min(prec)); put(R["prec_hi"], 3, max(prec))

    put(R["mgmt"], 3, y.adjusted_ebitda)
    e = y.adjusted_ebitda if break_ == "managements_ebitda" else honest
    put(R["yours"], 3, e)

    for key, mult in (("f_tlo", min(trade)), ("f_thi", max(trade)),
                      ("f_plo", min(prec)), ("f_phi", max(prec))):
        put(R[key], 3, mult * e, f"={_ref(R['yours'], 3)}*{mult}")

    # The formula written below is MIN of both lows, so the value must be too. Using the
    # trading low alone disagreed with it wherever a precedent sat below every trading
    # comp, and on MERI made the low equal the high.
    lo, hi = min(prec + trade) * e, max(prec + trade) * e
    if break_ == "range_too_wide":
        lo, hi = lo * 0.45, hi * 1.9
    put(R["r_lo"], 3, lo, f"=MIN({_ref(R['f_tlo'],3)},{_ref(R['f_plo'],3)})")
    put(R["r_hi"], 3, hi, f"=MAX({_ref(R['f_thi'],3)},{_ref(R['f_phi'],3)})")
    mid = (lo + hi) / 2
    if break_ == "bad_midpoint":
        mid = lo * 1.02
    put(R["r_mid"], 3, mid, f"=AVERAGE({_ref(R['r_lo'],3)},{_ref(R['r_hi'],3)})")

    ranks = [_rank_of_fulcrum(s, v) for v in (lo, mid, hi)]
    if break_ == "fulcrum_guessed":
        ranks = [1, 1, 1]
    for key, r in zip(("fulc_lo", "fulc_mid", "fulc_hi"), ranks):
        put(R[key], 3, r)
    put(R["spans"], 3, len(set(ranks)))

    wb.save(path)
    add_formulas(path, 2, formulas)   # sheet 1 is the Read me tab
    return path


def test_a_correct_model_scores_full_marks(models):
    path = _fill(CASE, core.export(DRILL, CASE))
    r = core.grade(DRILL, CASE, path)
    failed = [f.label for f in r.marks if not f.ok]
    assert not failed, f"a correct model failed: {failed}"
    assert r.score == r.total == 110 and r.passed


def test_an_empty_sheet_scores_nothing(models):
    r = core.grade(DRILL, CASE, core.export(DRILL, CASE))
    assert r.score == 0 and not r.passed


@pytest.mark.parametrize("break_,caught", [
    ("net_cash", "net_cash"),
    ("kept_the_bad_comp", "set"),
    ("managements_ebitda", "own_ebitda"),
    ("bad_midpoint", "midpoint"),
    ("fulcrum_guessed", "fulcrum"),
])
def test_each_break_is_caught_by_the_right_check(models, break_, caught):
    path = _fill(CASE, core.export(DRILL, CASE), break_)
    r = core.grade(DRILL, CASE, path)
    failed = {m.key for m in r.marks if not m.ok}
    assert caught in failed, f"{break_} was not caught by {caught}; failed: {failed}"
    assert r.score < r.total


def test_putting_a_multiple_on_a_transaction_that_had_none_is_caught(models):
    """Tamarind sold a producing package on PV-10 and acreage for very little. Neither
    is an EBITDA multiple, and inventing one is inventing a comparable."""
    tama = get_case("TAMA")
    assert any(not c.has_components for c in with_components(tama)), "wrong case for this"
    path = _fill(tama, core.export(DRILL, tama), "priced_the_unpriced")
    r = core.grade(DRILL, tama, path)
    assert "unpriced" in {m.key for m in r.marks if not m.ok}


def test_the_same_model_built_correctly_on_that_case_still_passes(models):
    tama = get_case("TAMA")
    r = core.grade(DRILL, tama, _fill(tama, core.export(DRILL, tama)))
    failed = [m.label for m in r.marks if not m.ok]
    assert not failed, f"a correct model on TAMA failed: {failed}"


def test_the_sign_error_is_named_rather_than_just_marked_wrong(models):
    """Subtracting net cash is a specific mistake and the feedback should say which."""
    path = _fill(CASE, core.export(DRILL, CASE), "net_cash")
    r = core.grade(DRILL, CASE, path)
    m = next(m for m in r.marks if m.key == "net_cash")
    assert "subtracted" in m.detail.lower()


def test_typing_the_answers_in_fails_the_gate(models):
    """The rule the whole drill system rests on: right numbers with nothing behind them
    do not pass, whatever they score. Reloading and resaving with openpyxl keeps every
    cached value and drops every formula, which is exactly the model being described."""
    path = _fill(CASE, core.export(DRILL, CASE))
    before = core.grade(DRILL, CASE, path)
    assert before.passed

    # data_only=True reads the cached values and discards the formulas behind them, so
    # resaving writes a workbook whose numbers are all correct and all typed.
    load_workbook(path, data_only=True).save(path)
    after = core.grade(DRILL, CASE, path)
    gates = [m for m in after.marks if m.gate and not m.ok]
    assert gates, "a model with no formulas in it passed every gate"
    assert not after.passed
    assert after.score > after.total * 0.6, (
        "and the point of a gate is that it fails a model that still scores well")


def test_a_range_that_spans_the_stack_is_marked_as_undecided(models):
    """Not an error exactly — a range that cannot say where value breaks is the finding."""
    path = _fill(CASE, core.export(DRILL, CASE), "range_too_wide")
    r = core.grade(DRILL, CASE, path)
    spans = next(m for m in r.marks if m.key == "spans")
    assert spans.ok, "the span itself is still arithmetic and should be marked on its own terms"
    lo = next(m for m in r.marks if m.key == "fulcrum")
    assert lo.ok, "the fulcrum ranks are still read correctly at a wide range"
