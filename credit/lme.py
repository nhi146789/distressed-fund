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


def _uptier(d: DocTerms) -> Structure:
    blocked_by_sacred = d.subordination_sacred
    has_capacity = d.incremental_capacity > 0
    avail = (not blocked_by_sacred) and has_capacity
    if blocked_by_sacred:
        why = ("Blocked. Subordination of the liens or the obligations is a sacred right requiring the "
               "consent of each affected lender, so a majority cannot approve priming debt.")
    elif not has_capacity:
        why = "Blocked. There is no incremental debt capacity that can be designated senior."
    else:
        why = (f"Available. Subordination needs only Required Lenders ({d.required_lenders:.1%}), and there is "
               f"${d.incremental_capacity:.0f}M of incremental capacity that can rank ahead.")
    if d.repurchase_language == "open_market":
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
    return Structure(
        "uptier", "Non-pro-rata uptier (priming exchange)", avail, why, True, d.required_lenders,
        "Exchange into first-out and second-out super-priority paper, usually near par.",
        "Left in the legacy tranche behind the new money, with covenants stripped.",
        lit, note,
        "A cooperation agreement works here: an uptier needs a majority vote, so a blocking position stops it.")


def _dropdown(d: DocTerms) -> Structure:
    jcrew = any("J.Crew" in b for b in d.blockers)
    avail = (not jcrew) and d.unrestricted_basket > 0 and d.trapdoor
    if jcrew:
        why = ("Blocked. A J.Crew blocker prevents any unrestricted subsidiary from holding material assets "
               "or intellectual property.")
    elif not d.trapdoor:
        why = ("Largely blocked. There is no trapdoor: non-loan-party restricted subsidiaries cannot on-invest "
               "into unrestricted subsidiaries, so the asset cannot be walked out in steps.")
    elif d.unrestricted_basket <= 0:
        why = "Blocked. There is no investment capacity into unrestricted subsidiaries."
    else:
        why = (f"Available. The trapdoor is open and ${d.unrestricted_basket:.0f}M of unrestricted subsidiary "
               f"investment capacity exists. Assets can be moved out of the collateral pool in steps.")
    return Structure(
        "dropdown", "Drop-down to an unrestricted subsidiary", avail, why, False, 0.0,
        "New money secured on the transferred asset, plus an exchange usually offered only to the group.",
        "Keeps its claim on a company whose best asset has left the collateral pool.",
        "medium",
        ("Medium. J.Crew itself settled with no judicial rebuke. Courts test each step on its own words, and "
         "the Incora district court decision in 2025 rejected collapsing multi-step amendments into one "
         "transaction. STG Logistics went the other way in New York."),
        ("A cooperation agreement does not help. A drop-down usually needs no lender vote at all, which is why "
         "it is the hardest structure to defend against."))


def _double_dip(d: DocTerms) -> Structure:
    avail = not d.intercompany_debt_capped
    why = ("Blocked. Secured intercompany debt is prohibited or capped, which removes the second claim."
           if d.intercompany_debt_capped else
           "Available. There is no limit on secured intercompany notes or on the loan parties guaranteeing a "
           "subsidiary's borrowings, so one advance can generate two claims.")
    return Structure(
        "double_dip", "Double dip or pari-plus", avail, why, False, 0.0,
        "Two claims for one advance: a guarantee claim and a pledged intercompany note ranking pari passu.",
        "Not primed, but materially diluted: the pool it shares now has the second claim in it.",
        "low",
        ("Low. Guarantees are joint and several and are guarantees of payment. Hoonigan was the first "
         "bankruptcy test in 2024 and the structure held. Recovery is capped at 100% of the advance in "
         "aggregate, but it can be collected from two places."),
        ("Nothing contractual, once it is done. The protection is a cap on secured intercompany debt in the "
         "original document."))


def _nonprorata_exchange(d: DocTerms) -> Structure:
    avail = d.repurchase_language != "dutch_auction_only"
    why = ("Blocked. Repurchases are limited to pro rata tenders and Dutch auctions open to all holders."
           if not avail else
           f"Available. {d.repurchase_quote[:120]}...")
    return Structure(
        "exchange", "Non-pro-rata exchange or exit consent", avail, why, True, d.required_lenders,
        "Exchanged into new paper, usually at a discount to par but senior to what is left behind.",
        "Holds stripped paper after exit consents remove the covenants.",
        "medium",
        ("Medium. Exit consents to strip covenants from holdouts date to the 1980s and are generally "
         "enforceable. The risk is in the pro rata sharing provision, not the consent mechanic."),
        "A blocking position above the amendment threshold prevents it.")


def available_structures(d: DocTerms) -> list[Structure]:
    return [_uptier(d), _dropdown(d), _double_dip(d), _nonprorata_exchange(d)]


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
