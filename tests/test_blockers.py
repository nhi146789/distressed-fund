"""The named LME blockers and their carve-outs (Banking Law Journal, March 2026, pp. 122-127).

Each blocker must refuse the route it names; each carve-out the guide lists must either let
that route through or, where it only narrows the blocker, leave it shut; a blocker that is
not a sacred right can be waived by the majority (p. 122); and a generated document still
decides its own path.
"""
from __future__ import annotations

import re
from dataclasses import replace
from pathlib import Path

import numpy as np
import pytest

from credit.lme import available_structures, best_route, routes
from situations import procedural
from situations.blockers import KINDS, NAMED, ROUTES, SACRED_BY_NATURE, Blocker
from situations.library import CASES, get_case
from situations.model import DocTerms

ROOT = Path(__file__).resolve().parents[1]
STRUCTURE = {"uptier.subordination": "uptier", "uptier.waterfall": "uptier",
             "uptier.extend_exchange": "uptier",
             "dropdown.unrestricted": "dropdown", "dropdown.nonguarantor": "dropdown",
             "dropdown.release": "dropdown", "exchange": "exchange", "double_dip": "double_dip",
             "vote": "vote"}

BASE = dict(maintenance_covenant=None, covenant_headroom=None,
            repurchase_language="dutch_auction_only", repurchase_quote="Pro rata only.",
            subordination_sacred=True, sacred_rights_quote="Each affected Lender.",
            required_lenders=0.501, trapdoor=False, unrestricted_basket=100.0,
            incremental_capacity=0.0, guarantor_release="ceases_to_be_subsidiary",
            intercompany_debt_capped=True, blockers=[], forum="New York")


def opened(route: str) -> dict:
    """A document in which `route` is the only open route to its structure."""
    k = dict(BASE, lme_blockers=[])
    if route == "uptier.subordination":
        k.update(subordination_sacred=False, incremental_capacity=100.0,
                 lme_blockers=[Blocker("nydj")])
    elif route == "uptier.waterfall":
        k.update(incremental_capacity=100.0)
    elif route == "uptier.extend_exchange":
        k.update(subordination_sacred=False, incremental_capacity=100.0, sharing_by_class=True,
                 lme_blockers=[Blocker("nydj")])
    elif route == "dropdown.unrestricted":
        k.update(trapdoor=True, lme_blockers=[Blocker("pluralsight")])
    elif route == "dropdown.nonguarantor":
        k.update(trapdoor=True, lme_blockers=[Blocker("jcrew")])
    elif route == "dropdown.release":
        k.update(guarantor_release="ceases_to_be_wholly_owned")
    elif route == "exchange":
        k.update(repurchase_language="any_purchase")
    elif route == "double_dip":
        k.update(intercompany_debt_capped=False)
    elif route == "vote":
        k.update(incremental_capacity=100.0)
    return k


def with_blocker(route: str, b: Blocker) -> DocTerms:
    k = opened(route)
    if b.kind == "serta_uptier":
        k["subordination_sacred"] = True        # the Serta blocker is the sacred right
    k["lme_blockers"] = k["lme_blockers"] + [b]
    return DocTerms(**k)


def live(d: DocTerms, route: str):
    """The open route to `route`'s structure, or None."""
    return best_route(d, STRUCTURE[route])


def state(d: DocTerms, route: str):
    """This one route, open or shut."""
    return next(r for r in routes(d, STRUCTURE[route]) if r.route == route)


CASES_BY_ROUTE = [(k, r) for k, spec in KINDS.items() for r in spec.blocks]
CARVES = [(k, c, r) for k, spec in KINDS.items() for c in spec.carve_outs for r in spec.blocks]


# --------------------------------------------------------------------------- the source
def test_every_blocker_in_the_guide_is_modelled():
    """Anchored to the article, not to the catalogue: every heading the guide gives a blocker
    under (pp. 122-127) has a kind, and every kind's name is in the article."""
    text = (ROOT / "reference/text/lme-blockers-banking-law-journal.txt").read_text()
    headings = set(re.findall(r"• (J\.Crew|Envision|Pluralsight|NYDJ|Chewy|At Home) Blocker \((\d{4})\)",
                              text))
    headings |= set(re.findall(r"(Incora) Blockers \((\d{4})\)", text))
    headings |= {("Serta uptier", y) for y in re.findall(r"Serta Uptier Blocker \((\d{4})\)", text)}
    headings |= {("Serta non-pro-rata exchange", y)
                 for y in re.findall(r"Serta Non-Pro Rata Exchange Blocker \((\d{4})\)", text)}
    assert len(headings) == 9, headings
    names = {(v.name.replace(" blocker", ""), str(v.year)) for v in KINDS.values()}
    assert headings <= names, headings - names
    assert "OMNI-BLOCKERS" in text and "omni" in KINDS
    for spec in KINDS.values():
        assert 122 <= spec.page <= 127
        assert set(spec.blocks) <= set(ROUTES)


# --------------------------------------------------------------------------- refusal
@pytest.mark.parametrize("route", ROUTES)
def test_each_route_is_open_in_its_base_document(route):
    r = live(DocTerms(**opened(route)), route)
    assert r is not None and r.route == route and r.carve is None and not r.waiver


@pytest.mark.parametrize("kind,route", CASES_BY_ROUTE)
def test_each_blocker_refuses_the_route_it_names(kind, route):
    d = with_blocker(route, Blocker(kind))
    assert live(d, route) is None, f"{kind} left {route} open"
    if route != "vote":
        s = next(x for x in available_structures(d) if x.key == STRUCTURE[route])
        assert not s.available and KINDS[kind].name in s.why
    else:
        assert not any(x.vote_can_be_swayed for x in available_structures(d))


def test_jcrew_alone_leaves_the_pluralsight_route_open():
    """The gap the Pluralsight blocker exists to close (p. 123-124)."""
    d = DocTerms(**dict(BASE, trapdoor=True, lme_blockers=[Blocker("jcrew")]))
    assert best_route(d, "dropdown").route == "dropdown.nonguarantor"
    d = replace(d, lme_blockers=[Blocker("jcrew"), Blocker("pluralsight")])
    assert best_route(d, "dropdown") is None


def test_a_sacred_subordination_right_does_not_protect_the_waterfall():
    """NYDJ (2018): priming inside the agreement needs no subordination to other debt."""
    d = DocTerms(**dict(BASE, incremental_capacity=100.0))
    assert best_route(d, "uptier").route == "uptier.waterfall"
    for b in ("nydj", "serta_uptier"):
        assert best_route(replace(d, lme_blockers=[Blocker(b)]), "uptier") is None


# --------------------------------------------------------------------------- carve-outs
@pytest.mark.parametrize("kind,carve,route", CARVES)
def test_each_carve_out_lets_through_exactly_what_it_says(kind, carve, route):
    co = KINDS[kind].carve_outs[carve]
    r = state(with_blocker(route, Blocker(kind, (carve,))), route)
    if route in co.lets_through:
        assert r.open and r.carve is co, f"{kind}/{carve} should open {route}"
        if route != "vote" and live(with_blocker(route, Blocker(kind, (carve,))), route).route == route:
            s = next(x for x in available_structures(with_blocker(route, Blocker(kind, (carve,))))
                     if x.key == STRUCTURE[route])
            assert s.available and s.carve_out == carve and co.text in s.why
    else:
        assert not r.open, f"{kind}/{carve} narrows the blocker but must not open {route}"


def test_every_blocker_has_the_guides_negotiation_points():
    """Each family the guide lists carve-outs for has at least one that leaks and, where the
    guide gives a narrowing that does not, one that does not."""
    for k, spec in KINDS.items():
        assert spec.carve_outs, k
        assert all(c.why and c.text for c in spec.carve_outs.values())
    leaking = {k for k, spec in KINDS.items() if any(c.lets_through for c in spec.carve_outs.values())}
    assert leaking == set(KINDS) - {"incora"}


def test_a_carve_out_does_not_open_a_route_another_blocker_holds():
    k = opened("dropdown.unrestricted")
    k["lme_blockers"] = k["lme_blockers"] + [Blocker("jcrew", ("ip_only",)), Blocker("omni")]
    assert best_route(DocTerms(**k), "dropdown") is None


def test_a_carve_out_raises_the_litigation_read():
    d = with_blocker("dropdown.unrestricted", Blocker("jcrew", ("arms_length",)))
    s = next(x for x in available_structures(d) if x.key == "dropdown")
    assert s.litigation_risk == "high" and "carve-out" in s.litigation_note


# --------------------------------------------------------------------------- sacred or not
@pytest.mark.parametrize("kind,route", [(k, r) for k, r in CASES_BY_ROUTE if k not in SACRED_BY_NATURE])
def test_a_blocker_that_is_not_a_sacred_right_can_be_waived(kind, route):
    d = with_blocker(route, Blocker(kind, (), sacred=False))
    r = live(d, route)
    assert r is not None and r.waiver
    if STRUCTURE[route] in ("dropdown", "double_dip"):
        s = next(x for x in available_structures(d) if x.key == STRUCTURE[route])
        assert s.available and s.needs_vote and s.vote_threshold == d.required_lenders


@pytest.mark.parametrize("kind", SACRED_BY_NATURE)
def test_a_blocker_that_says_every_lender_cannot_be_waived(kind):
    with pytest.raises(ValueError):
        Blocker(kind, (), sacred=False)


def test_incora_keeps_a_blocking_position_whole():
    d = DocTerms(**dict(opened("exchange"), incremental_capacity=100.0))
    ex = next(x for x in available_structures(d) if x.key == "exchange")
    assert ex.vote_can_be_swayed and "Incora" in ex.defence
    d = replace(d, lme_blockers=[Blocker("incora")])
    ex = next(x for x in available_structures(d) if x.key == "exchange")
    assert not ex.vote_can_be_swayed and "position holds" in ex.defence


# --------------------------------------------------------------------------- the page
def _all():
    return list(CASES) + list(procedural.universe())


def test_every_blocker_the_engine_applies_is_printed_and_nothing_else_is_named():
    """One fact, one source: the page's blocker lines come from the structured blockers, and
    no free-text line names a blocker the engine does not apply."""
    for s in _all():
        d = s.docs
        lines = {b.line for b in d.lme_blockers}
        assert lines <= set(d.blockers), s.id
        for x in d.blockers:
            if x in lines:
                continue
            assert not any(n.lower() in x.lower() for n in NAMED), f"{s.id}: {x!r} names a blocker"


def test_a_document_called_strong_has_nothing_available():
    for s in _all():
        strong = any("no realistic LME" in n for n in s.docs.notes)
        if strong:
            assert not any(x.available for x in available_structures(s.docs)), s.id


def test_authored_cases_keep_their_reading():
    assert best_route(get_case("NRTH").docs, "uptier") is None
    pine = get_case("PINE").docs
    assert {b.kind for b in pine.lme_blockers} == {"jcrew", "chewy"}
    assert best_route(pine, "dropdown") is None
    assert best_route(get_case("TAMA").docs, "dropdown").route == "dropdown.release"


# --------------------------------------------------------------------------- the universe
def test_the_generated_universe_carries_every_blocker_and_deals_through_carve_outs():
    u = procedural.universe()
    kinds = {b.kind for s in u for b in s.docs.lme_blockers}
    assert kinds == set(KINDS), set(KINDS) - kinds
    through = [s for s in u for x in available_structures(s.docs) if x.available and x.carve_out]
    assert len({s.id for s in through}) >= 8
    used = {x.route for s in u for x in available_structures(s.docs) if x.available}
    assert {"dropdown.nonguarantor", "dropdown.release", "uptier.waterfall",
            "uptier.extend_exchange"} <= used
    assert any(not b.sacred for s in u for b in s.docs.lme_blockers)


def test_a_path_through_a_carve_out_says_so_in_the_ending():
    key = {"uptier": "uptier", "dropdown": "dropdown", "nonprorata": "exchange",
           "double_dip": "double_dip"}
    seen = 0
    for s in procedural.universe():
        if s.hidden.path not in key:
            continue
        r = best_route(s.docs, key[s.hidden.path])
        assert r is not None, s.id
        if r.carve is not None:
            seen += 1
            assert r.carve.text in s.hidden.narrative, s.id
    assert seen >= 1


def test_the_blocker_stream_moves_only_the_document_and_the_outcome(monkeypatch):
    before = {s.id: s for s in procedural.universe()}
    monkeypatch.setattr(procedural, "BLOCKER_STREAM", 0x1234)
    procedural.universe.cache_clear() if hasattr(procedural.universe, "cache_clear") else None
    after = {s.id: procedural.generate(20270111, i, s.id) for i, s in enumerate(before.values())}
    moved = 0
    for cid, a in before.items():
        b = after[cid]
        assert a.years[-1].revenue == b.years[-1].revenue
        assert [t.bid for t in a.tranches] == [t.bid for t in b.tranches]
        assert a.docs.trapdoor == b.docs.trapdoor and a.docs.repurchase_quote == b.docs.repurchase_quote
        moved += a.docs.lme_blockers != b.docs.lme_blockers
        assert procedural._permits(b.hidden.path, b.docs), cid
    assert moved > 10
