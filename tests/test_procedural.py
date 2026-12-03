"""The generated universe must hold to the same standard as the authored cases.

Nothing here checks that a company is interesting. These check that it is *honest*: that
its statements reconcile, that its stated resolution is one its own enterprise value
supports, that no junior tranche recovers more than a senior one, that the resolution path
is permitted by the document the generator wrote, and that the same seed gives the same
world.
"""
from __future__ import annotations

import re
from collections import Counter

import pytest

from analysis.metrics import capital_structure, credit_ratios, recovery_at
from credit.lme import available_structures
from situations.procedural import PATH_STRUCTURE, generate, universe
from situations.reporting import segments

N = 48
UNIVERSE = universe(20270111, N)


def test_the_universe_is_the_size_asked_for_with_unique_ids():
    assert len(UNIVERSE) == N
    assert len({s.id for s in UNIVERSE}) == N
    assert len({t.id for s in UNIVERSE for t in s.tranches}) == sum(len(s.tranches) for s in UNIVERSE)


@pytest.mark.parametrize("s", UNIVERSE, ids=[s.id for s in UNIVERSE])
def test_statements_reconcile(s):
    for y in s.years:
        assert y.gross_profit == pytest.approx(y.revenue - y.cogs, abs=1e-6)
        assert y.ebitda == pytest.approx(y.gross_profit - y.sga, abs=1e-6)
        assert y.ebit == pytest.approx(y.ebitda - y.da, abs=1e-6)
        assert y.net_income == pytest.approx(y.pretax - y.tax, abs=1e-6)
        assert y.fcf == pytest.approx(y.cfo - y.capex, abs=1e-6)
        assert y.honest_ebitda <= y.adjusted_ebitda + 1e-9
        assert y.ebitda <= y.honest_ebitda + 1e-9


@pytest.mark.parametrize("s", UNIVERSE, ids=[s.id for s in UNIVERSE])
def test_capital_structure_sums_to_reported_debt(s):
    cs = capital_structure(s)
    debt_rows = cs[cs["Tranche"] != "Less: cash"]
    assert debt_rows["Amount $M"].sum() == pytest.approx(s.total_debt + s.abl_drawn, abs=0.5)
    # Leverage through each layer must be monotonic: a lower tranche is never less levered.
    through = debt_rows["Leverage through"].tolist()
    assert through == sorted(through), f"{s.id}: cumulative leverage {through} is not monotonic"


@pytest.mark.parametrize("s", UNIVERSE, ids=[s.id for s in UNIVERSE])
def test_prices_are_two_way_and_inside_sane_bounds(s):
    for t in s.tranches:
        assert t.bid < t.ask, f"{t.id} is crossed"
        assert 1.0 <= t.bid <= 102.0 and t.ask <= 103.0
        assert t.amount > 0 and t.months_to_maturity > 0
    assert s.equity.bid < s.equity.ask


@pytest.mark.parametrize("s", UNIVERSE, ids=[s.id for s in UNIVERSE])
def test_seniority_is_respected_at_resolution(s):
    """A junior tranche may never recover more than a senior one."""
    ranked = sorted(s.tranches, key=lambda t: t.rank)
    prices = [s.hidden.final_prices[t.id] for t in ranked]
    for senior, junior in zip(prices, prices[1:]):
        assert junior <= senior + 0.5, f"{s.id}: {prices} inverts priority"


@pytest.mark.parametrize("s", UNIVERSE, ids=[s.id for s in UNIVERSE])
def test_stated_recoveries_are_supported_by_a_waterfall(s):
    """The same standard the authored cases are held to: within 20 points.

    A restructuring is a negotiation, so a class can do better or worse than mechanical
    priority. It cannot do twenty points better without an explanation.
    """
    h = s.hidden
    if h.path == "recovers":
        pytest.skip("no distribution: the paper is refinanced, not restructured")
    admin_pct = h.admin_costs / max(h.ev_at_resolution, 1)
    # The DIP ranks ahead of every prepetition claim, as it does for the authored six.
    wf = recovery_at(s, h.ev_at_resolution, admin_pct=admin_pct,
                     dip=h.dip_new_money).set_index("claim")
    for t in s.tranches:
        if t.name in wf.index:
            assert abs(wf.loc[t.name, "recovery_pct"] - h.final_prices[t.id]) <= 20, \
                f"{s.id} {t.name}: stated {h.final_prices[t.id]}, waterfall " \
                f"{wf.loc[t.name, 'recovery_pct']:.1f}"


@pytest.mark.parametrize("s", UNIVERSE, ids=[s.id for s in UNIVERSE])
def test_the_plan_never_distributes_more_than_the_estate_holds(s):
    distributed = sum(f[2] for f in s.hidden.plan_flows if "Cancelled" not in f[1])
    recovered = sum(t.amount * s.hidden.final_prices[t.id] / 100 for t in s.tranches)
    assert distributed <= recovered * 1.02 + 1.0


@pytest.mark.parametrize("s", UNIVERSE, ids=[s.id for s in UNIVERSE])
def test_the_resolution_path_is_permitted_by_the_documents(s):
    """The generator may not assert an uptier against a document that forbids one."""
    key = PATH_STRUCTURE.get(s.hidden.path)
    if key is None:
        return
    structures = {a.key: a for a in available_structures(s.docs)}
    assert structures[key].available, \
        f"{s.id}: resolves by {s.hidden.path} but the document blocks it — {structures[key].why}"


@pytest.mark.parametrize("s", UNIVERSE, ids=[s.id for s in UNIVERSE])
def test_every_case_carries_what_a_case_must_carry(s):
    for field_name in ("industry", "business", "management"):
        words = len(getattr(s, field_name).split())
        assert words >= 300, f"{s.id}.{field_name} is {words} words; a case carries 300 or more"
    assert len(s.news) >= 10
    assert any(not n.signal for n in s.news), "no red herring"
    assert len(s.risk_flags) == 8 and all(1 <= v <= 5 for v in s.risk_flags.values())
    assert len(s.comps) >= 4 and len(s.asset_values) >= 2
    assert s.hidden.fulcrum_id in {t.id for t in s.tranches}
    assert s.hidden.lesson and s.hidden.narrative
    assert sum(src for _, src, _ in s.sources_uses) > 0


@pytest.mark.parametrize("s", UNIVERSE, ids=[s.id for s in UNIVERSE])
def test_leverage_is_a_number_a_credit_analyst_would_recognise(s):
    r = credit_ratios(s)
    assert 0.5 < r["Gross leverage"] < 60, f"{s.id}: {r['Gross leverage']:.1f}x gross"
    assert r["Net leverage"] <= r["Gross leverage"] + 1e-6
    assert r["Secured leverage"] <= r["Gross leverage"] + 1e-6
    # Lease-adjusted leverage is struck on net debt plus 8x rent over EBITDAR, so it only
    # exceeds net leverage while net leverage is below 8x. Above that, capitalising the
    # leases genuinely lowers the ratio, which is why it is quoted alongside and not instead.
    if r["Net leverage"] < 7.5:
        assert r["Lease-adjusted leverage"] >= r["Net leverage"] - 1e-6
    assert 0.5 < r["Interest coverage"] < 25, "a credit with no interest expense is not a credit"


def test_the_same_seed_gives_the_same_company():
    a, b = generate(20270111, 17), generate(20270111, 17)
    assert a.id == b.id and a.name == b.name
    assert [t.bid for t in a.tranches] == [t.bid for t in b.tranches]
    assert a.hidden.final_prices == b.hidden.final_prices


def test_a_company_is_unaffected_by_how_many_others_exist():
    small, large = universe(20270111, 12), universe(20270111, N)
    one = next(s for s in small if s.id == small[5].id)
    same = next(s for s in large if s.id == one.id)
    assert one.name == same.name and one.hidden.path == same.hidden.path
    assert [t.bid for t in one.tranches] == [t.bid for t in same.tranches]


def test_a_different_seed_gives_a_different_world():
    assert [s.name for s in universe(1, 12)] != [s.name for s in universe(2, 12)]


def test_the_universe_is_not_uniformly_distressed():
    """A screen on which everything is broken teaches nothing about triage."""
    cheapest = [min(t.mid for t in s.tranches) for s in UNIVERSE]
    assert sum(1 for p in cheapest if p < 70) >= 6, "nothing is distressed"
    assert sum(1 for p in cheapest if p > 85) >= 6, "everything is distressed"
    assert len({s.stage for s in UNIVERSE}) >= 4
    assert len({s.hidden.path for s in UNIVERSE}) >= 4
    assert len({s.sector for s in UNIVERSE}) >= 6


def _sentences(text: str) -> set[str]:
    return {x.strip() for x in re.split(r"(?<=[.:;])\s+|\n\n", text) if len(x.strip()) > 40}


@pytest.mark.parametrize("field_name", ["industry", "business", "management"])
def test_the_write_ups_are_not_one_template(field_name):
    """Forty-eight names that share their prose read as one name. No sentence of any length
    may appear in more than half of them; before the write-ups were deepened, the opening of
    the business and industry write-ups appeared in all 48."""
    seen = Counter(x for s in UNIVERSE for x in _sentences(getattr(s, field_name)))
    worst, n = seen.most_common(1)[0]
    assert n <= N // 2, f"{field_name}: '{worst[:70]}...' appears in {n} of {N} names"


@pytest.mark.parametrize("s", UNIVERSE, ids=[s.id for s in UNIVERSE])
def test_the_business_write_up_describes_the_segments_the_10k_reports(s):
    """The write-up once named a random segment count and a random EBITDA split that the
    segment note did not report. It now reads the note; this holds it to it."""
    segs, corporate = segments(s)
    assert f"It reports {len(segs)} segments" in s.business
    for seg in segs:
        assert f"{seg.name}, ${seg.revenue:,.0f}M of revenue" in s.business, f"{s.id}: {seg.name} missing"
    assert f"${corporate:,.0f}M of corporate cost" in s.business
    ltm = s.years[-1]
    assert f"reported ${ltm.ebitda:,.0f}M of EBITDA before add-backs" in s.business


@pytest.mark.parametrize("s", UNIVERSE, ids=[s.id for s in UNIVERSE])
def test_the_write_ups_carry_no_answer_and_no_contradiction(s):
    """Shown before COMMIT, so they may not carry the resolution or the honest EBITDA, and
    they may not describe a covenant the document does not have."""
    text = s.industry + s.business + s.management
    assert s.hidden.path_label not in text
    # The business write-up once opened on the honest EBITDA, which is Step 3(a)'s answer.
    assert "of trailing EBITDA" not in s.business and "add-backs a lender would accept" not in text
    if s.docs.maintenance_covenant is None:
        assert "covenant test" not in text and "against the covenant" not in text
    assert "$-" not in text


@pytest.mark.parametrize("s", UNIVERSE, ids=[s.id for s in UNIVERSE])
def test_the_one_liner_promises_no_covenant_the_document_lacks(s):
    """The covenant-breach archetype is dealt its document like every other; two of its five
    names were covenant-lite and still described 'a maintenance covenant about to be tripped'."""
    if s.docs.maintenance_covenant is None:
        assert "covenant about to be tripped" not in s.one_liner, s.id


# --------------------------------------------------------------------------- the stack
# A real distressed name carries four to seven classes, and most of the hard questions —
# where value runs out, who is primed, what pari passu means when two bonds mature years
# apart — live in the middle of the stack. These hold the generated stacks to that.

MONTH = ["Jan", "Feb", "Mar", "Apr", "May", "Jun", "Jul", "Aug", "Sep", "Oct", "Nov", "Dec"]


def test_the_stacks_are_deep_and_varied():
    counts = sorted(len(s.tranches) for s in UNIVERSE)
    assert counts[len(counts) // 2] >= 4, f"median {counts[len(counts) // 2]} classes"
    assert sum(c >= 5 for c in counts) >= 6
    # Deep layers have to look different from shallow ones on the screen, or the depth
    # teaches nothing: below the first class, prices spread out down the stack.
    gaps = [s.tranches[0].mid - s.tranches[-1].mid for s in UNIVERSE if len(s.tranches) >= 4]
    assert sorted(gaps)[len(gaps) // 2] >= 25, "the bottom of a deep stack should not trade with the top"
    # Priced off par, every early-stress class sat above 52 whatever it could recover. Priced
    # off what it promises, a long junior note trades like one.
    juniors = sorted(s.tranches[-1].mid for s in UNIVERSE
                     if len(s.tranches) >= 3 and s.stage == "Early stress" and s.tranches[-1].rank >= 5)
    assert juniors and juniors[len(juniors) // 2] < 50, juniors
    assert sum(any(t.rank == 6 for t in s.tranches) for s in UNIVERSE) >= 8, "a layer below the senior notes"
    assert sum(any(t.rank == 4 for t in s.tranches) for s in UNIVERSE) >= 15, "second liens"
    pari = sum(any(c >= 2 for c in Counter(t.rank for t in s.tranches if not t.secured).values())
               for s in UNIVERSE)
    assert pari >= 6, "two unsecured series of one rank, maturing apart"


# Yield each seniority demands while performing: the spread grid by rating (situations/
# CLAUDE.md, Calibration), the issuer at B and a notch per step down. Written out here, and
# the bond valued by summing its cash flows, so the check does not lean on the generator's
# own formula.
_GRID = {2: 450, 3: 450, 4: 800, 5: 950, 6: 1250}


def _promised(s, t):
    y = 0.0435 + _GRID[t.rank] / 10000
    T = max(t.months_to_maturity / 12, 0.25)
    if "PIK" in t.coupon:
        return 100 * (1 + t.cash_coupon) ** T / (1 + y) ** T
    times = [T - k for k in range(int(T) + 1) if T - k > 0]
    return sum(100 * t.cash_coupon / (1 + y) ** u for u in times) + 100 / (1 + y) ** T


@pytest.mark.parametrize("s", UNIVERSE, ids=[s.id for s in UNIVERSE])
def test_the_stack_is_ordered_and_honest(s):
    ts = s.tranches
    assert len({t.name for t in ts}) == len(ts), "the waterfall keys on the name"
    assert all(len(t.name) <= 30 for t in ts), "the CAP name column is 30 wide; a cut name loses its year"
    assert [t.rank for t in ts] == sorted(t.rank for t in ts), "senior first: tranches[0] is read as senior"
    secured = [t.rank for t in ts if t.secured]
    assert len(secured) == len(set(secured)), "the waterfall pays one rank's secured claims in list order"
    for a in ts:
        for b in ts:
            if b.rank > a.rank:
                assert b.mid <= a.mid + 1e-9, f"{b.name} quoted above {a.name}"
                assert b.months_to_maturity >= a.months_to_maturity
            if b.rank == a.rank:
                assert s.hidden.final_prices[a.id] == s.hidden.final_prices[b.id], "pari passu"
                # Equal claims in a default, so any gap in price is what each promises while
                # the company keeps paying: the richer promise never quotes lower.
                pa, pb = (_promised(s, a), _promised(s, b))
                if pa > pb + 3:
                    assert a.mid >= b.mid - 0.01, f"{a.name} promises more and quotes less"
    for t in ts:
        assert ("PIK" in t.coupon) == ("PIK" in t.name), t.name


@pytest.mark.parametrize("s", UNIVERSE, ids=[s.id for s in UNIVERSE])
def test_a_printed_maturity_is_its_months_to_maturity(s):
    """Counted from December 2026, the as-of month. One fact, not two."""
    for t in s.tranches:
        k = 11 + t.months_to_maturity
        assert t.maturity == f"{MONTH[k % 12]} {2026 + k // 12}", t.name
        m = re.search(r"due (\d{4})", t.name)
        if m:
            assert int(m.group(1)) == 2026 + k // 12, t.name


def test_the_stack_stream_moves_nothing_but_the_stack(monkeypatch):
    """The structure has a random stream of its own, so it can change without moving the
    statements, the valuation, the document or the resolution path."""
    import situations.procedural as p
    base = [generate(20270111, i) for i in range(12)]
    monkeypatch.setattr(p, "STACK_STREAM", p.STACK_STREAM + 1)
    moved = [generate(20270111, i) for i in range(12)]
    for a, b in zip(base, moved):
        assert [y.revenue for y in a.years] == [y.revenue for y in b.years]
        assert [y.ebitda for y in a.years] == [y.ebitda for y in b.years]
        assert a.docs == b.docs and a.comps == b.comps and a.hidden.path == b.hidden.path
        assert a.equity.shares == b.equity.shares
        assert sum(t.amount for t in a.tranches) == pytest.approx(sum(t.amount for t in b.tranches), abs=1)
    assert any([t.name for t in a.tranches] != [t.name for t in b.tranches] for a, b in zip(base, moved))


def test_a_liquidity_wall_has_a_wall():
    """The archetype promises a maturity inside eighteen months; the stack has to keep it."""
    walls = [s for s in UNIVERSE if "maturity inside eighteen months" in s.one_liner]
    assert walls
    for s in walls:
        assert min(t.months_to_maturity for t in s.tranches) <= 18, s.id


@pytest.mark.parametrize("s", UNIVERSE, ids=[s.id for s in UNIVERSE])
def test_the_sources_and_uses_describe_the_buyout_not_the_exchange(s):
    """Paper created by a later exchange cannot have been raised at close, and the debt the
    buyout raised is the debt outstanding: an exchange at par moves claims, not their sum."""
    debt = [(label, a) for label, a, _ in s.sources_uses if a and label != "Sponsor equity"]
    assert not [label for label, _ in debt if "Exchange" in label], debt
    assert sum(a for _, a in debt) == pytest.approx(sum(t.amount for t in s.tranches), abs=0.5)


# --------------------------------------------------------------------------- the paths
OUT_OF_COURT = ("uptier", "dropdown", "nonprorata")


def test_the_paths_are_spread_and_the_lmes_are_met():
    """Taking the first permitted path let a prepack, which needs no permission, win almost
    everywhere: 20 of 48, with one drop-down and one non-pro-rata exchange in the universe."""
    c = Counter(s.hidden.path for s in UNIVERSE)
    for path in OUT_OF_COURT:
        assert c[path] >= 3, c
    assert max(c.values()) <= 0.40 * N, c
    # Roughly 55-65% of defaults resolve out of court in the current regime (Calibration).
    # Measured on names not already in a process, which is where that choice is still open.
    open_ = [s for s in UNIVERSE if s.stage not in ("Post-LME", "In Chapter 11")
             and s.hidden.path != "recovers"]
    share = sum(s.hidden.path in OUT_OF_COURT for s in open_) / len(open_)
    assert 0.45 <= share <= 0.75, round(share, 2)


def test_the_path_stream_moves_nothing_but_the_outcome(monkeypatch):
    import situations.procedural as p
    base = [generate(20270111, i) for i in range(16)]
    monkeypatch.setattr(p, "PATH_STREAM", p.PATH_STREAM + 1)
    moved = [generate(20270111, i) for i in range(16)]
    for a, b in zip(base, moved):
        assert [y.ebitda for y in a.years] == [y.ebitda for y in b.years]
        assert [(t.name, t.amount, t.bid, t.ask) for t in a.tranches] == \
               [(t.name, t.amount, t.bid, t.ask) for t in b.tranches]
        assert a.docs == b.docs and a.comps == b.comps
    assert any(a.hidden.path != b.hidden.path for a, b in zip(base, moved))


# --------------------------------------------------------------------------- the endings
# Every generated name ends in a story of its own, at the authored six's depth: the
# transaction and the clause behind it, the value and where it broke, every class from its
# price today to what it received, the group against the outsiders, and a lesson naming
# the trade. These hold it to that.

def _words(t):
    return len(t.split())


@pytest.mark.parametrize("s", UNIVERSE, ids=[s.id for s in UNIVERSE])
def test_the_ending_is_long_enough_to_be_a_story(s):
    assert _words(s.hidden.narrative) >= 180, _words(s.hidden.narrative)
    assert _words(s.hidden.lesson) >= 70, _words(s.hidden.lesson)


@pytest.mark.parametrize("s", UNIVERSE, ids=[s.id for s in UNIVERSE])
def test_the_ending_tells_this_names_own_facts(s):
    h, n = s.hidden, s.hidden.narrative
    assert f"${h.ev_at_resolution:,.0f}M" in n
    for t in s.tranches:
        assert f"The {t.name}, quoted at {t.mid:.0f}" in n, t.name
        assert f"finished at {h.final_prices[t.id]:.0f}" in n, t.name
    if h.path == "nonprorata":
        assert s.docs.repurchase_quote.strip().rstrip(".") in n
    if h.path == "uptier":
        assert s.docs.sacred_rights_quote.strip().rstrip(".") in n
    if h.dip_new_money:
        assert f"${h.dip_new_money:,.0f}M" in n


def test_no_ending_is_a_template():
    """With the name masked, no sentence of an ending appears in more than a quarter of names."""
    c = Counter()
    for s in UNIVERSE:
        txt = f"{s.hidden.narrative} {s.hidden.lesson}".replace(s.name, "X").replace(s.name.split()[0], "X")
        for sent in {x for x in re.split(r"(?<=[.])\s+", txt) if x}:
            c[sent] += 1
    sent, k = c.most_common(1)[0]
    assert k <= N // 4, f"{k} names share: {sent}"


@pytest.mark.parametrize("s", UNIVERSE, ids=[s.id for s in UNIVERSE])
def test_a_restructuring_impairs_someone_and_a_recovery_does_not(s):
    """An LME or a filing that paid every class in full was no restructuring; eight names once
    ended that way. A recovery is a refinancing, near par for every class."""
    finals = [s.hidden.final_prices[t.id] for t in s.tranches]
    if s.hidden.path == "recovers":
        assert min(finals) >= 94
    else:
        assert min(finals) < 99


@pytest.mark.parametrize("s", UNIVERSE, ids=[s.id for s in UNIVERSE])
def test_the_group_and_the_outsiders(s):
    """Where the path divides a class, joining the group is worth the cited 11-15 points, the
    split conserves the class's recovery, and the ending says both prices. Elsewhere there is
    no group to join."""
    h = s.hidden
    if h.path not in ("uptier", "dropdown", "nonprorata", "double_dip"):
        assert not h.participated_bonus and not h.excluded_penalty
        return
    (tid, inside), = h.participated_bonus.items()
    outside = h.excluded_penalty[tid]
    assert inside > outside
    if inside < 100:
        assert 11 <= inside - outside <= 15.05, inside - outside
    t = s.tranche(tid)
    assert 2 < h.final_prices[tid] < 99, "a divided class has something to divide"
    flows = [v for name, form, v in h.plan_flows if name == t.name]
    if h.path in ("uptier", "dropdown", "nonprorata"):
        assert sum(flows) == pytest.approx(t.amount * h.final_prices[tid] / 100, abs=0.6 + 0.01 * t.amount)
    assert f"Inside the group it was worth {inside:.0f}; outside it, {outside:.0f}" in h.narrative


@pytest.mark.parametrize("s", UNIVERSE, ids=[s.id for s in UNIVERSE])
def test_court_needs_new_money_and_an_lme_has_no_plan(s):
    h = s.hidden
    if h.path in ("freefall", "double_dip"):
        assert h.dip_new_money > 0
    if h.path in ("uptier", "dropdown", "nonprorata", "recovers"):
        assert h.dip_new_money == 0
        assert not [f for f in h.plan_flows if "equity" in f[1].lower() or "exit" in f[1].lower()]


@pytest.mark.parametrize("s", UNIVERSE, ids=[s.id for s in UNIVERSE])
def test_the_lesson_names_the_best_trade_on_the_numbers(s):
    """Computed here from the prices and the outcome, not from the generator's own choice."""
    h = s.hidden
    rows = [(t.name, t.mid, h.final_prices[t.id]) for t in s.tranches if t.mid >= 3]
    eq = (s.equity.bid + s.equity.ask) / 2
    if eq >= 3:
        rows.append(("equity", eq, h.equity_final))
    best = max(rows, key=lambda r: r[2] / r[1])
    assert best[0] in h.lesson.split("\n\n")[1], best


def test_the_ending_stream_moves_nothing_but_the_consequences(monkeypatch):
    import situations.procedural as p
    base = [generate(20270111, i) for i in range(24)]
    monkeypatch.setattr(p, "ENDING_STREAM", p.ENDING_STREAM + 1)
    moved = [generate(20270111, i) for i in range(24)]
    for a, b in zip(base, moved):
        assert [y.ebitda for y in a.years] == [y.ebitda for y in b.years]
        assert [(t.name, t.bid, t.ask) for t in a.tranches] == [(t.name, t.bid, t.ask) for t in b.tranches]
        assert a.hidden.path == b.hidden.path and a.docs == b.docs
    assert any((a.hidden.dip_new_money, a.hidden.participated_bonus) !=
               (b.hidden.dip_new_money, b.hidden.participated_bonus) for a, b in zip(base, moved))


def test_recovery_is_mostly_a_cyclical_story():
    """Valued on the trailing year as if its decline had stopped, every maturity-wall name and
    most decliners recovered: 18 of 48. A business losing ground is worth next year's
    earnings, so recoveries are now mostly cyclicals, where recovering is the lesson."""
    rec = [s for s in UNIVERSE if s.hidden.path == "recovers"]
    assert len(rec) <= 0.30 * N, len(rec)
    assert sum(s.stage == "Cyclical trough" for s in rec) * 2 >= len(rec)
