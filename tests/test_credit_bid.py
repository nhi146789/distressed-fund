"""The eighth resolution path: a Section 363 sale to the secured lenders by credit bid.

A secured creditor may bid its claim at face in a sale under Section 363 (§363(k); Gatto
ch. 16, pp. 454-455; Moyer p. 343). Red Lobster was bought by its DIP lender with the whole
DIP credit bid (red-lobster.txt pp. 15-16); Bird's stalking horse was a $71mm credit bid by
its second lien (pari-passu-bird-global.txt p. 9). The sale is free and clear (Houlihan;
pari-passu-cyxtera.txt pp. 8-9), and the price is paid out by priority.

These hold four things: the path is drawn only for archetypes where it fits and only where
the document lets the agent credit bid; its recoveries are the player's own waterfall at the
stated value; the bidding class, secured and where value breaks, ends up with the business;
and every class behind it gets only what the price leaves.
"""
from __future__ import annotations

from dataclasses import replace

import numpy as np
import pytest

import situations.procedural as p
from analysis.metrics import recovery_at
from situations.procedural import (ARCHETYPES, _choose_path, _permits, credit_bid_fits, generate,
                                   universe)

UNIVERSE = universe(20270111, 48)
SALES = [s for s in UNIVERSE if s.hidden.path == "credit_bid"]
FITS = {a.key for a in ARCHETYPES if "credit_bid" in a.paths}


def _arch(s):
    return next(a for a in ARCHETYPES if a.headline in s.one_liner or
                (a.key == "covenant_breach" and "covenant-lite document" in s.one_liner))


def test_the_universe_has_credit_bid_sales():
    assert len(SALES) >= 2, [s.hidden.path for s in UNIVERSE]


def test_only_where_a_sale_fits():
    """A melting business, a post-LME name or a filed case; never a cyclical at its trough,
    an early-stress covenant name or an LBO that has only missed its plan."""
    assert FITS == {"secular_decline", "post_lme", "in_court"}
    for s in SALES:
        assert _arch(s).key in FITS, s.id


def test_only_where_the_document_lets_the_agent_credit_bid():
    for s in SALES:
        assert s.docs.credit_bid_authority, s.id
        assert any("credit bid" in n for n in s.docs.notes), s.id
    blocked = replace(UNIVERSE[0].docs, credit_bid_authority=False)
    assert not _permits("credit_bid", blocked)
    assert _permits("credit_bid", replace(blocked, credit_bid_authority=True))
    # Drawn across many streams, a blocked document never draws the path.
    arch = next(a for a in ARCHETYPES if a.key == "in_court")
    drawn = {_choose_path(20270111, i, arch, blocked, True) for i in range(200)}
    assert "credit_bid" not in drawn and drawn
    allowed = {_choose_path(20270111, i, arch, replace(blocked, credit_bid_authority=True), True)
               for i in range(200)}
    assert "credit_bid" in allowed


def test_the_document_term_is_read_by_the_player_and_varies():
    """The term is a Step 6 flag like the others: in the notes the READ screen shows, and not
    the same in every document, or it would decide nothing."""
    with_it = [s for s in UNIVERSE if s.docs.credit_bid_authority]
    without = [s for s in UNIVERSE if not s.docs.credit_bid_authority]
    assert with_it and without
    for s in without:
        assert any("no credit bid provision" in n for n in s.docs.notes), s.id
        assert s.hidden.path != "credit_bid"


@pytest.mark.parametrize("s", SALES, ids=[s.id for s in SALES])
def test_the_recoveries_are_the_waterfall_at_the_stated_value(s):
    """Computed, not asserted: the player's own waterfall at the resolution value, with the
    costs and the DIP ahead, gives every class its stated final price."""
    h = s.hidden
    wf = recovery_at(s, h.ev_at_resolution, admin_pct=h.admin_costs / h.ev_at_resolution,
                     dip=h.dip_new_money).set_index("claim")
    assert h.dip_new_money > 0, "a sale case is funded to the auction by a DIP"
    for t in s.tranches:
        assert h.final_prices[t.id] == pytest.approx(min(100.0, wf.loc[t.name, "recovery_pct"]),
                                                     abs=0.06), (s.id, t.name)


@pytest.mark.parametrize("s", SALES, ids=[s.id for s in SALES])
def test_the_bidding_class_owns_the_business(s):
    h = s.hidden
    owners = [(name, v) for name, form, v in h.plan_flows if form.startswith("The business")]
    assert len(owners) == 1, owners
    (name, v), = owners
    bidder = next(t for t in s.tranches if t.name == name)
    assert bidder.id == h.fulcrum_id, "the class where value breaks is the one that bids"
    assert bidder.secured, "only a secured claim can be credit bid (§363(k))"
    assert 2 < h.final_prices[bidder.id] < 99
    assert v == pytest.approx(bidder.amount * h.final_prices[bidder.id] / 100, abs=0.1)
    assert h.equity_final == 0.0, "the old equity is not the buyer"
    assert not [f for f in h.plan_flows if "equity" in f[1].lower() or "warrant" in f[1].lower()], \
        "a sale is not a plan: no new equity is handed out"
    assert "Section 363" in h.narrative and bidder.name in h.narrative
    assert f"${v:,.0f}M of its claim" in h.narrative


@pytest.mark.parametrize("s", SALES, ids=[s.id for s in SALES])
def test_the_classes_ahead_are_paid_and_the_ones_behind_get_what_the_price_leaves(s):
    h = s.hidden
    bidder = s.tranche(h.fulcrum_id)
    flows = {name: (form, v) for name, form, v in h.plan_flows}
    for t in s.tranches:
        form, v = flows[t.name]
        f = h.final_prices[t.id]
        if t.rank < bidder.rank:
            assert f >= 99 and form.startswith("Repaid in cash"), (t.name, form, f)
        elif t.id != bidder.id:
            assert f <= h.final_prices[bidder.id], "no junior out-recovers the buyer"
            if form.startswith("Cancelled"):
                assert t.amount * f / 100 <= 0.5
            else:
                assert form.startswith("Cash left over")
                assert v == pytest.approx(t.amount * f / 100, abs=0.1)
    # What the classes behind receive is the estate less everything ahead of them and the bid.
    wf = recovery_at(s, h.ev_at_resolution, admin_pct=h.admin_costs / h.ev_at_resolution,
                     dip=h.dip_new_money)
    estate = max(0.0, h.ev_at_resolution + max(s.ltm.cash, 0.0) - h.admin_costs - h.dip_new_money)
    assert wf["paid"].sum() == pytest.approx(estate, abs=1.0)


def test_a_sale_needs_a_secured_bidder_partly_paid():
    s = SALES[0]
    first = s.tranches[0]
    final = {t.id: 50.0 for t in s.tranches}
    assert credit_bid_fits(s.tranches, final) == first.secured
    unsecured = [replace(t, secured=False) for t in s.tranches]
    assert not credit_bid_fits(unsecured, final)
    assert not credit_bid_fits(s.tranches, {t.id: 1.0 for t in s.tranches}), "nothing to bid with"
    assert not credit_bid_fits(s.tranches, {t.id: 100.0 for t in s.tranches}), "no one impaired"


def test_where_the_bidder_does_not_fit_the_name_takes_a_plan_instead(monkeypatch):
    """Force every impaired name to draw the sale: a name whose break falls in an unsecured
    class, or wipes the class out, must not end in a credit bid."""
    monkeypatch.setattr(p, "_choose_path", lambda seed, index, arch, docs, impaired:
                        "credit_bid" if impaired else "recovers")
    out = [generate(20270111, i) for i in range(48)]
    sales = [s for s in out if s.hidden.path == "credit_bid"]
    assert sales and len(sales) < len([s for s in out if s.hidden.path != "recovers"])
    for s in sales:
        bidder = s.tranche(s.hidden.fulcrum_id)
        assert bidder.secured and 2 < s.hidden.final_prices[bidder.id] < 99, s.id


def test_the_credit_bid_stream_moves_only_the_term_and_the_outcome(monkeypatch):
    base = [generate(20270111, i) for i in range(16)]
    monkeypatch.setattr(p, "CREDIT_BID_STREAM", p.CREDIT_BID_STREAM + 1)
    moved = [generate(20270111, i) for i in range(16)]
    for a, b in zip(base, moved):
        assert [y.ebitda for y in a.years] == [y.ebitda for y in b.years]
        assert [(t.name, t.amount, t.bid, t.ask) for t in a.tranches] == \
               [(t.name, t.amount, t.bid, t.ask) for t in b.tranches]
        assert replace(a.docs, credit_bid_authority=True, notes=a.docs.notes[:-1]) == \
               replace(b.docs, credit_bid_authority=True, notes=b.docs.notes[:-1])
    assert any(a.docs.credit_bid_authority != b.docs.credit_bid_authority for a, b in zip(base, moved))


def test_the_share_of_documents_with_the_term():
    share = np.mean([s.docs.credit_bid_authority for s in UNIVERSE])
    assert 0.6 <= share <= 0.95, share


def test_a_senior_paid_in_full_is_repaid_and_the_next_class_bids():
    """Where value breaks below the first class, the first is repaid in cash out of the price
    and the class where it breaks is the buyer: Bird's bidder was its second lien."""
    from situations.procedural import _plan_flows
    s = next(s for s in SALES if sum(t.secured for t in s.tranches) >= 2)
    first, second = s.tranches[0], s.tranches[1]
    assert first.secured and second.secured
    final = {t.id: 0.0 for t in s.tranches}
    final[first.id], final[second.id] = 100.0, 40.0
    assert credit_bid_fits(s.tranches, final)
    flows = {name: (form, v) for name, form, v in _plan_flows("credit_bid", s.tranches, final, None)}
    assert flows[first.name][0].startswith("Repaid in cash")
    assert flows[first.name][1] == pytest.approx(first.amount, abs=0.1)
    assert flows[second.name] == ("The business, bought by credit bid",
                                  round(second.amount * 0.40, 1))
    for t in s.tranches[2:]:
        assert flows[t.name][0].startswith("Cancelled")
