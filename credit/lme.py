"""Liability management: what the documents let the sponsor do to you.

Step 6 of the credit process is where distressed investing is actually won and
lost. This module turns a set of credit agreement provisions into the list of
transactions that are available, how exposed each tranche is, and how a court
is likely to rule if it is challenged.

Calibration note: the hazard rates come from a study of 89 coercive non-pro-rata
liability management transactions (Roe and Rotaru, 2026): 40% of them were in
bankruptcy within one year, 58% within two and 71% within three, with a mean of
about 17.5 months from the transaction to the filing.
"""
from __future__ import annotations

from dataclasses import dataclass

from situations.blockers import ROUTE_LABEL, Blocker, CarveOut
from situations.model import DocTerms, Situation

POST_LME_BANKRUPTCY_HAZARD = {12: 0.40, 24: 0.58, 36: 0.71}
MEAN_MONTHS_LME_TO_FILING = 17.5


@dataclass
class Structure:
    key: str
    name: str
    available: bool
    why: str                       # the provision that permits or blocks it
    needs_vote: bool               # does it require a lender vote at all
    vote_threshold: float
    participant_effect: str
    excluded_effect: str
    litigation_risk: str           # "low" | "medium" | "high"
    litigation_note: str
    defence: str                   # what a lender can do about it
    route: str = ""                # the way it is done (`situations.blockers.ROUTES`), if available
    carve_out: str = ""            # the carve-out it slips through, if it runs through one
    vote_can_be_swayed: bool = False   # can the majority issue itself debt to carry the vote?


# --------------------------------------------------------------------------- routes
# A structure is available if any of its routes is open. A route has a precondition in the
# document's plain terms (a trapdoor, capacity, a release clause) and then has to get past
# every named blocker that covers it. The Banking Law Journal guide (March 2026) is the source
# for what each blocker closes and how each negotiated carve-out reopens it; see
# `situations/blockers.py`, which carries the catalogue with page references.

@dataclass
class Route:
    route: str
    open: bool
    reason: str                    # one sentence on why it is open or closed
    waiver: bool = False           # open only because a Required Lenders vote can waive a blocker
    carve: CarveOut | None = None  # open only through this carve-out
    blocker: Blocker | None = None


_RANK = {"clear": 0, "carve": 1, "waiver": 2}


def _past_blockers(d: DocTerms, route: str, opened: str) -> Route:
    """Can `route`, whose precondition is met, get past the document's named blockers?

    A blocker with no carve-out for this route closes it, unless it is not a sacred right, in
    which case the Required Lenders can waive it first (Banking Law Journal, p. 122: such a
    blocker binds only a deal done with outsiders). A carve-out that lets the route through
    opens it, but only if no other blocker also covers the route.
    """
    leaked: list[tuple[Blocker, CarveOut]] = []
    waivable: list[Blocker] = []
    for b in d.lme_blockers:
        if route not in b.spec.blocks:
            continue
        co = b.leaks(route)
        if co is not None:
            leaked.append((b, co))
        elif not b.sacred:
            waivable.append(b)
        else:
            return Route(route, False, f"the {b.spec.name} closes {ROUTE_LABEL[route]}", blocker=b)
    if waivable:
        b = waivable[0]
        return Route(route, True,
                     f"{opened}; the {b.spec.name} would stop it, but it is not a sacred right, so "
                     f"the Required Lenders ({d.required_lenders:.1%}) can waive it first",
                     waiver=True, blocker=b)
    if leaked:
        b, co = leaked[0]
        return Route(route, True,
                     f"{opened}; the {b.spec.name} is in the document, but its carve-out ({co.text}) "
                     f"lets it through. {co.why}", carve=co, blocker=b)
    return Route(route, True, opened)


def _named(d: DocTerms, kind: str) -> Blocker | None:
    return next((b for b in d.lme_blockers if b.kind == kind), None)


def _extend_exchange(d: DocTerms) -> Route:
    """The two-step uptier that took over from the Serta form after the Fifth Circuit's ruling
    of 31 December 2024 (`reference/text/quest-software-lme.txt` [p. 10], [p. 11]).

    Step one: lenders who accept a maturity extension become a class of their own; those who
    decline stay in the original one. Step two: the extended class is exchanged, pro rata
    within that class, into new super-priority debt. Sharing applies only within a class, so
    no amendment to the sharing provision and no repurchase exception is needed [p. 11].
    What the document must say: sharing binds by class (`DocTerms.sharing_by_class`), there is
    capacity for the new priming debt, and subordinating the lenders left behind is not a
    sacred right; and every blocker that reaches the route (the Serta uptier blocker, which
    catches anything with the same effect, and the omni-blocker) must let it through. It is
    listed first among the uptier's routes because a sponsor that can use it does: it is the
    form 2025's uptiers took.
    """
    key = "uptier.extend_exchange"
    if not d.sharing_by_class:
        return Route(key, False,
                     "the pro rata sharing provision binds every lender under the facility whatever "
                     "its maturity, so lenders who extend do not leave the class they must share with")
    if d.subordination_sacred and _named(d, "serta_uptier") is None:
        return Route(key, False,
                     "lenders who extend would form a class of their own, but exchanging it into "
                     "super-priority debt still subordinates the lenders who did not, and that is a "
                     "sacred right needing each of them")
    return _past_blockers(
        d, key,
        f"pro rata sharing binds only lenders of the same class, so the lenders who accept a "
        f"maturity extension become a class of their own and can be exchanged, pro rata within "
        f"it, into super-priority debt from ${d.incremental_capacity:.0f}M of incremental "
        f"capacity, with no amendment to the sharing provision, as Better Health and Oregon Tool "
        f"did in early 2025"
        + ("" if d.subordination_sacred else
           f"; priming the lenders left behind needs only the Required Lenders "
           f"({d.required_lenders:.1%})"))


def routes(d: DocTerms, key: str) -> list[Route]:
    """Every route to structure `key`, open or closed, in the order a sponsor would try them."""
    out: list[Route] = []
    if key == "uptier":
        if d.incremental_capacity <= 0:
            return [Route("uptier.subordination", False,
                          "there is no incremental debt capacity that can be designated senior")]
        out.append(_extend_exchange(d))
        if d.subordination_sacred and _named(d, "serta_uptier") is None:
            out.append(Route("uptier.subordination", False,
                             "subordination of the liens or the obligations is a sacred right "
                             "requiring each affected lender, so a majority cannot approve priming "
                             "debt under a separate agreement"))
        else:
            out.append(_past_blockers(
                d, "uptier.subordination",
                f"subordination needs only the Required Lenders ({d.required_lenders:.1%}), and "
                f"there is ${d.incremental_capacity:.0f}M of incremental capacity that can rank ahead"
                if not d.subordination_sacred else
                f"there is ${d.incremental_capacity:.0f}M of incremental capacity that can rank ahead"))
        out.append(_past_blockers(
            d, "uptier.waterfall",
            f"nothing protects the payment waterfall, so the Required Lenders "
            f"({d.required_lenders:.1%}) can create a first-out tranche inside this agreement from "
            f"${d.incremental_capacity:.0f}M of incremental capacity, as NYDJ did in 2018"))
    elif key == "dropdown":
        if not d.trapdoor:
            out.append(Route("dropdown.unrestricted", False,
                             "there is no trapdoor: non-loan-party restricted subsidiaries cannot "
                             "on-invest into unrestricted subsidiaries, so the asset cannot be "
                             "walked out in steps"))
        elif d.unrestricted_basket <= 0:
            out.append(Route("dropdown.unrestricted", False,
                             "there is no investment capacity into unrestricted subsidiaries"))
        else:
            out.append(_past_blockers(
                d, "dropdown.unrestricted",
                f"the trapdoor is open and ${d.unrestricted_basket:.0f}M of unrestricted "
                f"subsidiary investment capacity exists, so assets can be moved out of the "
                f"collateral pool in steps"))
        if d.trapdoor:
            out.append(_past_blockers(
                d, "dropdown.nonguarantor",
                "investments in non-guarantor restricted subsidiaries are uncapped, so an asset "
                "can be moved to one and financed there, out of the guarantors' reach, as "
                "Pluralsight did in 2024"))
        else:
            out.append(Route("dropdown.nonguarantor", False,
                             "investments in non-guarantor subsidiaries are limited"))
        if d.guarantor_release != "ceases_to_be_wholly_owned":
            out.append(Route("dropdown.release", False,
                             "a guarantor is released only when it ceases to be a subsidiary"))
        elif d.unrestricted_basket <= 0:
            out.append(Route("dropdown.release", False,
                             "there is no basket to move a minority stake through"))
        else:
            out.append(_past_blockers(
                d, "dropdown.release",
                "a guarantor is released once it stops being wholly owned, so selling a minority "
                "stake to an affiliate takes the subsidiary and its assets out of the "
                "guarantee, as PetSmart did with Chewy in 2018"))
    elif key == "double_dip":
        if d.intercompany_debt_capped:
            out.append(Route("double_dip", False, "secured intercompany debt is prohibited or "
                                                  "capped, which removes the second claim"))
        else:
            out.append(_past_blockers(
                d, "double_dip",
                "there is no limit on secured intercompany notes or on the loan parties "
                "guaranteeing a subsidiary's borrowings, so one advance can generate two claims"))
    elif key == "exchange":
        if d.repurchase_language == "dutch_auction_only":
            out.append(Route("exchange", False, "repurchases are limited to pro rata tenders and "
                                                "Dutch auctions open to all holders"))
        else:
            out.append(_past_blockers(d, "exchange", f"the repurchase exception reads: "
                                                     f"{d.repurchase_quote[:120]}..."))
    elif key == "vote":
        if d.incremental_capacity <= 0:
            out.append(Route("vote", False, "there is no incremental capacity to issue to the majority"))
        else:
            out.append(_past_blockers(
                d, "vote",
                f"${d.incremental_capacity:.0f}M of incremental debt can be issued to a friendly "
                f"group and carries a vote at once, as in Incora (2022)"))
    return out


def best_route(d: DocTerms, key: str) -> Route | None:
    """The open route a sponsor would take: no vote and no carve-out to argue over first."""
    live = [r for r in routes(d, key) if r.open]
    if not live:
        return None
    return min(live, key=lambda r: _RANK["waiver" if r.waiver else "carve" if r.carve else "clear"])


def _why(d: DocTerms, key: str) -> tuple[Route | None, str]:
    r = best_route(d, key)
    if r is not None:
        return r, "Available. " + r.reason[0].upper() + r.reason[1:] + ("" if r.reason.endswith(".") else ".")
    shut = "; ".join(x.reason for x in routes(d, key))
    return None, "Blocked. " + shut[0].upper() + shut[1:] + "."


_RISK = {"low": 0, "medium": 1, "high": 2}


def _through(r: Route | None, risk: str, note: str) -> tuple[str, str]:
    """Raise the litigation read when the deal runs through a carve-out or a waiver."""
    if r is None:
        return risk, note
    if r.carve is not None:
        if _RISK[r.carve.contest] > _RISK[risk]:
            risk = r.carve.contest
        note += (f" It runs through a carve-out of the {r.blocker.spec.name}, so the fight is over "
                 f"whether the transaction fits it: {r.carve.why}")
    elif r.waiver:
        note += (f" The {r.blocker.spec.name} is waived by the same majority that does the deal, "
                 f"which is permitted when the blocker is not a sacred right.")
    return risk, note


def _swayable(d: DocTerms) -> bool:
    return best_route(d, "vote") is not None


def _vote_defence(d: DocTerms, base: str) -> str:
    if not _swayable(d):
        if _named(d, "incora") is not None:
            return base + " The Incora blocker keeps debt issued to sway the vote from voting, so the position holds."
        return base
    return (base + f" But nothing stops the borrower issuing ${d.incremental_capacity:.0f}M of "
            f"incremental debt to a friendly group to carry the vote (Incora, 2022), so a blocking "
            f"position is weaker than its percentage suggests.")


def _uptier(d: DocTerms) -> Structure:
    r, why = _why(d, "uptier")
    avail = r is not None
    participant = "Exchange into first-out and second-out super-priority paper, usually near par."
    name = "Non-pro-rata uptier (priming exchange)"
    if r is not None and r.route == "uptier.extend_exchange":
        # quest-software-lme.txt [p. 11]: it does what a Serta uptier did, without the amendment
        # to pro rata sharing or the repurchase exception that the Serta excluded lenders sued on.
        name = "Extend-and-exchange uptier (priming exchange)"
        participant = ("Extend maturity, then exchange the extended class, pro rata within it, into "
                       "new super-priority debt, at par or a discount.")
        lit, note = "low", (
            "Low, for now. Nothing is bought under the repurchase exception and the pro rata sharing "
            "provision is never amended: it applies only within a class, and the extended loans are a "
            "class of their own, so the argument the excluded lenders won in Serta (Fifth Circuit, "
            "2024) has nothing to bite on. That is why the structure has proved more "
            "litigation-resistant than the Serta form (quest-software-lme.txt, p. 11); the source "
            "itself puts it as 'for now', so it is a read of the cases so far, not a settled rule.")
        if d.repurchase_language == "open_market":
            note += (" This document's 'open market purchase' words would have made a Serta-style "
                     "exchange a high risk; extending first is how a sponsor holding them avoids that.")
    elif d.repurchase_language == "open_market":
        lit, note = "high", (
            "High. The repurchase exception says 'open market purchases'. The Fifth Circuit held in Serta "
            "(2024) that those words mean a purchase on the secondary market, not a privately negotiated "
            "exchange with a selected majority. On remand the excluded lenders were awarded damages measured "
            "by the pro rata sharing provision at the face value of the new debt.")
        if d.forum != "Fifth Circuit":
            note += (" This agreement is not in the Fifth Circuit, so the outcome is less certain, but New "
                     "York courts have split and the language is the weaker kind for the borrower.")
    elif d.repurchase_language == "any_purchase":
        lit, note = "low", (
            "Low. The exception permits a purchase 'at any time' by way of assignment, with no open-market "
            "qualifier. New York's Appellate Division upheld exactly this language in Mitel (2024) and found "
            "no sacred-rights violation where the subordination was indirect.")
    else:
        lit, note = "low", "Not applicable. Repurchases are limited to pro rata tenders and Dutch auctions."
    lit, note = _through(r, lit, note)
    return Structure(
        "uptier", name, avail, why, True, d.required_lenders, participant,
        "Left in the legacy tranche behind the new money, with covenants stripped.",
        lit, note,
        _vote_defence(d, "A cooperation agreement works here: an uptier needs a majority vote, so a "
                         "blocking position stops it."),
        route=r.route if r else "", carve_out=r.carve.key if r and r.carve else "",
        vote_can_be_swayed=_swayable(d))


def _dropdown(d: DocTerms) -> Structure:
    r, why = _why(d, "dropdown")
    avail = r is not None
    waiver = bool(r and r.waiver)
    lit, note = _through(r, "medium",
        ("Medium. J.Crew itself settled with no judicial rebuke. Courts test each step on its own words, and "
         "the Incora district court decision in 2025 rejected collapsing multi-step amendments into one "
         "transaction. STG Logistics went the other way in New York."))
    defence = ("A blocking position works here, but only because the blocker has to be waived first."
               if waiver else
               "A cooperation agreement does not help. A drop-down usually needs no lender vote at all, which is why "
               "it is the hardest structure to defend against.")
    return Structure(
        "dropdown", "Drop-down to an unrestricted subsidiary", avail, why, waiver,
        d.required_lenders if waiver else 0.0,
        "New money secured on the transferred asset, plus an exchange usually offered only to the group.",
        "Keeps its claim on a company whose best asset has left the collateral pool.",
        lit, note, defence,
        route=r.route if r else "", carve_out=r.carve.key if r and r.carve else "",
        vote_can_be_swayed=waiver and _swayable(d))


def _double_dip(d: DocTerms) -> Structure:
    r, why = _why(d, "double_dip")
    avail = r is not None
    waiver = bool(r and r.waiver)
    lit, note = _through(r, "low",
        ("Low. Guarantees are joint and several and are guarantees of payment. Hoonigan was the first "
         "bankruptcy test in 2024 and the structure held. Recovery is capped at 100% of the advance in "
         "aggregate, but it can be collected from two places."))
    defence = ("A blocking position stops the waiver the deal needs first." if waiver else
               "Nothing contractual, once it is done. The protection is a cap on secured intercompany debt, "
               "or an At Home blocker, in the original document.")
    return Structure(
        "double_dip", "Double dip or pari-plus", avail, why, waiver,
        d.required_lenders if waiver else 0.0,
        "Two claims for one advance: a guarantee claim and a pledged intercompany note ranking pari passu.",
        "Not primed, but materially diluted: the pool it shares now has the second claim in it.",
        lit, note, defence,
        route=r.route if r else "", carve_out=r.carve.key if r and r.carve else "",
        vote_can_be_swayed=waiver and _swayable(d))


def _nonprorata_exchange(d: DocTerms) -> Structure:
    r, why = _why(d, "exchange")
    avail = r is not None
    lit, note = _through(r, "medium",
        ("Medium. Exit consents to strip covenants from holdouts date to the 1980s and are generally "
         "enforceable. The risk is in the pro rata sharing provision, not the consent mechanic."))
    return Structure(
        "exchange", "Non-pro-rata exchange or exit consent", avail, why, True, d.required_lenders,
        "Exchanged into new paper, usually at a discount to par but senior to what is left behind.",
        "Holds stripped paper after exit consents remove the covenants.",
        lit, note,
        _vote_defence(d, "A blocking position above the amendment threshold prevents it."),
        route=r.route if r else "", carve_out=r.carve.key if r and r.carve else "",
        vote_can_be_swayed=_swayable(d))


def available_structures(d: DocTerms) -> list[Structure]:
    return [_uptier(d), _dropdown(d), _double_dip(d), _nonprorata_exchange(d)]


# The clause an ending names as the one that let the transaction through, by resolution path.
def permitting_clause(path: str, d: DocTerms) -> str:
    key = {"uptier": "uptier", "dropdown": "dropdown", "nonprorata": "exchange",
           "double_dip": "double_dip"}[path]
    r = best_route(d, key)
    base = {"uptier.subordination": "subordination that a majority could amend",
            "uptier.waterfall": "a payment waterfall that a majority could rewrite",
            "uptier.extend_exchange": "a pro rata sharing provision that bound only lenders of the "
                                      "same class, so an extended class could be exchanged alone "
                                      "into priming debt",
            "dropdown.unrestricted": "the trapdoor and the unrestricted basket",
            "dropdown.nonguarantor": "uncapped investments in a non-guarantor subsidiary",
            "dropdown.release": "a guarantor release on ceasing to be wholly owned",
            "exchange": "a repurchase exception wider than a pro rata offer",
            "double_dip": "intercompany debt with no cap"}
    if r is None:
        return base[{"uptier": "uptier.subordination", "dropdown": "dropdown.unrestricted"}.get(key, key)]
    out = base[r.route]
    if r.carve is not None:
        out += f", let through a carve-out in the {r.blocker.spec.name} ({r.carve.text})"
    elif r.waiver:
        out += f", once the majority had waived the {r.blocker.spec.name}, which was not a sacred right"
    return out


def vulnerability_score(d: DocTerms) -> tuple[int, str]:
    """0 (fortress) to 100 (anything goes), with a plain-English label."""
    s = 0
    if not d.subordination_sacred:
        s += 30
    if d.trapdoor:
        s += 20
    if not d.intercompany_debt_capped:
        s += 15
    if d.repurchase_language == "any_purchase":
        s += 12
    elif d.repurchase_language == "open_market":
        s += 6          # permits the structure but invites litigation
    if d.guarantor_release == "ceases_to_be_wholly_owned":
        s += 8
    if d.unrestricted_basket > 150:
        s += 8
    elif d.unrestricted_basket > 50:
        s += 4
    if d.incremental_capacity > 250:
        s += 7
    elif d.incremental_capacity > 0:
        s += 3
    s -= 6 * len(d.blockers)
    # A named blocker with a hole in it, or one the majority can waive, protects less than
    # one that holds: it gives back most of what its line took off.
    s += 4 * sum(1 for b in d.lme_blockers if not b.sacred or any(
        b.spec.carve_outs[c].lets_through for c in b.carve_outs))
    if d.maintenance_covenant:
        s -= 8
    s = max(0, min(100, s))
    label = ("Fortress" if s < 20 else "Defensible" if s < 40 else
             "Loose" if s < 60 else "Weak" if s < 80 else "Wide open")
    return s, label


def exposure_note(s: Situation) -> str:
    score, label = vulnerability_score(s.docs)
    structs = [x for x in available_structures(s.docs) if x.available]
    if not structs:
        return (f"Document strength: {label} ({score}/100). No liability management structure is available "
                f"here. Whatever happens to this credit will happen through a maturity, a covenant or a "
                f"bankruptcy, not through a transaction done to you by a majority.")
    names = ", ".join(x.name.lower() for x in structs)
    return (f"Document strength: {label} ({score}/100). Available to this borrower: {names}. "
            f"That is the risk that is not in any of the financial statements.")
