"""Quarters, segments and the filings, held to the same standard as everything else.

The whole quarterly layer is derived from the annual figures the cases already state, so
there is exactly one thing that must never be true: a quarter that does not tie to the
year it belongs to. If that ever breaks, a player who sums the four quarters gets a
different number from the one on the screen, and every conclusion drawn from either is
suspect. These run across all 54 names, authored and generated alike.
"""
from __future__ import annotations

import re

import pytest

from analysis.covenants import cap_for, covenants, credit_agreement_ebitda, schedule, summary
from situations.filing import documents, render_text
from situations.library import case_ids, get_case
from situations.procedural import universe
from situations.reporting import (quarters, run_rate, segments, sum_of_the_parts,
                                  working_capital)

ALL_CASES = [get_case(c) for c in case_ids()] + list(universe(20270111, 48))
FIELDS = ("revenue", "cogs", "sga", "da", "capex", "interest", "delta_nwc")


@pytest.mark.parametrize("s", ALL_CASES, ids=lambda s: s.id)
def test_quarters_sum_to_the_year(s):
    qs = quarters(s)
    assert len(qs) == 8
    for fy, year in ((-1, s.years[-2]), (0, s.years[-1])):
        group = [q for q in qs if q.fy == fy]
        assert len(group) == 4
        for field in FIELDS:
            assert sum(getattr(q, field) for q in group) == pytest.approx(
                getattr(year, field), abs=1e-6), f"{s.id} {field}"
        assert sum(q.ebitda for q in group) == pytest.approx(year.ebitda, abs=1e-6)


@pytest.mark.parametrize("s", ALL_CASES, ids=lambda s: s.id)
def test_quarterly_addbacks_sum_to_the_year(s):
    qs = quarters(s)
    for fy, year in ((-1, s.years[-2]), (0, s.years[-1])):
        total = sum(sum(a[1] for a in q.addbacks) for q in qs if q.fy == fy)
        assert total == pytest.approx(year.total_addbacks, abs=0.6), s.id


@pytest.mark.parametrize("s", ALL_CASES, ids=lambda s: s.id)
def test_only_the_fourth_quarter_is_unfiled(s):
    """No company files a fourth quarter. That is the premise of the extraction drill."""
    qs = quarters(s)
    assert [q.filed for q in qs] == [True, True, True, False] * 2


@pytest.mark.parametrize("s", ALL_CASES, ids=lambda s: s.id)
def test_segments_reconcile_to_consolidated(s):
    segs, corporate = segments(s)
    assert 2 <= len(segs) <= 3
    assert sum(x.revenue for x in segs) == pytest.approx(s.years[-1].revenue, abs=0.6)
    # Segment EBITDA less unallocated corporate cost is consolidated EBITDA. That is what
    # a segment note means and the reason a sum of the parts is not a sum of the parts.
    assert sum(x.ebitda for x in segs) - corporate == pytest.approx(
        s.years[-1].ebitda, abs=0.6)
    assert all(x.multiple > 0 for x in segs)


@pytest.mark.parametrize("s", ALL_CASES, ids=lambda s: s.id)
def test_sum_of_the_parts_moves_with_the_ebitda_you_run_it_on(s):
    """A valuation that ignores which EBITDA you gave it is not a valuation."""
    low = sum_of_the_parts(s, s.years[-1].honest_ebitda)
    high = sum_of_the_parts(s, s.years[-1].adjusted_ebitda)
    if s.years[-1].honest_ebitda < s.years[-1].adjusted_ebitda - 1:
        assert low.enterprise_value < high.enterprise_value, s.id
    assert sum(x.ebitda for x in high.segments) - high.corporate == pytest.approx(
        s.years[-1].adjusted_ebitda, abs=1.0)


def test_the_run_rate_is_not_the_quarter_annualised():
    """Annualising a seasonal quarter is the error the measure exists to avoid."""
    s = get_case("CALD")
    rr = run_rate(s)
    assert rr.implied_run_rate != pytest.approx(rr.q4_adjusted * 4, rel=0.02)
    # It is the headline carried forward at the rate of change in the second half.
    assert rr.implied_run_rate == pytest.approx(
        rr.fy_adjusted * (1 + rr.h2_yoy / 100), abs=0.05)


@pytest.mark.parametrize("s", ALL_CASES[:12], ids=lambda s: s.id)
def test_working_capital_days_are_plausible(s):
    for w in working_capital(s):
        assert 0 <= w.dso < 400, f"{s.id} {w.label}"
        assert 0 <= w.dio < 900, f"{s.id} {w.label}"
        assert 0 <= w.dpo < 400, f"{s.id} {w.label}"


# --------------------------------------------------------------------------- covenants
def test_the_cap_is_circular_and_solved_not_added():
    """The cap applies to the number it is part of: base / (1 - cap), not base + cap."""
    ca = credit_agreement_ebitda(100.0, [("one time", 10, 0.9), ("synergies", 60, 0.1)],
                                 cap_pct=0.25)
    assert ca.capped
    assert ca.value == pytest.approx(110 / 0.75, abs=0.05)
    assert ca.run_rate_allowed / ca.value == pytest.approx(0.25, abs=0.001)
    assert ca.disallowed == pytest.approx(60 - ca.run_rate_allowed, abs=0.05)


def test_the_cap_does_not_bite_when_the_claim_is_modest():
    ca = credit_agreement_ebitda(100.0, [("small", 5, 0.1)], cap_pct=0.25)
    assert not ca.capped
    assert ca.value == pytest.approx(105.0)


@pytest.mark.parametrize("s", ALL_CASES, ids=lambda s: s.id)
def test_every_case_has_something_to_test(s):
    """Covenant-lite is not the same as nothing to test: the revolver springs, and the
    incurrence test never goes away."""
    cs = covenants(s)
    assert cs, s.id
    assert any(c.kind == "incurrence" for c in cs), s.id


@pytest.mark.parametrize("s", ALL_CASES, ids=lambda s: s.id)
def test_schedules_are_sane(s):
    for sch in summary(s):
        assert len(sch.rows) == 5, s.id
        for r in sch.rows:
            assert r.ca.value >= r.ca.reported - 1e-6
            assert abs(r.headroom_pct) < 400, f"{s.id} {sch.covenant.key} {r.period}"


def test_step_downs_tighten_over_time():
    """If every test date carries the same level the schedule cannot show the squeeze."""
    found = False
    for s in ALL_CASES:
        for sch in summary(s):
            if sch.covenant.step and sch.covenant.key != "default":
                levels = [r.level for r in sch.rows]
                assert levels[0] > levels[-1], f"{s.id} {sch.covenant.key}"
                found = True
    assert found


# --------------------------------------------------------------------------- filings
@pytest.mark.parametrize("s", ALL_CASES, ids=lambda s: s.id)
def test_four_documents_and_no_fourth_quarter_report(s):
    keys = [d.key for d in documents(s)]
    assert keys == ["10K", "10Q3", "10Q2", "10Q1"]
    assert "10Q4" not in keys


@pytest.mark.parametrize("s", ALL_CASES, ids=lambda s: s.id)
def test_filings_render_and_carry_the_real_figures(s):
    """Every figure in a document has to be the engine's own, or the extraction drill is
    marking against numbers the player could not have read."""
    txt = render_text(documents(s)[0])
    y = s.years[-1]
    for value in (y.revenue, y.adjusted_ebitda, s.total_debt):
        assert f"{value:,.1f}" in txt, f"{s.id}: {value:,.1f} missing from the 10-K"
    assert "Adjusted EBITDA is a non-GAAP measure" in txt


@pytest.mark.parametrize("s", ALL_CASES[:12], ids=lambda s: s.id)
def test_quarterly_reports_tie_to_the_quarters(s):
    qs = [q for q in quarters(s) if q.fy == 0]
    for i, doc in zip((3, 2, 1), documents(s)[1:]):
        txt = render_text(doc)
        assert f"{qs[i-1].revenue:,.1f}" in txt, f"{s.id} Q{i} revenue"
        ytd = sum(q.revenue for q in qs[:i])
        assert f"{ytd:,.1f}" in txt, f"{s.id} Q{i} year to date"


def test_the_fourth_quarter_can_be_derived_from_the_documents_alone():
    """The premise of the drill: the figures needed are all on file, just not added up."""
    s = get_case("CALD")
    cur = [q for q in quarters(s) if q.fy == 0]
    annual = render_text(documents(s)[0])
    q3 = render_text(documents(s)[1])
    assert f"{s.years[-1].revenue:,.1f}" in annual
    ytd3 = sum(q.revenue for q in cur[:3])
    assert f"{ytd3:,.1f}" in q3
    derived = s.years[-1].revenue - ytd3
    assert derived == pytest.approx(cur[3].revenue, abs=0.05)


def test_management_discussion_does_not_contain_the_analysts_view():
    """A filing is the company's voice. Somebody else's read of the case belongs on DES."""
    s = get_case("CALD")
    txt = render_text(documents(s)[0])
    assert "which is where the argument starts" not in txt
    assert "red herring" not in txt.lower()


# --------------------------------------------------------------------------- the picture
@pytest.mark.parametrize("s", ALL_CASES[:14], ids=lambda s: s.id)
def test_the_covenant_path_ties_to_the_schedule(s):
    """The drawing and the table underneath it must not be able to disagree."""
    import web.terminal as T

    class _G:
        pass
    g = _G()
    g.career = type("K", (), {"knowledge": type("N", (), {
        "has": staticmethod(lambda *_a: True)})()})()
    out = T.scr_cov(g, s)
    from tests.test_density import walk
    paths = [b for b in walk(out["blocks"]) if b["type"] == "covpath"]
    tables = [b for b in walk(out["blocks"]) if b["type"] == "table"]
    covs = [x for x in summary(s)
            if x.covenant.kind in ("maintenance", "springing") and x.covenant.key != "default"]
    if not covs:
        assert not paths
        return
    assert paths, s.id
    p = paths[0]
    rows = covs[0].rows
    reported = [pt for pt in p["points"] if pt["solid"]]
    assert len(reported) == len(rows)
    for pt, r in zip(reported, rows):
        assert pt["v"] == pytest.approx(r.metric_value), f"{s.id} {r.period}"
        assert pt["label"] == r.period
    for lv, r in zip(p["levels"][:len(rows)], rows):
        assert lv["v"] == pytest.approx(r.level)
    assert tables, "the picture never ships without the arithmetic under it"


def test_the_breach_marker_is_the_first_failing_test_date():
    from analysis.covenants import projected_breach
    from situations.reporting import run_rate
    import web.terminal as T
    s = get_case("CALD")

    class _G:
        pass
    g = _G()
    g.career = type("K", (), {"knowledge": type("N", (), {
        "has": staticmethod(lambda *_a: True)})()})()
    from tests.test_density import walk
    p = next(b for b in walk(T.scr_cov(g, s)["blocks"]) if b["type"] == "covpath")
    cov = next(x.covenant for x in summary(s)
               if x.covenant.kind in ("maintenance", "springing"))
    ahead, path = projected_breach(s, cov, run_rate(s).h2_yoy / 100.0)
    if ahead is None:
        assert p["breach_at"] is None
        return
    marked = next(pt for pt in p["points"] if pt["x"] == p["breach_at"])
    assert marked["label"] == f"+{ahead}Q"
    # and it is genuinely the first one that fails, not merely the first one drawn
    for lab, value, level in path[:ahead - 1]:
        assert value <= level, f"{lab} already failed before the marker"


# --------------------------------------------------------------------------- comparables
@pytest.mark.parametrize("s", ALL_CASES, ids=lambda s: s.id)
def test_every_comp_multiple_can_be_rebuilt_from_its_own_components(s):
    """The property the whole val drill rests on.

    The components are back-solved from the multiple rather than the other way round, so
    a player who computes (market cap + net debt) / EBITDA must land on the number the
    case already states. If this ever drifts, the drill is marking against an answer the
    data does not support.
    """
    from situations.reporting import with_components
    for cp in with_components(s):
        if cp.ev_ebitda <= 0:
            # Priced on PV-10 or per door, not on EBITDA. Deliberate; carries no components.
            assert not cp.has_components
            continue
        assert cp.has_components, f"{s.id}: {cp.name} has no components"
        assert cp.derived_multiple == pytest.approx(cp.ev_ebitda, abs=0.02), (
            f"{s.id} {cp.name}: components say {cp.derived_multiple:.3f}x, "
            f"the case says {cp.ev_ebitda:.3f}x")


@pytest.mark.parametrize("s", ALL_CASES, ids=lambda s: s.id)
def test_adding_components_changes_no_multiple(s):
    """Fifty-four cases were priced before this existed and none of them may move."""
    from situations.reporting import with_components
    assert [c.ev_ebitda for c in with_components(s)] == [c.ev_ebitda for c in s.comps]


@pytest.mark.parametrize("s", ALL_CASES, ids=lambda s: s.id)
def test_exactly_one_comp_has_net_cash_and_it_is_the_richest(s):
    """The comp where EV is *below* market capitalisation. Getting that sign backwards
    inflates its enterprise value and drags the top of the football field up with it,
    which is the single most common way a first comps table goes wrong."""
    from situations.reporting import with_components
    cs = [c for c in with_components(s) if c.has_components]
    cash = [c for c in cs if c.net_debt < 0]
    assert len(cash) == 1, f"{s.id}: {len(cash)} comps with net cash"
    assert cash[0].ev_ebitda == max(c.ev_ebitda for c in cs)
    assert cash[0].ev < cash[0].market_cap


@pytest.mark.parametrize("s", ALL_CASES[:16], ids=lambda s: s.id)
def test_the_comp_set_is_not_five_copies_of_one_company(s):
    """A set with no spread in size, margin or leverage is not a judgement to make."""
    from situations.reporting import with_components
    cs = [c for c in with_components(s) if c.has_components]
    assert len(cs) >= 3
    assert max(c.ebitda for c in cs) > min(c.ebitda for c in cs) * 2.0
    assert max(c.leverage for c in cs) - min(c.leverage for c in cs) > 3.0
    for c in cs:
        assert 0.0 < c.margin < 0.75, f"{s.id} {c.name} margin {c.margin:.2f}"
        assert c.revenue > 0 and c.ebitda > 0


# =============================================================================
# Working capital agreeing with itself
#
# The cash flow statement's working capital line and the balance sheet are two views of
# one movement. They were authored from separate distributions and disagreed on every
# name in the library: Calderon's balance sheet moved 66 while its cash flow statement
# said 24, and all 48 generated companies failed the same way. Nothing caught it, because
# the only statement test asserted `cfo == net_income + da - delta_nwc`, which ties the
# cash flow statement to itself and says nothing about the balance sheet it came from.
#
# It mattered beyond tidiness. Both figures are printed in the same 10-K a few inches
# apart, and the `ltm` drill grades extraction *against the documents* — so a player who
# built working capital correctly off the balance sheet disagreed with the cash flow
# statement he had been told ties to the engine.
# =============================================================================
import pytest

from situations.library import case_ids, get_case
from situations.procedural import generate


def _pairs(s):
    for prev, cur in zip(s.years, s.years[1:]):
        yield prev, cur


def _authored():
    return [get_case(cid) for cid in case_ids()]


def _generated(seed=20260101, n=48):
    return [generate(seed, i) for i in range(n)]


@pytest.mark.parametrize("cid", list(case_ids()))
def test_authored_balance_sheet_moves_by_what_the_cash_flow_says(cid):
    s = get_case(cid)
    for prev, cur in _pairs(s):
        moved = cur.nwc - prev.nwc
        assert moved == pytest.approx(cur.delta_nwc, abs=1e-9), (
            f"{cid} {cur.label}: receivables, inventory and payables move {moved:+.1f} "
            f"while the cash flow statement reports {cur.delta_nwc:+.1f}")


def test_every_generated_company_agrees_with_itself():
    bad = []
    for s in _generated():
        for prev, cur in _pairs(s):
            if abs((cur.nwc - prev.nwc) - cur.delta_nwc) > 1e-9:
                bad.append(f"{s.id} {cur.label}")
    assert not bad, f"{len(bad)} generated year-pairs do not tie: {bad[:6]}"


@pytest.mark.parametrize("seed", [777, 31337, 99])
def test_it_holds_on_other_seeds_too(seed):
    for s in _generated(seed, 24):
        for prev, cur in _pairs(s):
            assert (cur.nwc - prev.nwc) == pytest.approx(cur.delta_nwc, abs=1e-9)


def test_tying_the_identity_did_not_make_the_balance_sheet_absurd():
    """The cheap way to pass the test above is to plug one line and let it go silly.

    Days sales outstanding and days payable are therefore held to bands a real business
    would survive, across the authored six and the generated universe together.
    """
    for s in _authored() + _generated():
        for y in s.years:
            dso = y.receivables / y.revenue * 365
            # Payables are measured against all cash operating costs rather than cost of
            # sales alone. For an 80%-gross-margin business most of what sits in payables
            # is bought below the gross profit line, and COGS on its own reads a normal
            # balance as 137 days.
            dpo = y.payables / max(y.cogs + y.sga, 1.0) * 365
            assert y.receivables >= 0 and y.payables >= 0, f"{s.id} {y.label}: negative balance"
            assert 10 <= dso <= 120, f"{s.id} {y.label}: {dso:.0f} days sales outstanding"
            assert 5 <= dpo <= 100, f"{s.id} {y.label}: {dpo:.0f} days payable"


def test_the_filing_does_not_contradict_itself():
    """The two figures are printed in one document, so a reader can check them."""
    from situations.filing import annual_report

    def _find(doc, heading_part, row_part):
        for sec in doc.sections:
            if heading_part.lower() not in sec.heading.lower():
                continue
            for tab in (sec.tables or []):
                for row in tab.rows:
                    if row_part.lower() in str(row[0]).lower():
                        return row
        return None

    for cid in case_ids():
        s = get_case(cid)
        doc = annual_report(s)
        bs = _find(doc, "balance sheet", "Accounts receivable")
        ap = _find(doc, "balance sheet", "Accounts payable")
        inv = _find(doc, "balance sheet", "Inventory")
        cf = _find(doc, "cash flows", "Changes in operating assets")
        assert bs and ap and cf, f"{cid}: the filing is missing a line this test needs"
        # columns are (label, indent, bold, rule, current, prior)
        inv_cur, inv_pri = (inv[4], inv[5]) if inv else (0.0, 0.0)
        moved = ((bs[4] + inv_cur - ap[4]) - (bs[5] + inv_pri - ap[5]))
        reported = -cf[4]          # printed as a cash effect, so a build is negative
        assert moved == pytest.approx(reported, abs=0.05), (
            f"{cid}: the balance sheet in this 10-K implies a working capital move of "
            f"{moved:+.1f} and the cash flow statement in the same document says "
            f"{reported:+.1f}")


def test_the_filing_balance_sheet_carries_the_drawn_revolver():
    """A drawn revolver is a liability, not a line in the liquidity note.

    It was in the Excel stub the drills hand over (term debt plus the draw) and missing
    from the balance sheet in the same company's 10-K, on 37 of the 54 names. Pinewell
    showed debt of 1,480 in the filing and 1,555 in the workbook built from the same
    case, with nothing to explain the 75 between them.
    """
    from situations.filing import annual_report

    def _row(doc, part):
        for sec in doc.sections:
            if "balance sheet" not in sec.heading.lower():
                continue
            for tab in (sec.tables or []):
                for row in tab.rows:
                    if part.lower() in str(row[0]).lower():
                        return row
        return None

    drawn_names = 0
    for s in _authored() + _generated(20260101, 20):
        doc = annual_report(s)
        revolver = float(s.abl_drawn or 0.0)
        total = _row(doc, "Total liabilities")
        assert total, f"{s.id}: no total liabilities line"
        y = s.years[-1]
        expected = y.payables + s.total_debt + revolver + y.lease_liability
        assert total[4] == pytest.approx(expected, abs=0.05), (
            f"{s.id}: total liabilities {total[4]:,.1f} against {expected:,.1f} with the "
            f"${revolver:,.1f}M revolver draw included")
        if revolver > 0:
            drawn_names += 1
            line = _row(doc, "Revolving credit facility")
            assert line is not None, (
                f"{s.id} has ${revolver:,.1f}M drawn and the balance sheet does not show it")
            assert line[4] == pytest.approx(revolver, abs=0.05)
    assert drawn_names >= 10, "this test is not exercising names with a drawn revolver"


def test_the_filing_and_the_workbook_report_the_same_debt():
    """The drill stub shows term debt plus the draw. The filing must agree."""
    from drills import ALL
    from drills.three_statement import _rows
    from situations.filing import annual_report

    for cid in case_ids():
        s = get_case(cid)
        ws = ALL["fin"].build(s)[ALL["fin"].sheet]
        L = _rows(s)
        stub_debt = ws.cell(row=L["liab"] - 2, column=3).value
        filed = 0.0
        for sec in annual_report(s).sections:
            if "balance sheet" not in sec.heading.lower():
                continue
            for tab in (sec.tables or []):
                for row in tab.rows:
                    if any(k in str(row[0]).lower() for k in
                           ("revolving credit", "current portion of long-term debt",
                            "long-term debt, net")):
                        filed += float(row[4] or 0)
        assert stub_debt == pytest.approx(filed, abs=0.05), (
            f"{cid}: the workbook says {stub_debt:,.1f} of debt and the 10-K says "
            f"{filed:,.1f}")
