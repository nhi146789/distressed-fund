"""The extend-and-exchange: the two-step uptier that replaced the Serta form in 2025.

Source: `reference/text/quest-software-lme.txt` [p. 10], [p. 11] (Better Health, January
2025; Oregon Tool, February 2025). Lenders who accept a maturity extension become a class of
their own; that class is exchanged, pro rata within it, into super-priority debt. Pro rata
sharing applies only within a class, so neither an amendment to it nor a repurchase
exception is needed, which is what makes it harder to challenge than Serta's open market
purchase.

These hold: what the document must say for the route to open, which blockers stop it, its
litigation read, Halcyon's Serta story, the generator drawing it, and that it moves no price.
"""
from __future__ import annotations

from dataclasses import replace
from pathlib import Path

import pytest

from credit.lme import available_structures, best_route, permitting_clause, routes
from situations import procedural
from situations.blockers import KINDS, Blocker
from situations.library import get_case
from situations.model import DocTerms
from situations.procedural import generate, universe

ROOT = Path(__file__).resolve().parents[1]
EE = "uptier.extend_exchange"

# A document in which the extend-and-exchange is open: sharing binds by class, priming needs
# only a majority, and there is capacity for the new debt.
OPEN = dict(maintenance_covenant=None, covenant_headroom=None,
            repurchase_language="dutch_auction_only", repurchase_quote="Pro rata only.",
            subordination_sacred=False, sacred_rights_quote="Required Lenders.",
            required_lenders=0.501, trapdoor=False, unrestricted_basket=0.0,
            incremental_capacity=150.0, guarantor_release="ceases_to_be_subsidiary",
            intercompany_debt_capped=True, blockers=[], forum="New York",
            sharing_by_class=True)


def doc(**k) -> DocTerms:
    return DocTerms(**dict(OPEN, **k))


def ee(d: DocTerms):
    return next(r for r in routes(d, "uptier") if r.route == EE)


def uptier(d: DocTerms):
    return next(x for x in available_structures(d) if x.key == "uptier")


# --------------------------------------------------------------------------- the source
def test_the_source_describes_the_two_steps():
    """Anchored to the newsletter, not to the code: the pages cited say what the route does."""
    text = (ROOT / "reference/text/quest-software-lme.txt").read_text()
    p10 = text[text.index("[p. 10]"):text.index("[p. 11]")]
    p11 = text[text.index("[p. 11]"):text.index("[p. 12]")]
    assert "extend-and-exchange" in p10 and "December 31, 2024" in p10
    assert "Better Health" in p10 and "Oregon Tool" in p10
    assert "maturity extension" in p10 and "separate class" in p10
    assert "same class" in p11 and "litigation-resistant" in p11


# --------------------------------------------------------------------------- what the document must say
def test_it_is_the_route_a_sponsor_takes_where_the_document_allows_it():
    d = doc()
    r = best_route(d, "uptier")
    assert r.route == EE and r.carve is None and not r.waiver
    s = uptier(d)
    assert s.available and s.route == EE and "Extend-and-exchange" in s.name
    assert "class of their own" in s.why and "Better Health" in s.why


def test_sharing_across_the_whole_facility_shuts_it():
    d = doc(sharing_by_class=False)
    assert not ee(d).open and "every lender" in ee(d).reason
    # The Serta route is still there: only the newer form needs sharing to bind by class.
    assert best_route(d, "uptier").route == "uptier.subordination"


def test_a_sacred_subordination_right_shuts_it():
    d = doc(subordination_sacred=True)
    assert not ee(d).open and "sacred right" in ee(d).reason
    assert best_route(d, "uptier").route == "uptier.waterfall"


def test_no_capacity_for_the_priming_debt_shuts_it():
    assert best_route(doc(incremental_capacity=0.0), "uptier") is None


@pytest.mark.parametrize("lang", ["open_market", "any_purchase", "dutch_auction_only"])
def test_it_needs_no_repurchase_exception(lang):
    """Nothing is bought, so the repurchase words neither open nor shut it [p. 11]."""
    assert best_route(doc(repurchase_language=lang), "uptier").route == EE


# --------------------------------------------------------------------------- blockers
def test_the_serta_uptier_blocker_and_the_omni_blocker_stop_it():
    """The Serta uptier blocker catches anything with the same effect as subordination, and
    the omni-blocker is defined by outcome, including changed maturity."""
    for kind in ("serta_uptier", "omni"):
        assert EE in KINDS[kind].blocks
        d = doc(subordination_sacred=True, lme_blockers=[Blocker(kind)]) if kind == "serta_uptier" \
            else doc(lme_blockers=[Blocker(kind)])
        assert not ee(d).open and KINDS[kind].name in ee(d).reason


def test_nydj_does_not_stop_it():
    """It amends neither the waterfall nor the sharing provision [p. 11], so the NYDJ blocker,
    which protects exactly those, does not reach it."""
    assert EE not in KINDS["nydj"].blocks
    assert best_route(doc(lme_blockers=[Blocker("nydj")]), "uptier").route == EE


@pytest.mark.parametrize("carve", list(KINDS["serta_uptier"].carve_outs))
def test_the_serta_carve_outs_open_it_exactly_where_they_open_the_serta_route(carve):
    """It still primes the lenders left behind, so a carve-out reopens it only where it
    reopens priming under a separate agreement."""
    d = doc(subordination_sacred=True, lme_blockers=[Blocker("serta_uptier", (carve,))])
    co = KINDS["serta_uptier"].carve_outs[carve]
    assert ee(d).open == (EE in co.lets_through)
    assert (EE in co.lets_through) == ("uptier.subordination" in co.lets_through)
    if ee(d).open:
        assert best_route(d, "uptier").route == EE and uptier(d).carve_out == carve


# --------------------------------------------------------------------------- litigation
def test_its_litigation_read_is_low_and_cited_where_the_serta_form_would_be_high():
    d = doc(repurchase_language="open_market", forum="Fifth Circuit")
    s = uptier(d)
    assert s.litigation_risk == "low"
    assert "quest-software-lme.txt, p. 11" in s.litigation_note and "Serta" in s.litigation_note
    assert "open market" in s.litigation_note
    shut = uptier(replace(d, sharing_by_class=False))
    assert shut.route == "uptier.subordination" and shut.litigation_risk == "high"


def test_a_carve_out_still_raises_its_read():
    d = doc(subordination_sacred=True, lme_blockers=[Blocker("serta_uptier", ("new_money_only",))])
    s = uptier(d)
    assert s.route == EE and s.litigation_risk == "high" and "carve-out" in s.litigation_note


def test_the_permitting_clause_names_the_sharing_provision():
    assert "same class" in permitting_clause("uptier", doc())


# --------------------------------------------------------------------------- Halcyon
def test_halcyon_is_still_the_serta_fact_pattern():
    """Halcyon's lesson is the open market purchase words in the Fifth Circuit; its sharing
    provision reaches every lender, so the newer route is shut, and the page says why."""
    d = get_case("HALC").docs
    assert not d.sharing_by_class and not ee(d).open
    s = uptier(d)
    assert s.route == "uptier.subordination" and s.litigation_risk == "high"
    assert any("extend-and-exchange" in n for n in d.notes)


# --------------------------------------------------------------------------- the generator
def test_the_generator_draws_both_kinds_of_sharing_and_names_the_route():
    u = universe()
    by_class = [s for s in u if s.docs.sharing_by_class]
    assert 0.5 < len(by_class) / len(u) < 0.9
    for s in u:
        assert any(("among the Lenders of each Class" in n) == s.docs.sharing_by_class
                   and "Section 2.18" in n for n in s.docs.notes), s.id
    taken = [s for s in u if s.hidden.path == "uptier" and best_route(s.docs, "uptier").route == EE]
    assert taken, "no generated uptier is an extend-and-exchange"
    for s in taken:
        assert "extend" in s.hidden.narrative.lower(), s.id
        assert "same class" in s.hidden.lesson, s.id


def test_the_sharing_stream_moves_no_price_and_no_path(monkeypatch):
    """The route is only open where the Serta route already is, so whether sharing binds by
    class decides how the uptier is done, never whether, and never what anyone recovers:
    recoveries still come from the one waterfall."""
    base = [generate(20270111, i) for i in range(48)]
    monkeypatch.setattr(procedural, "SHARING_BY_CLASS_SHARE", 1.0)
    moved = [generate(20270111, i) for i in range(48)]
    assert any(a.docs.sharing_by_class != b.docs.sharing_by_class for a, b in zip(base, moved))
    for a, b in zip(base, moved):
        assert a.hidden.path == b.hidden.path
        assert a.hidden.final_prices == b.hidden.final_prices
        assert [(t.id, t.bid, t.ask) for t in a.tranches] == [(t.id, t.bid, t.ask) for t in b.tranches]
        assert replace(a.docs, sharing_by_class=False, notes=[]) == \
            replace(b.docs, sharing_by_class=False, notes=[])
