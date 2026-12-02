"""The case library must be internally consistent and the outcomes defensible."""
import re
from datetime import date

import pytest

from analysis.metrics import (addback_bridge, breakeven_ev, capital_structure, credit_ratios, fcf_build,
                              football_field, forecast, ForecastAssumptions, income_statement,
                              market_implied_ev, recovery_at)
from credit.lme import available_structures, vulnerability_score
from situations.library import CASES, case_ids, get_case
from situations.model import build_year, YearInput
from situations.reporting import segments


# ---------------------------------------------------------------- library shape
def test_library_has_six_distinct_cases():
    ids = case_ids()
    assert len(ids) == 6
    assert len(set(ids)) == 6


def test_every_difficulty_and_a_spread_of_stages():
    stages = {s.stage for s in CASES}
    assert len(stages) == 6
    assert {s.difficulty for s in CASES} <= {1, 2, 3, 4, 5}


def test_cases_are_ordered_easiest_first():
    diffs = [s.difficulty for s in CASES]
    assert diffs == sorted(diffs)


# ---------------------------------------------------------------- statements reconcile
def test_income_statement_identities():
    for s in CASES:
        for y in s.years:
            assert y.gross_profit == pytest.approx(y.revenue - y.cogs)
            assert y.ebitda == pytest.approx(y.gross_profit - y.sga)
            assert y.ebit == pytest.approx(y.ebitda - y.da)
            assert y.pretax == pytest.approx(y.ebit - y.interest)
            assert y.net_income == pytest.approx(y.pretax - y.tax)


def test_tax_is_never_negative():
    for s in CASES:
        for y in s.years:
            assert y.tax >= 0


def test_cash_flow_identity():
    for s in CASES:
        for y in s.years:
            assert y.cfo == pytest.approx(y.net_income + y.da - y.delta_nwc)
            assert y.fcf == pytest.approx(y.cfo - y.capex)


def test_adjusted_ebitda_is_reported_plus_addbacks():
    for s in CASES:
        for y in s.years:
            assert y.adjusted_ebitda == pytest.approx(y.ebitda + y.total_addbacks)
            assert y.honest_ebitda <= y.adjusted_ebitda + 1e-9
            assert y.honest_ebitda >= y.ebitda - 1e-9


def test_every_case_has_an_addback_gap_to_argue_about():
    for s in CASES:
        gap = s.ltm.adjusted_ebitda - s.ltm.ebitda
        assert gap > 0, f"{s.id} has nothing to adjust"


def test_three_years_of_history_everywhere():
    for s in CASES:
        assert len(s.years) == 3
        assert s.years[-1].label.startswith("LTM")


# ---------------------------------------------------------------- capital structure
def test_tranche_ids_unique_within_a_case():
    for s in CASES:
        ids = [t.id for t in s.tranches]
        assert len(ids) == len(set(ids))


def test_ranks_are_ordered_and_secured_flags_consistent():
    for s in CASES:
        ranks = [t.rank for t in s.tranches]
        assert ranks == sorted(ranks), f"{s.id} tranches out of priority order"
        for t in s.tranches:
            if t.rank <= 4:
                assert t.secured, f"{s.id} {t.name} ranks senior but is unsecured"
            if t.rank >= 5:
                assert not t.secured, f"{s.id} {t.name} ranks junior but is marked secured"


def test_bid_is_below_ask_and_prices_are_sane():
    for s in CASES:
        for t in s.tranches:
            assert 0 < t.bid < t.ask <= 101, f"{s.id} {t.id} has a bad market"
        assert s.equity.bid <= s.equity.ask


def test_capital_structure_table_is_cumulative():
    for s in CASES:
        df = capital_structure(s)
        body = df[df["Tranche"] != "Less: cash"]
        cum = body["Cumulative $M"].tolist()
        assert cum == sorted(cum)
        assert cum[-1] == pytest.approx(body["Amount $M"].sum())


def test_leverage_through_rises_with_seniority():
    for s in CASES:
        levs = [s.leverage_through(t.rank) for t in s.tranches]
        assert levs == sorted(levs)


# ---------------------------------------------------------------- outcomes
def test_every_tranche_has_a_final_price():
    for s in CASES:
        for t in s.tranches:
            assert t.id in s.hidden.final_prices, f"{s.id} {t.id} has no outcome"
            assert 0 <= s.hidden.final_prices[t.id] <= 101


def test_fulcrum_names_a_real_tranche_or_is_empty():
    for s in CASES:
        f = s.hidden.fulcrum_id
        assert f == "" or f in {t.id for t in s.tranches}, f"{s.id} fulcrum {f!r} is not a tranche"


def test_fulcrum_is_the_most_senior_impaired_tranche():
    for s in CASES:
        f = s.hidden.fulcrum_id
        if not f:
            for t in s.tranches:
                assert s.hidden.final_prices[t.id] >= 95, f"{s.id} says no fulcrum but {t.id} is impaired"
            continue
        impaired = [t for t in s.tranches if s.hidden.final_prices[t.id] < 99.5]
        assert impaired, f"{s.id} names a fulcrum but nothing is impaired"
        assert min(impaired, key=lambda t: t.rank).id == f


def test_senior_recovers_at_least_as_much_as_junior():
    for s in CASES:
        by_rank = sorted(s.tranches, key=lambda t: t.rank)
        recs = [s.hidden.final_prices[t.id] for t in by_rank]
        for a, b in zip(recs, recs[1:]):
            assert a >= b - 1e-6, f"{s.id}: a junior tranche recovers more than a senior one"


def test_participation_beats_exclusion_where_both_exist():
    for s in CASES:
        for tid, up in s.hidden.participated_bonus.items():
            assert tid in s.hidden.excluded_penalty, f"{s.id} has a bonus but no penalty for {tid}"
            assert up > s.hidden.excluded_penalty[tid]


def test_outcome_recoveries_are_broadly_supported_by_a_waterfall():
    """The stated plan recoveries should be within 20 points of a mechanical waterfall.

    They are not identical, because a negotiated plan pays critical vendors in full, hands out
    warrants and settles claims. But they must not be fantasy.
    """
    for s in CASES:
        h = s.hidden
        if h.path == "recovers":
            continue
        admin_pct = h.admin_costs / h.ev_at_resolution
        # recovery_at already ranks any DIP that sits in the tranche stack ahead of everything
        wf = recovery_at(s, h.ev_at_resolution, admin_pct=admin_pct,
                         dip=h.dip_new_money).set_index("claim")
        for t in s.tranches:
            if "DIP" in t.name:
                continue
            if t.name not in wf.index:
                continue
            modelled = wf.loc[t.name, "recovery_pct"]
            stated = h.final_prices[t.id]
            assert abs(modelled - stated) <= 20, (
                f"{s.id} {t.id}: waterfall says {modelled:.0f}, case says {stated:.0f}")


# ---------------------------------------------------------------- documents and LME
def test_document_flags_are_well_formed():
    for s in CASES:
        d = s.docs
        assert d.repurchase_language in ("open_market", "any_purchase", "dutch_auction_only")
        assert d.guarantor_release in ("ceases_to_be_wholly_owned", "ceases_to_be_subsidiary")
        assert 0.5 <= d.required_lenders <= 1.0
        assert d.unrestricted_basket >= 0 and d.incremental_capacity >= 0


def test_vulnerability_score_is_bounded_and_ordered():
    scores = {s.id: vulnerability_score(s.docs)[0] for s in CASES}
    for v in scores.values():
        assert 0 <= v <= 100
    assert scores["NRTH"] < scores["CALD"], "a fortress indenture must score below a loose one"
    assert scores["HALC"] > 55, "Halcyon is meant to be wide open"


def test_strong_documents_block_every_structure():
    nrth = get_case("NRTH")
    assert not any(x.available for x in available_structures(nrth.docs))


def test_the_structure_that_actually_happened_was_available():
    mapping = {"dropdown": "dropdown", "uptier": "uptier", "double_dip": "double_dip"}
    for s in CASES:
        key = mapping.get(s.hidden.path)
        if not key:
            continue
        avail = {x.key for x in available_structures(s.docs) if x.available}
        assert key in avail, f"{s.id} resolved by {key} but the documents do not permit it"


def test_each_structure_explains_itself():
    for s in CASES:
        for x in available_structures(s.docs):
            assert len(x.why) > 40
            assert x.litigation_risk in ("low", "medium", "high")


# ---------------------------------------------------------------- analysis helpers
def test_income_statement_frame_shape():
    s = get_case("CALD")
    df = income_statement(s.years)
    assert list(df.columns) == [y.label for y in s.years]
    assert df.loc["Revenue"].iloc[-1] == pytest.approx(s.ltm.revenue)


def test_addback_bridge_respects_rejections():
    s = get_case("HALC")
    y = s.ltm
    all_on = addback_bridge(y)
    assert all_on["Amount $M"].sum() == pytest.approx(y.adjusted_ebitda)
    rejected = {lbl: False for lbl, _, _ in y.addbacks}
    from analysis.metrics import adjusted_ebitda
    assert adjusted_ebitda(y, rejected) == pytest.approx(y.ebitda)


def test_fcf_build_sums_to_its_own_total():
    for s in CASES:
        df = fcf_build(s.ltm)
        parts = df["$M"].iloc[:-1].sum()
        assert parts == pytest.approx(df["$M"].iloc[-1])


def test_credit_ratios_are_finite_and_sane():
    for s in CASES:
        r = credit_ratios(s)
        assert 0 < r["Gross leverage"] < 60
        assert r["Secured leverage"] <= r["Gross leverage"] + 1e-9
        assert r["Interest coverage"] > 0


def test_lease_adjustment_raises_leverage_for_lease_heavy_names():
    cald = get_case("CALD")
    r = credit_ratios(cald)
    assert r["Lease-adjusted leverage"] > r["Net leverage"]


def test_forecast_runs_and_responds_to_assumptions():
    s = get_case("PINE")
    base = forecast(s, ForecastAssumptions(revenue_growth=0.02, margin_change=0.0))
    down = forecast(s, ForecastAssumptions(revenue_growth=-0.06, margin_change=-0.01))
    assert len(base) == 3
    assert down["EBITDA"].iloc[-1] < base["EBITDA"].iloc[-1]
    assert down["Net leverage"].iloc[-1] > base["Net leverage"].iloc[-1]


def test_football_field_covers_every_method():
    for s in CASES:
        ff = football_field(s)
        assert {"Liquidation / asset value", "Market implied (current prices)"} <= set(ff["Method"])
        assert (ff["High $M"] >= ff["Low $M"]).all()


def test_market_implied_ev_is_positive_and_below_face_for_distressed_names():
    for s in CASES:
        v = market_implied_ev(s)
        assert v > 0
        if s.id in ("HALC", "TAMA", "MERI"):
            assert v < s.total_debt


def test_breakeven_ev_is_monotonic_in_seniority():
    s = get_case("PINE")
    be_1l = breakeven_ev(s, "PINE_1L")
    be_2l = breakeven_ev(s, "PINE_2L")
    assert be_1l < be_2l


def test_build_year_rejects_nothing_and_computes_margins():
    y = build_year(YearInput("T", 1000, 0.40, 0.20, da=50, interest=30, tax_rate=0.25,
                             capex=40, delta_nwc=10, addbacks=[("One off", 20, 0.5)]))
    assert y.ebitda == pytest.approx(200)
    assert y.adjusted_ebitda == pytest.approx(220)
    assert y.honest_ebitda == pytest.approx(210)
    assert y.ebit == pytest.approx(150)
    assert y.net_income == pytest.approx((150 - 30) * 0.75)


# ---------------------------------------------------------------- content quality
def test_every_case_has_substantial_written_context():
    for s in CASES:
        for field_name in ("situation", "why_capital"):
            text = getattr(s, field_name)
            assert len(text) > 300, f"{s.id}.{field_name} is too thin"


@pytest.mark.parametrize("s", list(CASES), ids=lambda s: s.id)
def test_the_adjusted_ebitda_the_prose_quotes_is_the_one_the_statements_compute(s):
    """Calderon's situation said $138M while its own add-backs summed to $162M."""
    text = " ".join([s.situation, s.business, s.management, s.industry, s.why_capital])
    stated = re.findall(r"adjusted (?:EBITDA|figure) (?:of|is) \$([\d,]+)M", text)
    for v in stated:
        assert float(v.replace(",", "")) == pytest.approx(s.years[-1].adjusted_ebitda, abs=1.0), \
            f"{s.id}: prose says ${v}M, the statements compute {s.years[-1].adjusted_ebitda:,.1f}"


@pytest.mark.parametrize("s", list(CASES), ids=lambda s: s.id)
def test_no_case_calls_a_positive_ebitda_break_even(s):
    """Meridian said it was at break-even 'on an EBITDA basis' on $68M of trailing EBITDA."""
    text = " ".join([s.situation, s.business, s.management] + [n.body for n in s.news])
    y = s.years[-1]
    if re.search(r"break-even on an EBITDA basis|EBITDA of approximately \$1M", text):
        assert y.ebitda / y.revenue < 0.02, f"{s.id}: EBITDA margin is {y.ebitda / y.revenue:.1%}"


@pytest.mark.parametrize("s", list(CASES), ids=lambda s: s.id)
def test_every_write_up_is_three_hundred_words(s):
    """The case standard in situations/CLAUDE.md. This test once counted characters, which let
    write-ups of 66 words through."""
    for field_name in ("industry", "business", "management"):
        words = len(getattr(s, field_name).split())
        assert words >= 300, f"{s.id}.{field_name} is {words} words"


@pytest.mark.parametrize("s", list(CASES), ids=lambda s: s.id)
def test_the_business_write_up_quotes_the_segment_note(s):
    """Pinewell's write-up described staffing and surgery centres while its 10-K reported
    clinics, diagnostics and home health. The prose and the note now say the same thing."""
    segs, corporate = segments(s)
    for seg in segs:
        assert f"${seg.revenue:,.0f}M" in s.business, f"{s.id}: {seg.name} revenue not in the write-up"
    assert f"${corporate:,.0f}M" in s.business, f"{s.id}: corporate cost not in the write-up"


def test_news_is_ordered_and_has_both_signal_and_noise():
    for s in CASES:
        days = [n.day for n in s.news]
        assert days == sorted(days), f"{s.id} news is out of order"
        assert len(s.news) >= 10
    noisy = sum(1 for s in CASES if any(not n.signal for n in s.news))
    assert noisy >= 4, "most cases should carry at least one single-source red herring"


def test_every_case_teaches_something_and_explains_the_outcome():
    for s in CASES:
        assert len(s.teaches) >= 4
        assert len(s.hidden.narrative) > 400
        assert len(s.hidden.lesson) > 200


def test_risk_flags_cover_gattos_eight_business_risks():
    expected = {"Secular decline", "Competitive dynamic", "Cyclicality", "Regulation",
                "Customer concentration", "Product concentration", "Fad or fashion", "Commodity exposure"}
    for s in CASES:
        assert set(s.risk_flags) == expected
        assert all(1 <= v <= 5 for v in s.risk_flags.values())


# ---------------------------------------------------------------- the plan of reorganisation
def test_plan_flows_tie_to_the_stated_recoveries():
    for s in CASES:
        h = s.hidden
        if h.path == "recovers":
            assert not h.plan_flows
            continue
        assert h.plan_flows, f"{s.id} resolves but has no plan"
        for t in s.tranches:
            flowed = sum(v for old, _, v in h.plan_flows if old == t.name)
            owed = t.amount * h.final_prices[t.id] / 100
            assert abs(flowed - owed) <= 3.0, (
                f"{s.id} {t.name}: plan distributes {flowed:.1f} but recovery implies {owed:.1f}")


def test_plan_flows_name_real_claims():
    for s in CASES:
        known = {t.name for t in s.tranches} | {
            "ABL revolver", "Trade and other unsecured", "Old equity", "Sponsor equity",
            "DIP facility", "First-out new money"}
        for old, _, _ in s.hidden.plan_flows:
            assert old in known, f"{s.id}: plan flow from unknown claim {old!r}"


def test_old_equity_is_cancelled_in_every_restructuring():
    for s in CASES:
        if s.hidden.path == "recovers":
            continue
        eq = [f for f in s.hidden.plan_flows if f[0] in ("Old equity", "Sponsor equity")]
        assert eq, f"{s.id} does not say what happens to the equity"
        assert all(v == 0.0 for _, _, v in eq)


def test_plan_total_does_not_exceed_distributable_value():
    for s in CASES:
        h = s.hidden
        if not h.plan_flows:
            continue
        distributed = sum(v for _, _, v in h.plan_flows)
        ceiling = h.ev_at_resolution + s.ltm.cash
        assert distributed <= ceiling + 1e-6, (
            f"{s.id} distributes {distributed:.0f} against {ceiling:.0f} of value")


# =============================================================================
# Every screen, rendered
#
# `QTR` threw a NameError for anyone who unlocked the filings. Two faults in one
# function: a line sat inside the `if` block *after* its `return`, so it never ran and
# left `qs` and `rr` unbound, and `working_capital` was imported in a different screen
# and used in this one. The terminal showed nothing at all, which reads like a gate
# rather than a crash.
#
# 1,512 tests passed with it broken, because none of them rendered a screen for a player
# who had actually done the work. The gated path was covered and the open one was not.
#
# These two run against the real `Game`, not a stand-in, because a stand-in is how you
# end up testing a shape the application does not have.
# =============================================================================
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
    broken = []
    for fn in T.SCREENS:
        try:
            out = T.render(g, fn, cid)
            if not isinstance(out.get("blocks"), list):
                broken.append(f"{cid} {fn}: no blocks")
        except Exception as e:                          # noqa: BLE001 - the point of the test
            broken.append(f"{cid} {fn}: {type(e).__name__}: {e}")
    return broken


def test_every_screen_renders_for_a_player_who_has_done_the_work(tmp_path, monkeypatch):
    """The one test that cannot be passed by a screen that throws."""
    from web import terminal as T
    g = _game(tmp_path, monkeypatch)
    everything = ("screened", "filings", "capstruct", "industry", "model", "comps",
                  "docs", "desk_colour", "called_in", "group", "counsel", "hearing")
    broken = []
    for cid in ("CALD", "PINE", "NRTH", "HALC"):
        for key in everything:
            g.career.knowledge.unlock(cid, key)
        broken += _render_all(g, cid)
    assert not broken, "screens that throw:\n  " + "\n  ".join(broken)


def test_every_screen_renders_for_a_player_who_has_done_nothing(tmp_path, monkeypatch):
    """And the gated path, which is the half that was already covered."""
    g = _game(tmp_path, monkeypatch)
    broken = _render_all(g, "TAMA")
    assert not broken, "screens that throw before any work:\n  " + "\n  ".join(broken)
