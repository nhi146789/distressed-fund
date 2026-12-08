"""The grader has to pass a correct model and fail a wrong one.

A grader nobody has tested against a right answer is worse than no grader: it teaches
the wrong lesson with authority. These build a correct debt schedule, mark it, and then
break it one way at a time to check each mark actually catches what it claims to.
"""
from __future__ import annotations

from pathlib import Path

import pytest
from openpyxl import Workbook
from openpyxl.utils import get_column_letter

from drills.core import export, grade
from drills.debt import DRILL as DEBT
from drills.debt import R, SHEET, YR, _rates
from situations.library import get_case
from tests.xlsx_fixture import add_formulas

CASE = get_case("CALD")


def _solve(s):
    """A correct three-year schedule, worked the way the drill asks for it."""
    t1, t2 = _rates(s)
    y = s.years[-1]
    base, rows = y.honest_ebitda, {}
    ebitda = [round(base * m, 1) for m in (1.00, 1.05, 1.09)]
    capex = [round(-y.capex * m, 1) for m in (1.00, 1.03, 1.05)]
    nwc = [round(-y.delta_nwc * m, 1) for m in (0.6, 0.4, 0.3)]
    r_rev, r1, r2 = 0.0785, float(t1.cash_coupon), float(t2.cash_coupon)
    min_cash, sweep_pct, amort_pct = 25.0, 0.75, 0.01

    rev_o, t1_o, t2_o = float(s.abl_drawn or 0), float(t1.amount), float(t2.amount)
    cash_o = float(max(y.cash, 0))
    out = []
    for i in range(3):
        # The circularity, solved the way Excel solves it: iterate until it settles.
        rev_c, t1_c, interest = rev_o, t1_o, 0.0
        amort = min(amort_pct * float(t1.amount), t1_o)
        for _ in range(60):
            interest = ((rev_o + rev_c) / 2 * r_rev + (t1_o + t1_c) / 2 * r1
                        + (t2_o + t2_o) / 2 * r2)
            fcf = ebitda[i] - interest - 0 + capex[i] + nwc[i]
            avail = cash_o + fcf - amort - min_cash
            sweep = min(max(0.0, avail) * sweep_pct, max(0.0, t1_o - amort))
            t1_c = t1_o - amort - sweep
            after = cash_o + fcf - amort - sweep
            rev_move = max(0.0, min_cash - after) if after < min_cash else \
                -min(rev_o, max(0.0, after - min_cash))
            rev_c = rev_o + rev_move
        close_cash = cash_o + fcf - amort - sweep + rev_move
        out.append(dict(ebitda=ebitda[i], interest=interest, tax=0.0, capex=capex[i],
                        nwc=nwc[i], fcf=fcf, open_cash=cash_o, amort=amort, avail=avail,
                        sweep=sweep, revmove=rev_move, close_cash=close_cash,
                        rev_open=rev_o, rev_move=rev_move, rev_close=rev_c,
                        t1_open=t1_o, t1_amort=amort, t1_sweep=sweep, t1_close=t1_c,
                        t2_open=t2_o, t2_close=t2_o,
                        total=rev_c + t1_c + t2_o,
                        net=rev_c + t1_c + t2_o - close_cash))
        out[-1]["netlev"] = out[-1]["net"] / ebitda[i]
        out[-1]["cover"] = ebitda[i] / abs(interest)
        rev_o, t1_o, cash_o = rev_c, t1_c, close_cash
    return out


BUILT = ("interest", "fcf", "amort", "avail", "sweep", "revmove", "close_cash",
         "rev_close", "t1_amort", "t1_sweep", "t1_close", "t2_close", "total", "net",
         "netlev", "cover")


def _write(tmp: Path, s, solution, formulas=True, sheet=SHEET) -> Path:
    wb = DEBT.build(s)
    ws = wb[sheet]
    for i, c in enumerate(YR):
        for key, val in solution[i].items():
            ws.cell(row=R[key], column=c, value=round(val, 6))
    p = tmp / "m.xlsx"
    wb.save(p)
    if formulas:
        refs = {f"{get_column_letter(c)}{R[k]}": "=1+1" for k in BUILT for c in YR}
        add_formulas(p, 1, refs)
    return p


# --------------------------------------------------------------------------- the stub
def test_the_stub_exports_and_is_readable():
    p = export(DEBT, CASE)
    assert p.exists() and p.stat().st_size > 4000
    assert p.name == "CALD_debt.xlsx"


def test_an_empty_stub_scores_nothing():
    """The worst failure a grader can have is giving marks for a blank page."""
    r = grade(DEBT, CASE, export(DEBT, CASE))
    assert r.score == 0 and not r.passed
    assert all(not m.ok for m in r.marks)


def test_a_missing_workbook_is_reported_not_crashed():
    r = grade(DEBT, CASE, Path("/nowhere/none.xlsx"))
    assert not r.passed and "export" in r.error.lower()


# --------------------------------------------------------------------------- a right model
def test_a_correct_model_passes_every_check(tmp_path):
    p = _write(tmp_path, CASE, _solve(CASE))
    r = grade(DEBT, CASE, p)
    failed = [(m.key, m.detail) for m in r.marks if not m.ok]
    assert not failed, failed
    assert r.pct == 100 and r.passed


# --------------------------------------------------------------------------- wrong models
def test_hardcoded_answers_are_caught(tmp_path):
    """Right numbers, no formulas. The reviewer's first question."""
    p = _write(tmp_path, CASE, _solve(CASE), formulas=False)
    r = grade(DEBT, CASE, p)
    built = next(m for m in r.marks if m.key == "built")
    assert not built.ok and "typed" in built.detail
    assert not r.passed, "a hardcoded model must not pass"


def test_interest_on_opening_balances_is_caught(tmp_path):
    """Only detectable where balances actually move, so force a real paydown first."""
    sol = _solve(CASE)
    t1, t2 = _rates(CASE)
    r1, r2, rrev = float(t1.cash_coupon), float(t2.cash_coupon), 0.0785
    for row in sol:                      # sweep half the term loan away each year
        paid = row["t1_open"] * 0.5
        row["t1_sweep"], row["t1_close"] = paid - row["t1_amort"], row["t1_open"] - paid
        row["sweep"] = row["t1_sweep"]
        row["total"] = row["rev_close"] + row["t1_close"] + row["t2_close"]
        row["net"] = row["total"] - row["close_cash"]
        row["interest"] = (row["rev_open"] * rrev + row["t1_open"] * r1
                           + row["t2_open"] * r2)          # opening, not average
    m = next(x for x in grade(DEBT, CASE, _write(tmp_path, CASE, sol)).marks if x.key == "int")
    assert not m.ok and "opening" in m.detail


def test_where_the_conventions_cannot_differ_the_grader_says_so(tmp_path):
    """Honesty about the limits of the check: when debt barely moves, both are right."""
    m = next(x for x in grade(DEBT, CASE, _write(tmp_path, CASE, _solve(CASE))).marks
             if x.key == "int")
    assert m.ok


def test_a_broken_roll_forward_is_caught(tmp_path):
    sol = _solve(CASE)
    sol[1]["t1_close"] += 40
    m = next(x for x in grade(DEBT, CASE, _write(tmp_path, CASE, sol)).marks if x.key == "roll")
    assert not m.ok


def test_a_gap_between_years_is_caught(tmp_path):
    sol = _solve(CASE)
    sol[2]["t1_open"] += 25          # not last year's closing
    sol[2]["t1_close"] += 25         # kept internally consistent, so only continuity fails
    marks = {m.key: m for m in grade(DEBT, CASE, _write(tmp_path, CASE, sol)).marks}
    assert not marks["cont"].ok and marks["roll"].ok


def test_sweeping_through_the_minimum_cash_is_caught(tmp_path):
    sol = _solve(CASE)
    for row in sol:
        row["sweep"] += 30
        row["close_cash"] -= 30
    marks = {m.key: m for m in grade(DEBT, CASE, _write(tmp_path, CASE, sol)).marks}
    assert not marks["mincash"].ok or not marks["sweep"].ok


def test_sweeping_more_than_is_owed_is_caught(tmp_path):
    sol = _solve(CASE)
    sol[0]["avail"] = 10_000         # a sweep bigger than the loan
    sol[0]["sweep"] = 7_500
    m = next(x for x in grade(DEBT, CASE, _write(tmp_path, CASE, sol)).marks if x.key == "sweep")
    assert not m.ok


def test_totals_that_do_not_add_up_are_caught(tmp_path):
    sol = _solve(CASE)
    sol[0]["total"] += 100
    m = next(x for x in grade(DEBT, CASE, _write(tmp_path, CASE, sol)).marks if x.key == "total")
    assert not m.ok


def test_leverage_or_coverage_off_by_a_few_tenths_is_caught(tmp_path):
    """Half a turn is not a rounding difference on a ratio, and was let through."""
    for key in ("netlev", "cover"):
        sol = _solve(CASE)
        sol[1][key] += 0.4
        m = next(x for x in grade(DEBT, CASE, _write(tmp_path, CASE, sol)).marks
                 if x.key == "ratio")
        assert not m.ok, key


def test_a_renamed_sheet_is_explained_not_crashed(tmp_path):
    wb = Workbook()
    wb.active.title = "Sheet1"
    p = tmp_path / "m.xlsx"
    wb.save(p)
    r = grade(DEBT, CASE, p)
    assert not r.passed and SHEET in r.error


# --------------------------------------------------------------------------- the marking
def test_the_marks_add_up_and_carry_their_teaching():
    marks = DEBT.checks(CASE)
    assert sum(c.weight for c in marks) == 110
    assert all(c.label and c.key for c in marks)
    assert sum(1 for c in marks if c.teaches) >= 7


def test_a_gate_failure_sinks_an_otherwise_perfect_model(tmp_path):
    p = _write(tmp_path, CASE, _solve(CASE), formulas=False)
    r = grade(DEBT, CASE, p)
    assert r.pct >= 85, "the numbers are right"
    assert not r.passed and r.gates_failed, "but it was typed, so it does not pass"


def test_the_pass_mark_needs_most_of_it_right(tmp_path):
    sol = _solve(CASE)
    sol[0]["total"] += 100           # one check down out of ten
    r = grade(DEBT, CASE, _write(tmp_path, CASE, sol))
    assert r.passed and r.pct >= 90


# =============================================================== the waterfall drill
from drills.waterfall import COL_PAID, COL_PCT, DRILL as WF  # noqa: E402
from drills.waterfall import R as WR, _claims, _expected  # noqa: E402


def _solve_wf(s, ev=None):
    g_ev = ev if ev is not None else round(float(s.hidden.ev_at_resolution) * 0.92, 0)
    cash = float(max(s.years[-1].cash, 0))
    wf = _expected(s, g_ev, cash, 0.06, 0.92).set_index("claim")
    out = []
    for name, _rank, amt, _sec in _claims(s):
        paid = float(wf.loc[name, "paid"]) if name in wf.index else 0.0
        out.append((paid, paid / amt if amt else 0.0))
    fulc = wf[wf["fulcrum"]]
    return out, (str(fulc.index[0]) if not fulc.empty else ""), g_ev, cash


def _answer(fulc):
    """What a correct player types: the claim, or that there is none."""
    return fulc or "none"


def _write_wf(tmp, s, lines, fulcrum, ev, cash, formulas=True, admin=None, avail=None):
    wb = WF.build(s)
    ws = wb[WF.sheet]
    ws.cell(row=WR["admin"], column=3, value=admin if admin is not None else ev * 0.06)
    ws.cell(row=WR["distrib"], column=3,
            value=avail if avail is not None else ev + cash - ev * 0.06)
    refs = {}
    total = 0.0
    for i, (paid, pct) in enumerate(lines):
        r = WR["first"] + i
        ws.cell(row=r, column=COL_PAID, value=round(paid, 4))
        ws.cell(row=r, column=COL_PCT, value=round(pct, 6))
        total += paid
        refs[f"{get_column_letter(COL_PAID)}{r}"] = "=1+1"
        refs[f"{get_column_letter(COL_PCT)}{r}"] = "=1+1"
    last = WR["first"] + len(lines)
    ws.cell(row=last, column=COL_PAID, value=round(total, 4))
    ws.cell(row=last + 2, column=3, value=fulcrum)
    refs[f"{get_column_letter(COL_PAID)}{last}"] = "=1+1"
    refs[f"C{WR['admin']}"] = "=1+1"
    refs[f"C{WR['distrib']}"] = "=1+1"
    p = tmp / "w.xlsx"
    wb.save(p)
    if formulas:
        add_formulas(p, 1, refs)
    return p


def test_a_correct_waterfall_passes_every_check(tmp_path):
    lines, fulc, ev, cash = _solve_wf(CASE)
    r = grade(WF, CASE, _write_wf(tmp_path, CASE, lines, fulc, ev, cash))
    failed = [(m.key, m.detail) for m in r.marks if not m.ok]
    assert not failed, failed
    assert r.pct == 100 and r.passed


def test_an_empty_waterfall_scores_nothing():
    r = grade(WF, CASE, export(WF, CASE))
    assert r.score == 0 and not r.passed


def test_breaking_pari_passu_within_a_rank_is_caught(tmp_path):
    """Two claims at the same rank must recover the same percentage."""
    lines, fulc, ev, cash = _solve_wf(CASE)
    cl = _claims(CASE)
    ranks = [c[1] for c in cl]
    i, j = next((a, b) for a in range(len(cl)) for b in range(a + 1, len(cl))
                if ranks[a] == ranks[b])
    shift = min(lines[i][0], lines[j][0]) * 0.4 + 1.0      # big enough to see, not negative
    lines[i] = (lines[i][0] + shift, (lines[i][0] + shift) / cl[i][2])
    lines[j] = (lines[j][0] - shift, (lines[j][0] - shift) / cl[j][2])
    m = {x.key: x for x in grade(WF, CASE, _write_wf(tmp_path, CASE, lines, fulc, ev, cash)).marks}
    assert not m["prio"].ok and "pari passu" in m["prio"].detail


def test_paying_a_claim_more_than_it_is_owed_is_caught(tmp_path):
    lines, fulc, ev, cash = _solve_wf(CASE)
    cl = _claims(CASE)
    lines[0] = (cl[0][2] * 1.5, 1.5)
    m = {x.key: x for x in grade(WF, CASE, _write_wf(tmp_path, CASE, lines, fulc, ev, cash)).marks}
    assert not m["prio"].ok and "more than it is owed" in m["prio"].detail


def test_a_secured_shortfall_beside_a_paid_junior_is_not_flagged(tmp_path):
    """The subtle one: this is correct, and a crude priority rule would fail it."""
    lines, fulc, ev, cash = _solve_wf(CASE)
    cl = _claims(CASE)
    secured_short = [i for i, (n, _r, a, sec) in enumerate(cl) if sec and lines[i][0] < a - 1]
    junior_paid = [i for i, (n, r, a, sec) in enumerate(cl) if not sec and lines[i][0] > 0.5]
    assert secured_short and junior_paid, "the fixture should contain this shape"
    m = {x.key: x for x in grade(WF, CASE, _write_wf(tmp_path, CASE, lines, fulc, ev, cash)).marks}
    assert m["prio"].ok, "a secured deficiency ranks with the unsecured, not above them"


def test_distributing_more_than_the_estate_holds_is_caught(tmp_path):
    lines, fulc, ev, cash = _solve_wf(CASE)
    lines = [(p * 1.4, q * 1.4) for p, q in lines]
    m = {x.key: x for x in grade(WF, CASE, _write_wf(tmp_path, CASE, lines, fulc, ev, cash)).marks}
    assert not m["cons"].ok


def test_forgetting_administrative_costs_is_caught(tmp_path):
    lines, fulc, ev, cash = _solve_wf(CASE)
    p = _write_wf(tmp_path, CASE, lines, fulc, ev, cash, admin=0.0, avail=ev + cash)
    m = {x.key: x for x in grade(WF, CASE, p).marks}
    assert not m["admin"].ok and not m["avail"].ok


def test_the_wrong_fulcrum_is_caught(tmp_path):
    lines, _fulc, ev, cash = _solve_wf(CASE)
    p = _write_wf(tmp_path, CASE, lines, "ABL revolver", ev, cash)
    m = {x.key: x for x in grade(WF, CASE, p).marks}
    assert not m["fulc"].ok


def test_a_typed_waterfall_does_not_pass(tmp_path):
    lines, fulc, ev, cash = _solve_wf(CASE)
    r = grade(WF, CASE, _write_wf(tmp_path, CASE, lines, fulc, ev, cash, formulas=False))
    assert r.pct >= 80 and not r.passed and r.gates_failed


# ========================================================= the three-statement drill
from drills.three_statement import DRILL as FIN  # noqa: E402
from drills.three_statement import C as FC  # noqa: E402
from drills.three_statement import R as FR, _rows  # noqa: E402


def _write_fin(tmp, s, shares=None, formulas=True, break_bs=0.0, cfo_wrong=False):
    y = s.years[-1]
    L = _rows(s)
    wb = FIN.build(s)
    ws = wb[FIN.sheet]
    put = lambda r, v, c=FC: ws.cell(row=r, column=c, value=round(float(v), 4))

    gross = y.revenue - y.cogs
    ebitda = gross - y.sga
    ebit = ebitda - y.da
    pretax = ebit - y.interest
    ni = pretax - y.tax
    for r, v in [(FR["gross"], gross), (FR["ebitda"], ebitda), (FR["ebit"], ebit),
                 (FR["pretax"], pretax), (FR["ni"], ni), (FR["rep"], y.ebitda)]:
        put(r, v)

    shares = shares if shares is not None else [lg for _n, _s, lg in y.addbacks]
    taken = 0.0
    for i, ((_n, size, _lg), sh) in enumerate(zip(y.addbacks, shares)):
        ws.cell(row=FR["first_add"] + i, column=4, value=float(sh))
        taken += float(size) * float(sh)
    put(L["adj"], y.ebitda + taken)

    cfo = ni + y.da - y.delta_nwc      # the engine's own convention
    if cfo_wrong:
        cfo += 40
    put(L["ni2"], ni); put(L["da2"], y.da); put(L["cfo"], cfo)
    put(L["fcf"], cfo - y.capex)

    assets = y.cash + y.receivables + y.inventory + y.ppe + y.intangibles
    liab = y.payables + s.total_debt + s.abl_drawn + y.lease_liability
    put(L["assets"], assets); put(L["liab"], liab)
    put(L["eq"], assets - liab + break_bs)
    put(L["check"], assets - liab - (assets - liab + break_bs))

    refs = {f"C{r}": "=1+1" for r in [FR["gross"], FR["ebitda"], FR["ebit"], FR["pretax"],
                                      FR["ni"], FR["rep"], L["adj"], L["ni2"], L["da2"],
                                      L["cfo"], L["fcf"], L["assets"], L["liab"], L["eq"],
                                      L["check"]]}
    p = tmp / "f.xlsx"
    wb.save(p)
    if formulas:
        add_formulas(p, 1, refs)
    return p


def test_a_correct_three_statement_passes_every_check(tmp_path):
    r = grade(FIN, CASE, _write_fin(tmp_path, CASE))
    failed = [(m.key, m.detail) for m in r.marks if not m.ok]
    assert not failed, failed
    assert r.pct == 100 and r.passed


def test_an_empty_three_statement_scores_nothing():
    r = grade(FIN, CASE, export(FIN, CASE))
    assert r.score == 0 and not r.passed


def test_taking_every_add_back_in_full_is_caught(tmp_path):
    """Management's number, not yours. The whole point of the bridge."""
    n = len(CASE.years[-1].addbacks)
    r = grade(FIN, CASE, _write_fin(tmp_path, CASE, shares=[1.0] * n))
    m = {x.key: x for x in r.marks}
    assert not m["judge"].ok and "rarely arrive" in m["judge"].detail
    assert not m["band"].ok, "it should also land outside the defensible band"


def test_writing_off_the_genuine_add_backs_is_caught(tmp_path):
    n = len(CASE.years[-1].addbacks)
    m = {x.key: x for x in grade(FIN, CASE, _write_fin(tmp_path, CASE, shares=[0.0] * n)).marks}
    assert not m["judge"].ok and "genuinely one-off" in m["judge"].detail


def test_a_balance_sheet_that_does_not_balance_is_caught(tmp_path):
    m = {x.key: x for x in grade(FIN, CASE, _write_fin(tmp_path, CASE, break_bs=35.0)).marks}
    assert not m["bal"].ok


def test_a_cash_flow_that_does_not_tie_is_caught(tmp_path):
    m = {x.key: x for x in grade(FIN, CASE, _write_fin(tmp_path, CASE, cfo_wrong=True)).marks}
    assert not m["cf"].ok


def test_a_typed_three_statement_does_not_pass(tmp_path):
    r = grade(FIN, CASE, _write_fin(tmp_path, CASE, formulas=False))
    assert r.pct >= 80 and not r.passed and r.gates_failed


# ------------------------------------------------------------------ all three together
def test_every_drill_exports_grades_and_marks_out_of_the_same_total():
    from drills import ALL
    assert len(ALL) == 6
    for d in ALL.values():
        assert sum(c.weight for c in d.checks(CASE)) == 110
        assert any(c.gate for c in d.checks(CASE)), f"{d.key} has no gate"
        assert d.unlocks and d.minutes > 0
        p = export(d, CASE)
        assert p.exists()
        assert grade(d, CASE, p).score == 0


# =============================================================================
# The sign on working capital
#
# Vinh built Pinewell's cash flow as net income plus depreciation LESS the working
# capital build and got -21.2, which is what Pinewell's own 10-K prints. The grader
# marked it wrong: it ADDED the cell, and the stub handed that cell over as a positive
# build, so the model it wanted produced +36.8 — a $58M error, and the difference
# between a company generating cash and one burning it.
#
# Nothing caught it because the reference model in this file carried the same flipped
# sign and asserted 100%. The grader and its own test agreed with each other and both
# disagreed with the engine, which has asserted `cfo == net_income + da - delta_nwc`
# since the statements were written. A test that builds the answer the grader expects
# can only ever prove the grader is self-consistent.
#
# So the test below does not ask the grader what it wants. It asks the company.
# =============================================================================
def test_the_drill_agrees_with_the_companys_own_cash_flow_statement(tmp_path):
    """The correct model's operating cash flow is the one in the filing. Full stop."""
    for cid in ("CALD", "PINE", "MERI", "NRTH", "HALC", "TAMA"):
        s = get_case(cid)
        y = s.years[-1]
        d = tmp_path / cid; d.mkdir()
        path = _write_fin(d, s)
        from openpyxl import load_workbook
        ws = load_workbook(path, data_only=True)[FIN.sheet]
        L = _rows(s)
        cfo = ws.cell(row=L["cfo"], column=FC).value
        assert cfo == pytest.approx(y.cfo, abs=0.05), (
            f"{cid}: the drill's correct answer for operating cash flow is {cfo:,.1f}, "
            f"and the cash flow statement in the company's 10-K says {y.cfo:,.1f}")


def test_the_working_capital_cell_is_handed_over_as_a_cash_effect(tmp_path):
    """Negative for a build, so the column sums — the way the filing prints it."""
    for cid in ("CALD", "PINE", "NRTH"):
        s = get_case(cid)
        y = s.years[-1]
        wb = FIN.build(s)
        ws = wb[FIN.sheet]
        cell = ws.cell(row=_rows(s)["nwc"], column=FC).value
        assert cell == pytest.approx(-y.delta_nwc, abs=0.05), (
            f"{cid}: the stub hands over {cell:+,.1f} where the 10-K prints "
            f"{-y.delta_nwc:+,.1f}")


def test_building_it_the_way_the_filing_reads_is_marked_right(tmp_path):
    """The exact model Vinh built: net income, add back D&A, then sum the cash effects."""
    s = get_case("PINE")
    y = s.years[-1]
    path = _write_fin(tmp_path, s)
    r = grade(FIN, s, path)
    cf = next(m for m in r.marks if m.key == "cf")
    assert cf.ok, f"the cash flow check rejected a model that ties to the filing: {cf.detail}"


def test_both_drills_hand_over_working_capital_the_same_way():
    """The `debt` drill has no engine to check it against, so pin it to the one that has.

    Four of the six drills compute their expected answer by calling the same engine
    function the player is reproducing — `ltm` uses `run_rate`, `cov` uses `schedule`,
    `wf` uses `credit.waterfall`, `val` uses `football_field`. Those cannot drift,
    because there is one source. `debt` projects three years forward and the engine does
    not forecast, so its reference model *is* the specification and nothing external can
    contradict it. That is precisely the shape of the bug that marked a correct cash flow
    wrong.

    This closes the part that can be closed: the sign convention on working capital is
    one decision, it is anchored in `fin` to what the company's filing prints, and the
    two drills must agree. A future edit that flips one and not the other fails here.
    """
    from drills.debt import R as DR, YR as DYR, SHEET as DSHEET
    for cid in ("CALD", "PINE", "NRTH", "TAMA"):
        s = get_case(cid)
        y = s.years[-1]

        fin_cell = FIN.build(s)[FIN.sheet].cell(row=_rows(s)["nwc"], column=FC).value
        assert fin_cell == pytest.approx(-y.delta_nwc, abs=0.05), (
            f"{cid}: the fin drill no longer matches the filing")

        ws = DEBT.build(s)[DSHEET]
        debt_cells = [ws.cell(row=DR["nwc"], column=c).value for c in DYR]
        assert all(v is not None for v in debt_cells), f"{cid}: the debt stub has no nwc row"
        # Same decision, same direction: a build is a use of cash in both sheets.
        if abs(y.delta_nwc) > 0.05:
            assert all((v < 0) == (y.delta_nwc > 0) for v in debt_cells), (
                f"{cid}: the debt drill hands over {debt_cells} where a working capital "
                f"move of {y.delta_nwc:+.1f} should read as "
                f"{'negative' if y.delta_nwc > 0 else 'positive'}, the way fin and the "
                f"filing do")


# ------------------------------------------------- the fulcrum answer, both ways it broke
#
# The fulcrum check was `said in want or want in said`, on lower-cased strings. Two
# failures followed. A fragment matched: on CALD, "e" and "Loan" are both substrings of
# "Term Loan B", and each earned the full twelve marks. And where the estate covers every
# claim there is no fulcrum, `want` was empty, `ok = want and ...` was falsy whatever was
# typed, and the mark could not be earned at all — on thirteen names, Northwind among them,
# whose whole lesson is that distressed is not defaulted. Both were reachable only by a
# player running the drill on a case other than the one the suite tested.
@pytest.mark.parametrize("said", ["e", "Loan", "Term", "n"])
def test_a_fragment_of_a_name_is_not_a_fulcrum(tmp_path, said):
    lines, fulc, ev, cash = _solve_wf(CASE)
    assert fulc == "Term Loan B"
    m = {x.key: x for x in grade(WF, CASE, _write_wf(tmp_path, CASE, lines, said, ev, cash)).marks}
    assert not m["fulc"].ok, f"{said!r} was accepted as the fulcrum"


@pytest.mark.parametrize("said", ["Term Loan B", "term loan b", "TLB", "Term Loan"])
def test_the_fulcrum_can_be_named_the_way_an_analyst_names_it(tmp_path, said):
    lines, fulc, ev, cash = _solve_wf(CASE)
    m = {x.key: x for x in grade(WF, CASE, _write_wf(tmp_path, CASE, lines, said, ev, cash)).marks}
    assert m["fulc"].ok, f"{said!r} refused: {m['fulc'].detail}"


def test_when_every_claim_is_paid_the_right_answer_is_that_there_is_none(tmp_path):
    s = get_case("NRTH")
    lines, fulc, ev, cash = _solve_wf(s)
    assert fulc == "", "NRTH is meant to be covered at this value; pick another case"
    for said in ("None", "equity", "no fulcrum", "n/a"):
        m = {x.key: x for x in grade(WF, s, _write_wf(tmp_path, s, lines, said, ev, cash)).marks}
        assert m["fulc"].ok, f"{said!r} on a covered estate: {m['fulc'].detail}"
    m = {x.key: x for x in grade(WF, s, _write_wf(tmp_path, s, lines, s.tranches[-1].name,
                                                  ev, cash)).marks}
    assert not m["fulc"].ok, "naming a tranche that is paid in full is still wrong"


def test_none_is_wrong_when_something_is_impaired(tmp_path):
    lines, fulc, ev, cash = _solve_wf(CASE)
    m = {x.key: x for x in grade(WF, CASE, _write_wf(tmp_path, CASE, lines, "none", ev, cash)).marks}
    assert not m["fulc"].ok


def test_a_generated_fin_drill_grades_headlessly(tmp_path, monkeypatch):
    """Only `Game._boot` registers generated names, so a grader that looked its own
    name up by id failed headlessly with a KeyError on the EBITDA band."""
    import situations.library as lib
    from career.world import World, _index
    monkeypatch.setattr(lib, "_REGISTERED", {})
    w = World()
    s = next(x for x in _index(w.seed, w.n_proc).values()
             if x.id not in lib.case_ids() and not FIN.why_not(x))
    r = grade(FIN, s, _write_fin(tmp_path, s))
    failed = [(m.key, m.detail) for m in r.marks if not m.ok]
    assert not failed, failed
