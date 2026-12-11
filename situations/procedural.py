"""Procedurally generated situations.

The six authored cases are deep and hand-checked, and six is not a career. This module
generates full `Situation` objects from a seed: three years of statements built from
drivers, a capital structure sized off the leverage the company was financed at, a credit
agreement with correlated weaknesses, a news history, and a resolution.

Two rules make the generated names worth playing:

**The resolution is computed, never asserted.** Final prices come out of the same
waterfall the player can run in the Workbook. A generated case cannot state a recovery
its own enterprise value does not support, because nobody states it.

**The market is sometimes wrong.** Quoted prices are derived from a *market* enterprise
value that differs from the true one by up to thirty per cent either way. That gap is the
edge the player is looking for. In the authored cases the mispricing is a specific,
findable thing; here it is a distribution, which is the honest way to represent the other
hundred names on a screen.

Reproducible: `generate(seed, i)` gives the same company whatever else has been built.
"""
from __future__ import annotations

from dataclasses import dataclass, replace
from functools import lru_cache

import numpy as np

from credit.lme import available_structures
from credit.recovery import Claim, waterfall
from situations import endings, prose
from situations.reporting import segments
from situations.blockers import KINDS, Blocker
from situations.model import (Comp, DocTerms, Equity, Hidden, NewsItem, Situation, Tranche,
                              YearInput, build_year)

MONTHS = ["Jan", "Feb", "Mar", "Apr", "May", "Jun", "Jul", "Aug", "Sep", "Oct", "Nov", "Dec"]


# --------------------------------------------------------------------------- sectors
@dataclass(frozen=True)
class Sector:
    name: str
    gm: tuple[float, float]          # gross margin range
    sga: tuple[float, float]
    capex_pct: tuple[float, float]   # capex as % of revenue
    da_pct: tuple[float, float]
    multiple: tuple[float, float]    # mid-cycle EV/EBITDA
    asset_heavy: bool
    flags: dict[str, int]            # Gatto's eight risks, base level
    driver: str                       # the one sentence that explains the economics
    assets: list[str]


SECTORS = [
    Sector("Specialty retail", (0.34, 0.42), (0.26, 0.33), (0.022, 0.038), (0.030, 0.045), (5.0, 7.0), False,
           {"Secular decline": 4, "Competitive dynamic": 4, "Cyclicality": 3, "Regulation": 1,
            "Customer concentration": 1, "Product concentration": 3, "Fad or fashion": 4, "Commodity exposure": 2},
           "Four-wall profitability per store, and whether the lease is an asset or a liability",
           ["Inventory at an orderly-liquidation value", "Owned real estate", "Trade name and customer file"]),
    Sector("Healthcare services", (0.26, 0.34), (0.15, 0.21), (0.025, 0.045), (0.035, 0.055), (8.0, 11.5), False,
           {"Secular decline": 1, "Competitive dynamic": 3, "Cyclicality": 1, "Regulation": 5,
            "Customer concentration": 4, "Product concentration": 3, "Fad or fashion": 1, "Commodity exposure": 1},
           "Reimbursement rates per procedure, and clinician cost per hour",
           ["Ambulatory sites, on a per-site basis", "Receivables net of payor denials", "Contracts and licences"]),
    Sector("Enterprise software", (0.72, 0.84), (0.52, 0.68), (0.010, 0.022), (0.060, 0.110), (9.0, 14.0), False,
           {"Secular decline": 2, "Competitive dynamic": 4, "Cyclicality": 2, "Regulation": 1,
            "Customer concentration": 2, "Product concentration": 4, "Fad or fashion": 3, "Commodity exposure": 1},
           "Net revenue retention, and how much of R&D is capitalised rather than expensed",
           ["Recurring revenue base, on a multiple of ARR", "Source code and patents", "Cash"]),
    Sector("Commodity chemicals", (0.18, 0.29), (0.11, 0.16), (0.055, 0.085), (0.065, 0.095), (5.5, 8.0), True,
           {"Secular decline": 1, "Competitive dynamic": 3, "Cyclicality": 5, "Regulation": 3,
            "Customer concentration": 2, "Product concentration": 4, "Fad or fashion": 1, "Commodity exposure": 5},
           "The spread between product price and feedstock, which mean-reverts over decades",
           ["Plants on a replacement-cost basis", "Working capital at liquidation", "Land and permits"]),
    Sector("Trucking and logistics", (0.19, 0.27), (0.11, 0.17), (0.045, 0.075), (0.055, 0.085), (5.0, 7.5), True,
           {"Secular decline": 2, "Competitive dynamic": 5, "Cyclicality": 4, "Regulation": 3,
            "Customer concentration": 3, "Product concentration": 2, "Fad or fashion": 1, "Commodity exposure": 4},
           "Revenue per loaded mile against driver pay and fuel, on a fleet that depreciates whatever happens",
           ["Tractors and trailers at auction value", "Terminals and owned yards", "Receivables"]),
    Sector("Oil and gas production", (0.44, 0.60), (0.08, 0.14), (0.180, 0.300), (0.180, 0.260), (3.5, 5.5), True,
           {"Secular decline": 3, "Competitive dynamic": 2, "Cyclicality": 5, "Regulation": 4,
            "Customer concentration": 1, "Product concentration": 5, "Fad or fashion": 1, "Commodity exposure": 5},
           "Proved developed reserves, the decline curve, and the hedge book rolling off",
           ["PDP reserves at a strip-price PV-10", "Undeveloped acreage", "Midstream interests"]),
    Sector("Building products", (0.24, 0.33), (0.14, 0.20), (0.030, 0.050), (0.035, 0.055), (6.0, 8.5), True,
           {"Secular decline": 1, "Competitive dynamic": 3, "Cyclicality": 5, "Regulation": 2,
            "Customer concentration": 4, "Product concentration": 3, "Fad or fashion": 1, "Commodity exposure": 4},
           "Housing starts, two quarters delayed, and whether price increases stick when volume falls",
           ["Manufacturing plants", "Distribution centres", "Inventory"]),
    Sector("Consumer packaged goods", (0.36, 0.46), (0.26, 0.35), (0.025, 0.040), (0.030, 0.050), (7.5, 10.5), False,
           {"Secular decline": 3, "Competitive dynamic": 4, "Cyclicality": 2, "Regulation": 2,
            "Customer concentration": 5, "Product concentration": 3, "Fad or fashion": 3, "Commodity exposure": 3},
           "Shelf space at four retailers, and trade spend that never comes back out",
           ["Brands, on a relief-from-royalty basis", "Plants and co-packing contracts", "Inventory"]),
    Sector("Business services", (0.30, 0.40), (0.19, 0.27), (0.015, 0.030), (0.030, 0.055), (7.0, 10.0), False,
           {"Secular decline": 2, "Competitive dynamic": 4, "Cyclicality": 3, "Regulation": 2,
            "Customer concentration": 4, "Product concentration": 2, "Fad or fashion": 2, "Commodity exposure": 1},
           "Contract renewal rates and the cost of the people delivering the work",
           ["Contract backlog", "Receivables", "Technology platform"]),
    Sector("Leisure and lodging", (0.28, 0.38), (0.17, 0.24), (0.040, 0.070), (0.050, 0.080), (7.0, 10.0), True,
           {"Secular decline": 2, "Competitive dynamic": 3, "Cyclicality": 5, "Regulation": 2,
            "Customer concentration": 1, "Product concentration": 3, "Fad or fashion": 3, "Commodity exposure": 2},
           "Occupancy times rate, against a fixed cost base that does not flex downward",
           ["Owned properties on a per-key basis", "Management contracts", "Land"]),
]


# --------------------------------------------------------------------------- archetypes
@dataclass(frozen=True)
class Archetype:
    key: str
    stage: str
    rev_path: tuple[float, float, float]      # revenue growth FY-1, LTM, and forward
    margin_drift: float                        # change in EBITDA margin per year
    doc_weakness: float                        # 0 strong document, 1 wide open
    leverage: tuple[float, float]              # gross leverage when the debt was raised
    paths: dict[str, float]                    # candidate resolutions and how often each is chosen
    difficulty: int
    headline: str


ARCHETYPES = [
    Archetype("cyclical_trough", "Cyclical trough", (-0.12, -0.09, 0.08), -0.035, 0.35, (3.0, 4.4),
              {"recovers": 0.80, "nonprorata": 0.15, "prepack": 0.05}, 4,
              "trailing earnings at the bottom of a cycle that has turned four times before"),
    Archetype("secular_decline", "Deteriorating", (-0.06, -0.08, -0.07), -0.022, 0.55, (4.4, 6.0),
              {"dropdown": 0.40, "nonprorata": 0.30, "prepack": 0.20, "freefall": 0.10,
               "credit_bid": 0.20}, 3,
              "a business losing a little ground every year, where the question is only how much time the balance sheet buys"),
    Archetype("levered_misfire", "Early stress", (0.01, -0.02, 0.0), -0.018, 0.70, (5.8, 7.4),
              {"uptier": 0.40, "dropdown": 0.40, "nonprorata": 0.15, "prepack": 0.05}, 3,
              "a leveraged buyout that missed its plan, with a document written in the easy years"),
    Archetype("liquidity_wall", "Deteriorating", (-0.03, -0.04, -0.02), -0.012, 0.60, (4.6, 6.4),
              {"uptier": 0.45, "nonprorata": 0.30, "dropdown": 0.15, "prepack": 0.10}, 4,
              "an adequate business with a maturity inside eighteen months and no obvious refinancing"),
    Archetype("covenant_breach", "Early stress", (-0.05, -0.07, -0.03), -0.025, 0.40, (4.0, 5.6),
              {"recovers": 0.30, "uptier": 0.35, "nonprorata": 0.35, "prepack": 0.30}, 2,
              "a maintenance covenant about to be tripped, which is the rare case where lenders have leverage early"),
    Archetype("post_lme", "Post-LME", (-0.04, -0.05, -0.04), -0.015, 0.85, (5.4, 7.4),
              {"double_dip": 0.50, "prepack": 0.30, "freefall": 0.20, "credit_bid": 0.30}, 5,
              "a company that already did its liability management exercise and bought itself seventeen months"),
    Archetype("in_court", "In Chapter 11", (-0.09, -0.11, 0.02), -0.028, 0.50, (5.8, 8.4),
              {"freefall": 0.55, "prepack": 0.45, "credit_bid": 0.45}, 5,
              "a filed case where the fight is about valuation and nothing else"),
]

# Seeds the wording stream; any constant would do, so long as it never changes.
PROSE_STREAM = 0x9E05
STACK_STREAM = 0x57AC
ENDING_STREAM = 0xE7D5     # a name's consequences: DIP, group share, the gap
PATH_STREAM = 0x9A7E      # which permitted resolution a name takes
BLOCKER_STREAM = 0xB10C     # which named LME blockers a document carries, and their carve-outs
CREDIT_BID_STREAM = 0xCB1D  # whether the document lets the agent credit bid; drawn apart so no other term moves
SHARING_STREAM = 0x5EA2     # whether pro rata sharing binds by class (the extend-and-exchange); drawn apart likewise
SOFR = 0.0435

PATH_LABEL = {
    "recovers": "Recovers without a restructuring",
    "prepack": "Consensual prepackaged plan",
    "freefall": "Contested Chapter 11",
    "uptier": "Uptier exchange, priming the holdouts",
    "dropdown": "Drop-down transfer to an unrestricted subsidiary",
    "nonprorata": "Non-pro-rata exchange at a discount",
    "double_dip": "Double-dip financing, then Chapter 11",
    "credit_bid": "Section 363 sale to the secured lenders by credit bid",
}

# Enterprise value at resolution, as a multiple of the value today. Consensual outcomes
# preserve value; contested ones burn it. Figures sit inside the ranges in CLAUDE.md §7.
# A Section 363 sale sits between a prepack and a contested case: quicker and cheaper than a
# fight, but a sale run fast and without a plan vote, which junior creditors argue leaves value
# on the table (Gatto ch. 16, pp. 454-455, the "sub rosa plan" and "melting ice cube" arguments).
PATH_EV = {"recovers": 1.26, "prepack": 1.00, "freefall": 0.86, "uptier": 0.95,
           "dropdown": 0.93, "nonprorata": 0.97, "double_dip": 0.89, "credit_bid": 0.92}
PATH_ADMIN = {"recovers": 0.0, "prepack": 0.025, "freefall": 0.070, "uptier": 0.015,
              "dropdown": 0.020, "nonprorata": 0.015, "double_dip": 0.055, "credit_bid": 0.040}
# Halved against the real-world durations in CLAUDE.md §7, deliberately: a case you
# cannot reach the end of teaches nothing, and the lesson is in the outcome. The real
# figures stay on the EDU screen, where they are the thing being taught rather than a
# timer the player is waiting out.
PATH_WEEKS = {"recovers": 17, "prepack": 6, "freefall": 24, "uptier": 8,
              "dropdown": 10, "nonprorata": 7, "double_dip": 31,
              # Red Lobster filed on 19 May 2024 and emerged, sold to its DIP lender by credit
              # bid, on 16 September: about seventeen weeks (red-lobster.txt pp. 16-18), halved.
              "credit_bid": 9}


# --------------------------------------------------------------------------- naming
FIRST = ["Ardmore", "Belmont", "Caldwell", "Dunmore", "Eastvale", "Fairholme", "Granite", "Harlow",
         "Ironside", "Juniper", "Kestrel", "Larkfield", "Marrow", "Nightingale", "Orchard", "Parkhurst",
         "Quarry", "Redstone", "Sableford", "Thornbury", "Umber", "Vantage", "Westmere", "Yarrow",
         "Ashcroft", "Birchwood", "Carrow", "Danforth", "Elmgrove", "Fennimore", "Glanville", "Holloway",
         "Inchcape", "Keswick", "Linden", "Mallory", "Norbury", "Oakmere", "Pembroke", "Rivington",
         "Stanmore", "Tolliver", "Underhill", "Wexford", "Alderney", "Bramwell", "Cressfield", "Drayton"]
SUFFIX = {"Specialty retail": ["Retail Group", "Stores", "Brands", "Outfitters"],
          "Healthcare services": ["Health Partners", "Care Group", "Medical Holdings", "Clinics"],
          "Enterprise software": ["Software Group", "Systems", "Technologies", "Data"],
          "Commodity chemicals": ["Chemicals", "Industries", "Materials", "Polymers"],
          "Trucking and logistics": ["Freight", "Logistics", "Transport Group", "Carriers"],
          "Oil and gas production": ["Energy", "Resources", "Petroleum", "Exploration"],
          "Building products": ["Building Products", "Industries", "Materials Group", "Supply"],
          "Consumer packaged goods": ["Foods", "Consumer Brands", "Household Group", "Provisions"],
          "Business services": ["Services Group", "Solutions", "Partners", "Holdings"],
          "Leisure and lodging": ["Hospitality", "Resorts", "Leisure Group", "Hotels"]}


def _ticker(first: str, index: int) -> str:
    base = (first[:4]).upper()
    return base if index % 7 else base[:3] + str(index % 10)


# --------------------------------------------------------------------------- generation
def _pick(rng, lo_hi: tuple[float, float]) -> float:
    return float(rng.uniform(*lo_hi))


def _eq_spread(px: float) -> float:
    """A penny stock has a penny spread, not a two-per-cent one."""
    return max(0.01, round(px * 0.02, 2))


def _docs(rng, weakness: float, sector: Sector) -> DocTerms:
    """A credit agreement whose weaknesses are correlated, as they are in practice.

    A 2021 cov-lite loan tends to have the trapdoor, the uncapped intercompany basket and
    the open-market repurchase exception all at once, because they came from the same
    sponsor-friendly precedent. A 2018 bond indenture tends to have none of them.
    """
    w = weakness
    cov_lite = rng.random() < 0.45 + 0.45 * w
    headroom = None if cov_lite else round(float(rng.uniform(0.04, 0.34)), 2)
    lang = "open_market" if rng.random() < 0.3 + 0.45 * w else (
        "any_purchase" if rng.random() < 0.55 else "dutch_auction_only")
    sacred = rng.random() > 0.25 + 0.6 * w
    trapdoor = rng.random() < 0.15 + 0.6 * w
    capped = rng.random() > 0.2 + 0.6 * w
    req = 0.501 if rng.random() < 0.4 + 0.5 * w else 0.6667
    forum = str(rng.choice(["Fifth Circuit", "New York", "Delaware"], p=[0.32, 0.44, 0.24]))
    basket = round(float(rng.uniform(20, 90)) * (0.5 + w), 0)
    incr = round(float(rng.uniform(40, 180)) * (0.4 + w), 0)

    quotes = {
        "open_market": ("The Borrower may repurchase Term Loans through open market purchases, "
                        "at any price and from any one or more Lenders, without any requirement to "
                        "offer to purchase on a pro rata basis."),
        "any_purchase": ("The Borrower may purchase Term Loans at any time, at any price, from any "
                         "Lender or Lenders, on such terms as may be agreed."),
        "dutch_auction_only": ("The Borrower may repurchase Term Loans only pursuant to a Dutch auction "
                               "conducted on a pro rata basis among all Lenders of the applicable Class."),
    }
    blockers = []
    if sacred:
        blockers.append("Lien and payment subordination are sacred rights requiring each affected lender")
    if capped:
        blockers.append("Secured intercompany debt prohibited, which blocks double-dip structures")
    if req > 0.6:
        blockers.append("Two-thirds amendment threshold, so a one-third position blocks")
    if headroom is not None:
        blockers.append("A maintenance covenant, which brings lenders to the table before the cash runs out")
    if not blockers:
        blockers.append("None of substance")

    notes = []
    if cov_lite and trapdoor and not capped:
        notes.append("This is a wide-open document: no maintenance covenant, a trapdoor, and no cap on "
                     "secured intercompany debt. Almost every liability management structure is available.")
    elif sacred and capped and not trapdoor:
        notes.append("This is a strong document. Subordination needs every affected lender, the trapdoor is "
                     "blocked and intercompany debt is capped. There is no realistic LME here.")
    else:
        notes.append("A mixed document. Read the repurchase exception and the amendment threshold together: "
                     "they decide whether a majority can transact around you.")
    if lang == "open_market":
        notes.append("The repurchase exception says 'open market purchases'. The Fifth Circuit read those "
                     "words narrowly in Serta (2024); a negotiated exchange with a subset of lenders is "
                     "probably not an open market purchase.")
    elif lang == "any_purchase":
        notes.append("The repurchase exception says 'at any time, at any price'. Language of that kind was "
                     "upheld in Mitel (N.Y. App. Div. 2024). A non-pro-rata exchange is likely permitted.")
    notes.append(f"Governing law and likely forum: {forum}. The same facts have gone differently in "
                 f"different courts, so the forum is part of the analysis.")

    return DocTerms(
        maintenance_covenant=None if cov_lite else
        f"Total net leverage <= {rng.uniform(5.5, 7.5):.2f}x, tested quarterly",
        covenant_headroom=headroom,
        repurchase_language=lang, repurchase_quote=quotes[lang],
        subordination_sacred=sacred,
        sacred_rights_quote=(
            "No amendment, waiver or consent shall, without the written consent of each Lender directly "
            "and adversely affected thereby, subordinate the Liens securing the Obligations to any other "
            "Indebtedness or release all or substantially all of the Collateral."
            if sacred else
            "Any amendment, waiver or consent may be effected with the written consent of the Required "
            "Lenders, including any amendment that subordinates the Liens securing the Obligations."),
        required_lenders=req, trapdoor=trapdoor,
        unrestricted_basket=basket, incremental_capacity=incr,
        guarantor_release="ceases_to_be_wholly_owned" if rng.random() < 0.3 + 0.5 * w
        else "ceases_to_be_subsidiary",
        intercompany_debt_capped=capped, blockers=blockers, forum=forum, notes=notes)


# --------------------------------------------------------------------------- named blockers
# Which of the named blockers in the Banking Law Journal guide (March 2026, pp. 122-127) a
# generated document carries, and which of each one's "common points of negotiation" were
# conceded. The guide gives no frequencies, so the shares below are this universe's
# assumptions, set so a weak document (high `doc_weakness`) carries fewer blockers and more
# holes in them, as a sponsor precedent would. Two follow the source: an omni-blocker appears
# only in a post-LME document (p. 127: "relatively rare", found in post-LME documents or for
# borrowers in severe distress), and a J.Crew blocker is often extended by a Pluralsight
# blocker (p. 124). Drawn on a stream of its own, so the document's other terms, the
# statements and the prices do not move; the path can, because the document decides it.
from situations.blockers import SACRED_BY_NATURE as PLAIN_SACRED   # noqa: E402


def _blocker_terms(d: DocTerms, seed: int, index: int, arch: Archetype) -> DocTerms:
    b = np.random.default_rng(np.random.SeedSequence([int(seed), int(index), BLOCKER_STREAM]))
    w = arch.doc_weakness
    out: list[Blocker] = []

    def add(kind: str, p: float, p_carve: float) -> None:
        present = b.random() < p
        carve = b.random() < p_carve
        keys = list(KINDS[kind].carve_outs)
        pick = keys[int(b.integers(len(keys)))]
        sacred = kind in PLAIN_SACRED or b.random() < 0.9 - 0.3 * w
        if present:
            out.append(Blocker(kind, (pick,) if carve else (), sacred))

    wholly = d.guarantor_release == "ceases_to_be_wholly_owned"
    # A blocker on a route the document has already closed costs the sponsor nothing to
    # concede; a hole matters where the route is otherwise open, so that is where it is drawn
    # most often.
    add("jcrew", 1.0 if not d.trapdoor else 0.6, 0.15 if not d.trapdoor else 0.55)
    has_jcrew = any(x.kind == "jcrew" for x in out)
    add("pluralsight", (0.15 + 0.35 * (1 - w)) if has_jcrew else 0.0, 0.5 if d.trapdoor else 0.15)
    add("envision", 0.35 if d.trapdoor else 0.0, 0.5)
    add("chewy", (0.75 - 0.3 * w) if wholly else 0.0, 0.5 if d.unrestricted_basket > 0 else 0.15)
    add("serta_uptier", 0.55 if d.subordination_sacred else 0.0, 0.35)
    has_serta = any(x.kind == "serta_uptier" for x in out)
    add("nydj", 0.0 if has_serta else (0.6 if d.subordination_sacred else 0.15), 0.3)
    add("serta_exchange", 0.4 if d.repurchase_language == "dutch_auction_only"
        else 0.1 + 0.25 * (1 - w), 0.0 if d.repurchase_language == "dutch_auction_only" else 0.5)
    add("incora", 0.15 + 0.3 * (1 - w), 0.3)
    add("at_home", 0.25 if d.intercompany_debt_capped else 0.15 + 0.2 * (1 - w),
        0.3 if d.intercompany_debt_capped else 0.5)
    add("omni", 0.5 if arch.key == "post_lme" else 0.0, 0.6)

    plain = [x for x in d.blockers if x != "None of substance"]
    if any(x.kind == "serta_uptier" for x in out):
        # The Serta blocker's line states the sacred right, and its carve-outs qualify it.
        plain = [x for x in plain if not x.startswith("Lien and payment subordination")]
    docs = replace(d, lme_blockers=out, blockers=plain or ([] if out else ["None of substance"]))
    return replace(docs, notes=[_strength_note(docs)] + list(d.notes[1:]))


def _strength_note(d: DocTerms) -> str:
    """The first READ note, said from what the engine finds available, never from the flags
    alone: a sacred subordination right with an unprotected waterfall is not a strong document."""
    live = [x for x in available_structures(d) if x.available]
    holes = [x for x in live if x.carve_out]
    if not live:
        return ("This is a strong document. Every route to a liability management exercise is closed: "
                "read the blockers to see which clause closes each. There is no realistic LME here.")
    if len(live) >= 3:
        out = ("This is a wide-open document. Most liability management structures are available; the "
               "question is which one the sponsor picks, not whether it can.")
    else:
        out = ("A mixed document. Read the repurchase exception, the amendment threshold and the "
               "blockers together: they decide whether a majority can transact around you.")
    if holes:
        out += (" Note the carve-outs: a named blocker is in the document, but a negotiated exception "
                "lets a transaction through it.")
    return out


# A structural resolution is only available if the document permits it. Rather than
# duplicate that logic, ask the module the player will read in Step 6, so a generated case
# can never assert a transaction its own credit agreement forbids.
PATH_STRUCTURE = {"uptier": "uptier", "dropdown": "dropdown",
                  "double_dip": "double_dip", "nonprorata": "exchange"}


def _permits(path: str, d: DocTerms) -> bool:
    if path == "credit_bid":
        # Section 363(k) gives the right to a secured creditor; whether the Required Lenders can
        # direct the agent to exercise it for the whole class is the document's to say.
        return d.credit_bid_authority
    key = PATH_STRUCTURE.get(path)
    if key is None:
        return True
    return next((s.available for s in available_structures(d) if s.key == key), False)


# Most agency sections written since the 2010s let the Required Lenders direct the agent to
# credit bid; some older or bespoke documents do not. The share is this universe's assumption:
# no source in reference/ gives a frequency. Drawn on a stream of its own so that adding the
# term moved no other document term, statement or price.
CREDIT_BID_SHARE = 0.8


def _credit_bid_term(d: DocTerms, seed: int, index: int) -> DocTerms:
    crng = np.random.default_rng(np.random.SeedSequence([int(seed), int(index), CREDIT_BID_STREAM]))
    authority = bool(crng.random() < CREDIT_BID_SHARE)
    note = ("The agency section lets the Required Lenders direct the Administrative Agent to credit "
            "bid all or part of the Obligations in any sale of the Collateral, including under "
            "Section 363 of the Bankruptcy Code. In a sale, the secured lenders can bid their claim "
            "at face instead of cash." if authority else
            "There is no credit bid provision in the agency section: the agent may credit bid the "
            "Obligations only with the consent of each Lender. In a sale, the secured class cannot "
            "bid its claim for the business unless every holder agrees.")
    return replace(d, credit_bid_authority=authority, notes=list(d.notes) + [note])


# The extend-and-exchange (`credit.lme._extend_exchange`) works where pro rata sharing binds
# only lenders of the same class, which the source calls the usual drafting
# (`reference/text/quest-software-lme.txt` [p. 10]) but gives no frequency for: the share is
# this universe's assumption. Drawn on a stream of its own, and the route it opens is only
# open where a Serta-style uptier already is, so no other term, price or path moves; what
# changes is the route the sponsor takes, its litigation read and the ending's clause.
SHARING_BY_CLASS_SHARE = 0.7


def _sharing_term(d: DocTerms, seed: int, index: int) -> DocTerms:
    srng = np.random.default_rng(np.random.SeedSequence([int(seed), int(index), SHARING_STREAM]))
    by_class = bool(srng.random() < SHARING_BY_CLASS_SHARE)
    note = ("Section 2.18 applies pro rata sharing among the Lenders of each Class, and loans whose "
            "maturity a Lender agrees to extend become a separate Class. Since 2025 that is enough for "
            "an extend-and-exchange: the lenders who extend can be exchanged among themselves into "
            "priming debt without amending the sharing provision." if by_class else
            "Section 2.18 applies pro rata sharing to every Term Lender, whatever the maturity or "
            "tranche of its loans. Extending some loans does not take them out of the sharing, so an "
            "extend-and-exchange does not work here.")
    return replace(d, sharing_by_class=by_class, notes=list(d.notes) + [note])


def credit_bid_fits(tranches, final: dict) -> bool:
    """A loan-to-own sale needs a bidder: the class where value breaks must hold a lien and be
    partly paid. Section 363(k) lets only a secured claim be bid (Gatto ch. 16, p. 455); a class
    paid in full has no reason to take the keys, and one paid nothing has nothing to bid with."""
    first = next((t for t in tranches if final[t.id] < 99), None)
    return first is not None and first.secured and 2 < final[first.id] < 99


# --------------------------------------------------------------------------- the stack
def _legacy_stack_draws(rng) -> None:
    """The draws the old one-to-three-class shape made on the main stream, made and discarded.

    Every name's statements, valuation, document and path come from the main stream after
    this point. Dropping these draws would shift all of them, so they are kept, in the order
    and with the generators they always used, and nothing reads the result.
    """
    shape = rng.random()
    old = ([(2, True)] if shape < 0.34 else
           [(2, True), (4, True)] if shape < 0.60 else
           [(2, True), (5, False)] if shape < 0.82 else
           [(2, True), (3, True), (5, False)])
    for rank, sec in old:
        if sec and rank <= 3:
            rng.integers(325, 650)
        elif sec:
            rng.integers(650, 950)
        else:
            rng.uniform(6.0, 10.5)


# The yield each seniority demands while the company is still paying, from the spread grid
# by rating below (situations/CLAUDE.md, Calibration): the issuer at B, and each step down
# the stack a notch lower, as the agencies notch subordinated debt below the issuer.
REQUIRED_SPREAD = {2: 0.0450, 3: 0.0450, 4: 0.0800, 5: 0.0950, 6: 0.1250}


# Long-run recovery by seniority (S&P LossStats, discounted ultimate; situations/CLAUDE.md,
# Calibration). Senior secured notes are first lien paper and take the first lien figure;
# a HoldCo PIK, structurally behind every OpCo creditor, takes the subordinated one.
RECOVERY_BY_RANK = {1: 83.0, 2: 75.0, 3: 75.0, 4: 52.0, 5: 49.0, 6: 32.0}
PAR_MID = 99.875           # with the narrowest spread (0.25) the ask is exactly 100


def _junior_gap(senior: int, junior: int) -> float:
    """How far below a senior class a junior one must quote, as a fraction of its price.

    A fifth of the shortfall in long-run recovery between the two ranks, and never less
    than one and a half per cent: first lien to second lien about six per cent, first lien
    to a HoldCo PIK about eleven, two classes with near-equal recoveries the floor.

    The fifth and the floor are a calibration choice, not a cited figure. They are a floor
    under the waterfall-implied price, and deliberately narrow beside the gaps Moyer reports
    between a company's senior and subordinated debt: 50 against 20 (Boxco, p. 66), 60
    against the low 30s (HealthSouth, 2003, p. 204), 82 against 65 (Chipco, p. 240), all
    PDF pages of reference/text/moyer-distressed-debt-analysis.txt.
    """
    short = 1 - RECOVERY_BY_RANK[junior] / RECOVERY_BY_RANK[senior]
    return max(0.015, 0.2 * short)


def _promised_value(rate: float, pik: bool, years: float, y: float) -> float:
    """Price per 100 of the promised coupons and principal at yield `y`, annual compounding.

    A PIK note pays nothing until maturity, when its accreted principal falls due. Capped at
    101: stressed paper is callable and nobody pays far above the call price for it.
    """
    years = max(years, 0.25)
    disc = (1 + y) ** -years
    if pik:
        v = 100 * (1 + rate) ** years * disc
    else:
        v = 100 * rate * (1 - disc) / y + 100 * disc
    return min(101.0, v)


def _floating(srng, lo: int, hi: int) -> tuple[str, float]:
    bps = int(srng.integers(lo, hi))
    return f"S+{bps}", round(SOFR + bps / 10000, 5)


def _fixed(srng, lo: float, hi: float, suffix: str = "") -> tuple[str, float]:
    c = round(float(srng.uniform(lo, hi)) * 8) / 8          # bonds price in eighths
    return f"{c:.3f}%{suffix}", round(c / 100, 5)


def _stack(srng, arch: Archetype, sector: Sector) -> tuple[list, list]:
    """The classes of debt, as (label, rank, share of funded debt, secured), with coupons.

    Two to six classes, shaped by how the company came to be levered:

    - a buyout that missed its plan, or one living on borrowed time, carries the full
      sponsor stack: term loan B, a second lien, unsecured notes and often a holding company
      PIK note above the equity, which is where value first runs out;
    - a cyclical or secular decliner financed itself in the bond market, so behind the term
      loan sit secured or unsecured notes, sometimes two series of the same unsecured paper
      with different maturities, which rank together and are paid pro rata;
    - a name after its exchange holds the paper that went in at the top, a second lien the
      old bonds were swapped into, and the stub of bonds that did not take part;
    - a covenant name is a smaller, loan-only club deal.

    Two secured classes never share a rank: the waterfall pays a rank's secured claims in
    list order (credit/CLAUDE.md, Known limit). Unsecured classes may share one, and do.
    """
    k = arch.key
    software = sector.name == "Enterprise software"
    layers: list[tuple[str, int, float, bool, tuple[str, float]]] = []

    def add(label, rank, weight, sec, coupon):
        layers.append((label, rank, weight, sec, coupon))

    if k == "post_lme":
        add("First Lien Exchange Term Loan", 2, 0.55, True, _floating(srng, 450, 700))
        add("Second Lien Exchange Notes", 4, 0.25, True, _fixed(srng, 9.0, 11.5))
        add("Non-Exchanged Unsecured Notes", 5, 0.12, False, _fixed(srng, 5.5, 8.0))
        if srng.random() < 0.5:
            add("HoldCo PIK Toggle Notes", 6, 0.08, False, _fixed(srng, 10.5, 13.5, " PIK toggle"))
    elif k == "covenant_breach":
        add("First Lien Term Loan B", 2, 0.78, True, _floating(srng, 375, 600))
        if srng.random() < 0.8:
            add("Second Lien Term Loan", 4, 0.22, True, _floating(srng, 700, 925))
    else:
        sponsor = k in ("levered_misfire", "liquidity_wall", "in_court")
        add("First Lien Term Loan B", 2, 0.55 if sponsor else 0.50, True, _floating(srng, 325, 600))
        if not sponsor and srng.random() < 0.6:
            add("Senior Secured Notes", 3, 0.20, True, _fixed(srng, 6.25, 9.0))
        if sponsor and srng.random() < 0.85:
            add("Second Lien Term Loan", 4, 0.18, True, _floating(srng, 650, 925))
        elif not sponsor and srng.random() < 0.25:
            add("Second Lien Notes", 4, 0.14, True, _fixed(srng, 8.5, 11.0))
        if software and srng.random() < 0.6:
            add("Convertible Senior Notes", 5, 0.14, False, _fixed(srng, 0.75, 3.5))
        two_series = srng.random() < (0.35 if sponsor else 0.50)
        if two_series:
            add("Unsecured Notes due {due}", 5, 0.12, False, _fixed(srng, 5.5, 8.5))
            add("Unsecured Notes due {due}", 5, 0.12, False, _fixed(srng, 6.5, 10.0))
        elif srng.random() < 0.9:
            add("Senior Unsecured Notes", 5, 0.20, False, _fixed(srng, 6.0, 10.5))
        if sponsor and srng.random() < 0.65:
            add("HoldCo PIK Toggle Notes", 6, 0.08, False, _fixed(srng, 10.5, 13.5, " PIK toggle"))
        elif not sponsor and srng.random() < 0.3:
            add("Senior Subordinated Notes", 6, 0.08, False, _fixed(srng, 8.5, 11.5))

    # Each weight moves by up to a fifth, then they are scaled to the funded debt.
    layers.sort(key=lambda x: x[1])                           # stable: senior first
    w = [wt * float(srng.uniform(0.8, 1.2)) for _, _, wt, _, _ in layers]
    tot = sum(w)
    mix = [(lab, rank, round(wi / tot, 4), sec) for (lab, rank, _, sec, _), wi in zip(layers, w)]
    mix[0] = (mix[0][0], mix[0][1], round(1 - sum(m[2] for m in mix[1:]), 4), mix[0][3])
    return mix, [c for *_, c in layers]


def _choose_path(seed: int, index: int, arch: Archetype, docs: DocTerms, impaired: bool) -> str:
    if not impaired:
        return "recovers"
    allowed = {p: w for p, w in arch.paths.items() if p != "recovers" and _permits(p, docs)}
    if not allowed:
        return "prepack"
    prng = np.random.default_rng(np.random.SeedSequence([int(seed), int(index), PATH_STREAM]))
    keys = list(allowed)
    w = np.array([allowed[k] for k in keys])
    return str(keys[int(prng.choice(len(keys), p=w / w.sum()))])


def _price_from(wf, name: str) -> float:
    row = wf[wf["claim"] == name]
    if row.empty:
        return 0.0
    return float(row["recovery_pct"].iloc[0])


def generate(seed: int, index: int, cid: str | None = None) -> Situation:
    """One company. Identical for a given (seed, index) whatever else exists.

    `cid` overrides the ticker when `universe` has to make it unique. It is passed in rather
    than patched on afterwards because the segment note is keyed on the id, and the business
    write-up quotes the segment note.
    """
    rng = np.random.default_rng(np.random.SeedSequence([int(seed), int(index)]))
    sector: Sector = SECTORS[int(rng.integers(len(SECTORS)))]
    arch: Archetype = ARCHETYPES[int(rng.integers(len(ARCHETYPES)))]
    first = FIRST[int(rng.integers(len(FIRST)))]
    name = f"{first} {SUFFIX[sector.name][int(rng.integers(4))]}"
    cid = cid or _ticker(first, index)

    # ---- scale and trajectory
    rev0 = float(np.round(rng.uniform(260, 2400), -1))
    g1, g2, gf = arch.rev_path
    g1 += float(rng.normal(0, 0.025)); g2 += float(rng.normal(0, 0.025))
    revs = [rev0, rev0 * (1 + g1), rev0 * (1 + g1) * (1 + g2)]

    gm0 = _pick(rng, sector.gm)
    sga0 = _pick(rng, sector.sga)
    capex_pct = _pick(rng, sector.capex_pct)
    da_pct = _pick(rng, sector.da_pct)
    tax = 0.25

    # Margin compresses through gross margin and operating leverage in SG&A.
    gms = [gm0, gm0 + arch.margin_drift * 0.6, gm0 + arch.margin_drift * 1.4]
    sgas = [sga0, sga0 * (revs[0] / revs[1]) ** 0.35, sga0 * (revs[0] / revs[2]) ** 0.45]
    sgas = [min(sg, gm - 0.015) for sg, gm in zip(sgas, gms)]

    # The capital structure is settled before the statements are built, because interest
    # expense is one of the drivers. A company whose income statement has no interest line
    # is not a credit, and its coverage ratio would be a fiction.
    entry_ebitda_pre = revs[0] * max(0.02, gms[0] - sgas[0])
    # Leverage at the time the debt was raised, which differs by archetype: a cyclical was
    # financed conservatively and only looks levered now, while a buyout that missed its
    # plan was levered from the first day.
    target_lev = float(rng.uniform(*arch.leverage))
    total_debt = round(entry_ebitda_pre * target_lev, 1)
    abl_commitment = round(revs[2] * float(rng.uniform(0.05, 0.12)), 0)
    abl_drawn = round(abl_commitment * float(rng.uniform(0.0, 0.85)), 0) if rng.random() < 0.6 else 0.0

    # The stack's shape, coupons, prices and notes come from a stream of their own, so the
    # structure can be deepened without moving the statements, the valuation or the path.
    # The main stream still makes the draws the old one-to-three-class shape made here, in
    # the same order, purely to keep every later main-stream draw where it was.
    _legacy_stack_draws(rng)
    srng = np.random.default_rng(np.random.SeedSequence([int(seed), int(index), STACK_STREAM]))
    mix, coupons = _stack(srng, arch, sector)
    interest_run_rate = sum(total_debt * share * rate for (_, _, share, _), (_, rate) in zip(mix, coupons))
    interest_run_rate += abl_drawn * 0.0785

    labels = ["FY24", "FY25", "LTM Dec-26"]   # FY24, FY25 then the year to Dec-26
    addback_menu = [
        ("Transformation programme costs", 0.35), ("Run-rate cost savings not yet realised", 0.15),
        ("Store closure and exit costs", 0.55), ("Litigation settlement", 0.80),
        ("Management transition", 0.85), ("Non-recurring freight premium", 0.45),
        ("Pro forma acquisition EBITDA", 0.25), ("Idle capacity costs", 0.60),
        ("Systems implementation", 0.50), ("Stock compensation", 0.30),
    ]
    picks = rng.choice(len(addback_menu), size=3, replace=False)

    years = []
    for i, (lab, r, gmx, sgx) in enumerate(zip(labels, revs, gms, sgas)):
        ebitda_m = max(0.02, gmx - sgx)
        addbacks = []
        for n, (pi) in enumerate(picks[: 1 + i]):
            label, legit = addback_menu[int(pi)]
            size = r * ebitda_m * float(rng.uniform(0.04, 0.16)) * (1 + 0.5 * i)
            addbacks.append((label, round(size, 1), legit))
        years.append(YearInput(
            lab, round(r, 1), round(gmx, 4), round(sgx, 4),
            da=round(r * da_pct, 1),
            interest=round(interest_run_rate * (0.90, 0.96, 1.0)[i], 1), tax_rate=tax,
            capex=round(r * capex_pct * (1 - 0.12 * i), 1),
            delta_nwc=round(r * float(rng.uniform(-0.02, 0.03)) * (1 if i == 0 else -1), 1),
            addbacks=addbacks,
            cash=round(r * float(rng.uniform(0.02, 0.09)) * (1 - 0.15 * i), 1),
            receivables=round(r * float(rng.uniform(0.08, 0.16)), 1),
            inventory=round(r * (0.14 if sector.name in ("Specialty retail", "Building products",
                                                         "Consumer packaged goods") else 0.05), 1),
            payables=round(r * (1 - gmx) * float(rng.uniform(0.12, 0.22)), 1),
            ppe=round(r * (0.55 if sector.asset_heavy else 0.18), 1),
            intangibles=round(r * float(rng.uniform(0.10, 0.45)), 1),
            rent=round(r * (0.035 if not sector.asset_heavy else 0.012), 1),
            lease_liability=round(r * (0.22 if not sector.asset_heavy else 0.06), 1),
            factoring=round(r * 0.05, 1) if rng.random() < 0.22 else 0.0))

    # ---- working capital has to agree with itself
    # The cash flow statement's working capital line and the balance sheet are two views
    # of one movement, and drawing them from separate distributions made them disagree on
    # all 48 names. `delta_nwc` is the driver everything downstream reads — operating cash
    # flow, free cash flow, the runway, the drills — so the balance sheet is derived from
    # it rather than beside it. The first year is the anchor and keeps what it was dealt.
    for i in range(1, len(years)):
        prev, cur = years[i - 1], years[i]
        target = (prev.receivables + prev.inventory - prev.payables) + cur.delta_nwc
        need = target - (cur.receivables + cur.inventory - cur.payables)
        # Split the correction between receivables and payables in proportion to their
        # size, so neither line carries the whole of it and goes implausible. Inventory
        # is left alone: it is set by what the sector actually holds.
        w = cur.receivables / max(cur.receivables + cur.payables, 1e-9)
        cur.payables = round(max(0.04 * cur.revenue * (1 - cur.gross_margin),
                                 cur.payables - need * (1 - w)), 1)
        cur.receivables = round(target + cur.payables - cur.inventory, 1)

    # ---- valuation: the truth, and what the market thinks
    honest_ltm = build_year(years[2]).honest_ebitda
    mid_cycle = honest_ltm
    if arch.key == "cyclical_trough":
        mid_cycle = honest_ltm * float(rng.uniform(1.6, 2.4))     # the whole point of a trough
    elif arch.key == "in_court":
        mid_cycle = honest_ltm * float(rng.uniform(1.05, 1.25))
    else:
        # Not a cycle, so the trailing year is not the bottom: a business losing ground is
        # worth what it will earn next year, on the archetype's own forward revenue path
        # and margin drift. Valuing it on the trailing year as if the decline had stopped
        # let every maturity-wall name and most decliners end with every class at par.
        g = arch.rev_path[2]
        mid_cycle = max(honest_ltm * 0.3,
                        honest_ltm * (1 + g) + revs[2] * (1 + g) * arch.margin_drift)
    mult = _pick(rng, sector.multiple) * float(rng.uniform(0.80, 1.00))
    true_ev = round(mid_cycle * mult, 0)
    market_ev = round(true_ev * float(rng.uniform(0.70, 1.30)), 0)

    docs = _credit_bid_term(_sharing_term(_blocker_terms(_docs(rng, arch.doc_weakness, sector),
                                                         seed, index, arch), seed, index),
                            seed, index)

    # ---- prices today, from the market's enterprise value
    def claims_for(debt_mix, abl, trade) -> list[Claim]:
        cl = []
        if abl:
            cl.append(Claim("ABL revolver", 1, abl, True))
        for label, rank, share, sec in debt_mix:
            cl.append(Claim(label, rank, round(total_debt * share, 1), sec, subordinated=rank >= 6))
        if trade:
            cl.append(Claim("Trade and other unsecured", 5, trade, False))
        return cl

    trade_claims = round(revs[2] * float(rng.uniform(0.04, 0.10)), 0)
    months = int(rng.integers(9, 68))
    rng.integers(len(MONTHS))       # once the maturity month; kept so later draws stay put
    if arch.key == "liquidity_wall":
        # A wall is a maturity the company cannot refinance: the first class falls due
        # inside eighteen months, which is what the archetype's description promises.
        months = 9 + months % 10

    # Maturities run later down the stack. A class's date is counted from the as-of month,
    # December 2026, so the date printed and the months to maturity are one fact. Two series
    # of the same notes carry their year in the name, because that is how the market tells
    # them apart.
    dues = []
    for label, *_ in mix:
        if "{due}" in label and dues and (11 + dues[-1]) // 12 == (11 + months) // 12:
            months += 12          # two series of one bond never share a year, or a name
        dues.append(months)
        months += int(srng.integers(6, 16))
    mix = [(label.format(due=2026 + (11 + d) // 12), rank, share, sec)
           for (label, rank, share, sec), d in zip(mix, dues)]

    claims = claims_for(mix, abl_drawn, trade_claims)

    # Whether anyone is impaired decides whether there is a restructuring at all: at what the
    # business is truly worth, a company whose value covers its debt refinances. Only an
    # impaired company draws a path, from the archetype's candidates its document permits,
    # weighted, on a stream of its own. Taking the first permitted candidate once made a
    # prepack, which needs no permission, win twenty of forty-eight names; drawing blind and
    # correcting afterwards left eight names in an LME that paid every class in full.
    wf_true = waterfall(true_ev, max(build_year(years[2]).cash, 0.0), claims,
                        admin_costs=PATH_ADMIN["prepack"] * true_ev)
    impaired = any(_price_from(wf_true, label) < 99 for label, *_ in mix)
    path = _choose_path(seed, index, arch, docs, impaired)
    wf_now = waterfall(market_ev, max(build_year(years[2]).cash, 0.0), claims,
                       admin_costs=0.03 * market_ev)

    # Classes of one rank are paid pro rata, so the market prices them off one recovery:
    # one draw of noise per rank, not per class.
    noise = {}
    tranches = []
    for n, (label, rank, share, sec) in enumerate(mix):
        amt = round(total_debt * share, 1)
        implied = _price_from(wf_now, label)
        # A risky bond is worth what it pays if the company muddles through, weighted by the
        # chance it does, plus what it recovers if it does not. The stage sets that chance.
        # "What it pays" is the class's own promised coupons and principal discounted at the
        # yield its seniority demands, not par: a HoldCo PIK due in nine years is not worth
        # par even if nothing goes wrong, and pricing every class off par put a floor near 55
        # under the whole stack, however deep and however worthless in the waterfall.
        nearness = {"Early stress": 0.45, "Deteriorating": 0.68, "Cyclical trough": 0.55,
                    "Post-LME": 0.78, "In Chapter 11": 0.92}[arch.stage]
        coupon, rate = coupons[n]
        performing = _promised_value(rate, "PIK" in coupon, dues[n] / 12, SOFR + REQUIRED_SPREAD[rank])
        px = implied * nearness + performing * (1 - nearness)
        if rank not in noise:
            noise[rank] = float(srng.uniform(0.95, 1.05))
        # Capped so the ask is at most par: Book.mark holds debt at par once the cycle moves,
        # and a flat cycle quotes this anchor untouched, so the two agree only if it is.
        px = min(PAR_MID, max(4.0, px * noise[rank]))
        # A junior class quotes strictly below every class ahead of it, by a gap that grows
        # with how far down it sits. Clamping it level once put a HoldCo PIK at its second
        # lien's price whenever a rank's noise drew higher than the one above it.
        for t in tranches:
            if t.rank < rank:
                px = min(px, t.mid * (1 - _junior_gap(t.rank, rank)))
        # In Chapter 11 every claim is accelerated, so maturity and coupon stop mattering and
        # classes of one rank "should logically trade at the same price level" (Moyer,
        # Distressed Debt Analysis, reference/text/moyer-distressed-debt-analysis.txt p. 246).
        # Pricing each off its own promised coupons once put FAI6's convertible senior notes
        # at 7.76 beside its senior unsecured notes at 10.36.
        if arch.stage == "In Chapter 11":
            peer = next((t for t in tranches if t.rank == rank), None)
            if peer is not None:
                px = peer.mid
        spread = max(0.25, min(4.0, (100 - px) * 0.06))
        due = dues[n]
        tranches.append(Tranche(
            f"{cid}_{['R','T','N','S','U','J'][rank - 1]}{n}", label, rank, amt, coupon, rate,
            f"{MONTHS[(11 + due) % 12]} {2026 + (11 + due) // 12}", due, sec,
            round(px - spread / 2, 2), round(px + spread / 2, 2),
            borrowable=px > 20 and srng.random() < 0.8,
            note=_tranche_note(srng, label, px, rank, arch)))

    eq_resid = max(0.0, market_ev + build_year(years[2]).cash - total_debt - abl_drawn - trade_claims)
    shares = round(float(rng.uniform(28, 220)), 1)
    eq_px = max(0.12, round(eq_resid / shares * float(rng.uniform(0.6, 1.5)), 2))

    # ---- the resolution, computed
    def resolve(p: str, dip: float = 0.0):
        ev = round(true_ev * PATH_EV[p], 0)
        adm = round(PATH_ADMIN[p] * ev, 1)
        # The balance-sheet cash the player's own waterfall uses (analysis.metrics.recovery_at).
        # It was once halved here with no stated reason, which left a thin junior class up to
        # thirty points from the waterfall the player can run.
        # A DIP is new money ranking ahead of every prepetition claim, as recovery_at ranks it.
        return ev, adm, waterfall(ev, max(build_year(years[2]).cash, 0.0), claims,
                                  admin_costs=adm + dip)

    res_ev, admin, wf_end = resolve(path)
    # A company only "recovers" if the recovered value actually covers its debt. Where it does
    # not, the balance sheet has to be fixed whatever happens to earnings, so the path changes.
    if path == "recovers" and _price_from(wf_end, tranches[-1].name) < 92:
        path = "prepack"
        res_ev, admin, wf_end = resolve(path)
    # A dividing transaction needs a class with something to divide: partly paid, not wiped
    # out. Where the only impaired class is worthless the structure is fixed by a plan that
    # cancels it, not by priming anyone.
    if path in endings.DIVIDING and not any(2 < _price_from(wf_end, t.name) < 99 for t in tranches):
        path = "prepack"
        res_ev, admin, wf_end = resolve(path)
    # The consequences — a DIP's size, the group's share and its price against the rest —
    # come from a stream of their own, so they can change without moving anything else.
    erng = np.random.default_rng(np.random.SeedSequence([int(seed), int(index), ENDING_STREAM]))
    dip = endings.dip_for(path, res_ev, erng)
    if dip:
        res_ev, admin, wf_end = resolve(path, dip)
    # A 363 sale to the secured lenders is only a loan-to-own sale if the class where value
    # breaks is secured and has a claim worth bidding. Where it is not, a plan fixes it instead.
    if path == "credit_bid" and not credit_bid_fits(
            tranches, {t.id: _price_from(wf_end, t.name) for t in tranches}):
        path = "prepack"
        res_ev, admin, wf_end = resolve(path)
        dip = endings.dip_for(path, res_ev, erng)
        if dip:
            res_ev, admin, wf_end = resolve(path, dip)
    final = {t.id: round(min(100.0, _price_from(wf_end, t.name)), 1) for t in tranches}
    if path == "recovers":
        # No restructuring: the paper is refinanced rather than distributed, so it returns
        # towards par. The floor reflects a refinancing, not a waterfall.
        final = {t.id: round(min(100.0, max(final[t.id], 94 + 2 * (3 - min(t.rank, 3)))), 1)
                 for t in tranches}
    fulcrum_row = wf_end[wf_end["fulcrum"]]
    fulcrum_name = str(fulcrum_row["claim"].iloc[0]) if not fulcrum_row.empty else tranches[-1].name
    fulcrum_id = next((t.id for t in tranches if t.name == fulcrum_name), tranches[-1].id)
    group = endings.split(path, tranches, final, fulcrum_id, erng)
    eq_final = 0.0 if path != "recovers" else round(
        max(0.0, res_ev + build_year(years[2]).cash - total_debt - abl_drawn - trade_claims) / shares, 2)

    # The main stream is drawn here in the order it always was, so the prose can change
    # without moving a single number. Wording is chosen from a stream of its own.
    why_capital = _why_capital(rng, name, arch, tranches, honest_ltm, total_debt)
    ind_draws = _industry(rng, sector, arch)
    bus_draws = _business(rng)
    mgmt_draws = _management(rng)
    sit = Situation(
        id=cid, name=name, sector=sector.name, stage=arch.stage,
        as_of="December 2026", difficulty=arch.difficulty,
        one_liner=f"{sector.name} at {total_debt / max(honest_ltm, 1):.1f}x — {_headline(arch, docs)}.",
        why_capital=why_capital, sources_uses=_sources_uses(mix, total_debt, abl_commitment),
        industry="", business="", management="",
        risk_flags=_flags(rng, sector, arch),
        situation=_situation(rng, name, arch, tranches, honest_ltm, total_debt, years, docs),
        years=[build_year(y) for y in years],
        comps=_comps(rng, sector, mult),
        asset_values=_assets(rng, sector, true_ev),
        tranches=tranches,
        equity=Equity(shares=shares, bid=round(max(0.01, eq_px - _eq_spread(eq_px)), 2),
                      ask=round(eq_px + _eq_spread(eq_px), 2),
                      note="Listed. Borrow is available but the rebate is punitive."
                      if eq_px > 1 else "Sub-$1 and at risk of delisting. Borrow is expensive."),
        abl_drawn=abl_drawn, abl_commitment=abl_commitment, trade_claims=trade_claims,
        docs=docs,
        news=_news(rng, name, arch, sector, tranches, honest_ltm),
        hidden=Hidden(
            path=path, path_label=PATH_LABEL[path],
            narrative="",
            weeks_to_resolution=PATH_WEEKS[path] + int(rng.integers(-4, 9)),
            ev_at_resolution=res_ev, admin_costs=admin, dip_new_money=dip,
            final_prices=final, equity_final=eq_final, fulcrum_id=fulcrum_id,
            lesson="",
            plan_flows=_plan_flows(path, tranches, final, wf_end, group),
            participated_bonus={group.tranche_id: group.inside} if group else {},
            excluded_penalty={group.tranche_id: group.outside} if group else {}),
        teaches=[arch.stage, PATH_LABEL[path], sector.name])

    prng = np.random.default_rng(np.random.SeedSequence([int(seed), int(index), PROSE_STREAM]))
    figs = sit.years
    segs, corporate = segments(sit)
    # The ending, written from what was built: the transaction and the clause behind it, the
    # value and where it broke, every class from its price today to what it received, and
    # the group against the outsiders.
    h = sit.hidden
    ltm = sit.years[-1]
    upto = next(i for i, t in enumerate(tranches) if t.id == fulcrum_id)
    break_turns = (abl_drawn + sum(t.amount for t in tranches[: upto + 1])) / max(ltm.honest_ebitda, 1)
    eq_mid = (sit.equity.bid + sit.equity.ask) / 2
    told = dict(path=path, docs=docs, tranches=tranches, final=final, group=group,
                fulcrum_name=fulcrum_name, true_ev=true_ev, market_ev=market_ev,
                cyclical=arch.key == "cyclical_trough",
                honest=ltm.honest_ebitda, adjusted=ltm.adjusted_ebitda, prng=erng)
    h = replace(h,
                narrative=endings.narrative(name=name, weeks=h.weeks_to_resolution, res_ev=res_ev,
                                            admin=admin, dip=dip, flows=h.plan_flows,
                                            break_turns=break_turns, reported=ltm.ebitda,
                                            headline=arch.headline,
                                            debt=abl_drawn + total_debt + trade_claims,
                                            cash=ltm.cash, equity_value=eq_final * shares, **told),
                lesson=endings.lesson(equity_mid=eq_mid, equity_final=eq_final, **told))
    return replace(
        sit, hidden=h,
        industry=prose.industry(prng, sector, arch, *ind_draws, figs),
        business=prose.business(prng, name, sector, figs, segs, corporate, *bus_draws),
        management=prose.management(prng, arch, *mgmt_draws, figs, docs, tranches))


# --------------------------------------------------------------------------- prose
def _headline(arch: Archetype, docs: DocTerms) -> str:
    """The archetype's one-line description, unless the document contradicts it.

    The covenant-breach archetype is dealt its document like every other, so some of its
    names are covenant-lite; for those, a covenant 'about to be tripped' would be false.
    """
    if arch.key == "covenant_breach" and docs.maintenance_covenant is None:
        return ("earnings falling towards the limits of a covenant-lite document, where lenders get "
                "no say until a payment is missed or a maturity arrives")
    return arch.headline


def _tranche_note(rng, label: str, px: float, rank: int, arch: Archetype) -> str:
    if px > 92:
        return "Trades close to par. The question here is refinancing risk, not recovery."
    if px > 72:
        return "Stressed but not distressed. Still priced to maturity rather than to recovery."
    if px > 45:
        holder = str(rng.choice(["Two CLOs are forced sellers on the downgrade",
                                 "A crossover fund has been building a position",
                                 "A par lender is rotating out at the end of the quarter",
                                 "The syndicate is unusually concentrated: four holders own most of it"]))
        return f"{holder}. Below 70 cents this is a recovery instrument, not a yield instrument."
    return str(rng.choice([
        "Trades flat, no accrued. Priced entirely off expected recovery.",
        "Thin and by appointment. A size order will move it several points.",
        "Mostly held by funds that bought it at this level and want a seat at the table."]))


def _why_capital(rng, name, arch, tranches, ebitda, debt) -> str:
    seller = str(rng.choice([
        "CLOs forced out by a downgrade below B-, which is a mechanical seller rather than an informed one",
        "a par credit fund whose mandate does not allow it to hold a loan trading below 80",
        "a crossover buyer who bought this eighteen months ago at a higher price and has lost patience",
        "an index fund rebalancing out of the name after it fell out of the high-yield index"]))
    px = tranches[0].mid
    return (
        f"Nobody is raising money here. {name} issued this debt in better years and the paper is now being "
        f"offered to you by {seller}.\n\n"
        f"The headline numbers are {debt / max(ebitda, 1):.1f}x gross leverage on trailing EBITDA of "
        f"${ebitda:,.0f}M, and the senior paper is quoted around {px:.0f}. That price implies a view about "
        f"enterprise value. Your job is to work out whether it is the right view, and if it is wrong, which "
        f"instrument in the structure gives you the best claim on the answer.\n\n"
        f"Read the sources and uses first. It tells you what the money was raised for, and therefore what "
        f"you would be funding if you bought in here.")


# What a post-exchange name's paper was at close. The exchange loan is the old term loan,
# and both the second lien notes and the stub are the old unsecured bonds, swapped at par
# for the holders who took part. The sources and uses describe the buyout, so they show
# the stack the buyout raised, not the one the exchange left.
_AT_CLOSE = {"First Lien Exchange Term Loan": "First Lien Term Loan B",
             "Second Lien Exchange Notes": "Senior Unsecured Notes",
             "Non-Exchanged Unsecured Notes": "Senior Unsecured Notes"}


def _sources_uses(mix, total_debt, abl) -> list[tuple[str, float, float]]:
    raised: dict[str, float] = {}
    for label, _, share, _ in mix:
        k = _AT_CLOSE.get(label, label)
        raised[k] = raised.get(k, 0.0) + total_debt * share
    out = [(label, round(amt, 1), 0.0) for label, amt in raised.items()]
    out.append(("Sponsor equity", round(total_debt * 0.42, 1), 0.0))
    out.append((f"ABL revolver (${abl:,.0f}M commitment, undrawn at close)", 0.0, 0.0))
    total_sources = sum(s for _, s, _ in out)
    out.append(("Purchase price of the business", 0.0, round(total_sources * 0.88, 1)))
    out.append(("Refinance existing debt", 0.0, round(total_sources * 0.07, 1)))
    out.append(("Fees and expenses", 0.0, round(total_sources * 0.05, 1)))
    return out


def _industry(rng, sector: Sector, arch: Archetype) -> tuple[str, int, str]:
    """The archetype's pressure paragraph and the two main-stream draws the industry write-up uses."""
    pressure = {
        "cyclical_trough": "The industry is at a cyclical low. Capacity is being withdrawn, which is what "
                           "ends these cycles, and no new capacity is being financed at current prices.",
        "secular_decline": "Demand is in slow structural decline, somewhere between two and four per cent a "
                           "year. That is slow enough that each year looks like an operating problem and fast "
                           "enough that ten years of it is fatal.",
        "levered_misfire": "The industry is stable. This is a company-specific problem, which is usually the "
                           "better kind to underwrite because the business does not have to fight the market "
                           "as well as the balance sheet.",
        "liquidity_wall": "The industry is adequate and the capital markets are not. Several peers have "
                          "refinanced in the last year, which tells you the door is open for the right credit.",
        "covenant_breach": "The industry has had two soft quarters. Peers have had the same, which matters: "
                           "lenders are more patient with a sector problem than a company problem.",
        "post_lme": "The industry is unchanged. What changed is this company's capital structure, and the "
                    "relationship between its lenders.",
        "in_court": "The industry is functioning. Competitors are taking share while this business is in "
                    "court, which is the real cost of a long case.",
    }[arch.key]
    top4 = int(rng.integers(34, 72))
    switching = str(rng.choice(['low', 'low', 'moderate', 'high']))
    return pressure, top4, switching


def _business(rng) -> tuple[int, int, int]:
    """Main-stream draws for the business write-up: fixed cost share, top customer, renewal.

    Six integers have always been drawn here. Three of them once fed a segment count and an
    operating-leverage claim that the segment note and the statements now supply, and they
    are still drawn so that nothing after this point in the stream moves.
    """
    rng.integers(2, 4); rng.integers(55, 80)
    fixed = int(rng.integers(55, 78))
    rng.integers(5, 12); rng.integers(20, 40)
    return fixed, int(rng.integers(6, 28)), int(rng.integers(8, 30))


def _management(rng) -> tuple[float, str]:
    quality = float(rng.random())
    sponsor = str(rng.choice([
        "The sponsor has written the equity down to zero internally but has not said so publicly. They will "
        "fund a new-money solution only if it comes with a release and a bigger share of the upside.",
        "The sponsor has already put in a second cheque and has told lenders it will not put in a third.",
        "The sponsor is at the end of its fund life and wants this off the books, which makes it a motivated "
        "counterparty in any negotiation.",
        "The sponsor retains full board control and has hired restructuring counsel, which is usually the "
        "first sign that a liability management exercise is being modelled."]))
    return quality, sponsor


def _flags(rng, sector: Sector, arch: Archetype) -> dict[str, int]:
    out = dict(sector.flags)
    bump = {"cyclical_trough": "Cyclicality", "secular_decline": "Secular decline",
            "levered_misfire": "Competitive dynamic", "liquidity_wall": "Cyclicality",
            "covenant_breach": "Competitive dynamic", "post_lme": "Competitive dynamic",
            "in_court": "Competitive dynamic"}[arch.key]
    out[bump] = min(5, out[bump] + 1)
    k = list(out)[int(rng.integers(8))]
    out[k] = max(1, min(5, out[k] + int(rng.integers(-1, 2))))
    return out


def _situation(rng, name, arch, tranches, ebitda, debt, years, docs) -> str:
    ltm = build_year(years[2])
    adj = ltm.adjusted_ebitda
    runway = (ltm.cash / max(-ltm.fcf, 1) * 12) if ltm.fcf < 0 else 99
    runway_text = (f"about {runway:.0f} months of runway on current burn"
                   if runway < 36 else "free cash flow is positive, so liquidity is not the binding constraint")
    cov = (f"The maintenance covenant is {docs.maintenance_covenant}, with "
           f"{docs.covenant_headroom:.0%} of the cushion left. On the current trajectory it is tested again "
           f"in {int(rng.integers(1, 4))} quarters."
           if docs.covenant_headroom is not None else
           "There is no maintenance covenant, so lenders have no seat at the table until a payment is missed "
           "or a maturity arrives. That is the single most important fact about the timing of this situation.")
    stage_line = {
        "Early stress": "Nothing has broken yet. This is the stage where the documents matter more than the "
                        "credit analysis, because a majority of your fellow lenders can still transact "
                        "around you while there is value to move.",
        "Deteriorating": "The direction is set and the argument is about timing. Every quarter of delay "
                         "transfers value from creditors to the equity's option.",
        "Cyclical trough": "The ratios look like a default and the business may simply be at the bottom. "
                           "Trailing EBITDA is the wrong denominator for a cyclical, and the market is using "
                           "it anyway.",
        "Post-LME": "The liability management exercise is done. Some lenders got primed and some did not, and "
                    "the two groups are now adversaries. Read the new documents, not the old ones.",
        "In Chapter 11": "Filed. The fight is about enterprise value: everything else follows from where "
                         "value breaks, and the valuation experts on each side are $400M apart.",
    }[arch.stage]
    return (
        f"Reported EBITDA for the last twelve months is ${ltm.ebitda:,.0f}M. Management reports "
        f"${adj:,.0f}M adjusted, a difference of ${adj - ltm.ebitda:,.0f}M across "
        f"{len(ltm.addbacks)} add-back lines. Gross leverage is {debt / max(ltm.ebitda, 1):.1f}x on the "
        f"reported figure and {debt / max(adj, 1):.1f}x on management's. Neither is the number you should "
        f"use; Step 3(a) is where you build the one you can defend.\n\n"
        f"Liquidity: ${ltm.cash:,.0f}M of cash and free cash flow of ${ltm.fcf:,.0f}M — {runway_text}.\n\n"
        f"{cov}\n\n"
        f"The nearest maturity is {min(t.months_to_maturity for t in tranches)} months out. "
        f"{stage_line}")


def _comps(rng, sector: Sector, mult: float) -> list[Comp]:
    return [
        Comp(f"{sector.name} leader, investment grade", round(mult * float(rng.uniform(1.25, 1.55)), 1),
             "Scale, balance sheet and a lower cost of capital. Not a comparable for this credit."),
        Comp(f"{sector.name} peer, BB", round(mult * float(rng.uniform(1.00, 1.20)), 1),
             "The closest public comparable. Check whether its margin structure matches."),
        Comp(f"{sector.name} peer, B", round(mult * float(rng.uniform(0.82, 1.00)), 1),
             "Similar leverage and similar problems. Arguably the right anchor."),
        Comp("Precedent: strategic acquisition, 2025", round(mult * float(rng.uniform(1.10, 1.40)), 1),
             "A control premium and synergies. Use it as a ceiling, not a midpoint."),
        Comp("Precedent: distressed sale, 2024", round(mult * float(rng.uniform(0.58, 0.80)), 1),
             "A forced seller inside a bankruptcy. Use it as the floor."),
    ]


def _assets(rng, sector: Sector, ev: float) -> list[tuple[str, float, float]]:
    out = []
    shares = [0.52, 0.28, 0.20][: len(sector.assets)]
    for label, sh in zip(sector.assets, shares):
        base = ev * sh * float(rng.uniform(0.55, 0.85))
        out.append((label, round(base * 0.78, 0), round(base * 1.24, 0)))
    return out


def _news(rng, name, arch, sector, tranches, ebitda) -> list[NewsItem]:
    short = name.split()[0]
    px = tranches[0].mid
    items = [
        NewsItem(-190, "8-K", f"{short} reports third quarter results below consensus",
                 f"Revenue fell {float(rng.uniform(3, 11)):.1f}% against the prior year. Management "
                 f"attributed the shortfall to volume rather than price and reiterated full year guidance.",
                 "bearish"),
        NewsItem(-150, "Rating action",
                 f"Moody's downgrades {short} to {str(rng.choice(['B3', 'Caa1', 'Caa2']))}, outlook negative",
                 "The downgrade cites leverage and the agency's expectation of negative free cash flow. "
                 "Note the mechanical consequence: CLOs with caps on sub-B- holdings become forced sellers.",
                 "bearish"),
        NewsItem(-120, "Octus", f"{short} loan quoted {px - 6:.0f}/{px - 4:.0f} as CLOs step back",
                 "Two accounts were reported offering size. Dealers described the market as thin and "
                 "one-directional.", "bearish"),
        NewsItem(-95, "Wire", f"{sector.name}: industry data shows "
                              f"{str(rng.choice(['a second consecutive soft quarter', 'early signs of stabilisation', 'continued price pressure']))}",
                 "Sector-level data. Useful for separating what is happening to this company from what is "
                 "happening to everyone.", "neutral"),
        NewsItem(-70, "Press release", f"{short} appoints a chief transformation officer",
                 f"A newly created role reporting to the chief executive, with a mandate to deliver "
                 f"${float(rng.uniform(15, 60)):.0f}M of annualised savings. Whether those savings appear in "
                 f"reported EBITDA is the question Step 3(a) exists to answer.", "neutral"),
        NewsItem(-55, "Bloomberg", f"{short} said to have retained advisers",
                 str(rng.choice([
                     "People familiar with the matter say restructuring counsel and a financial adviser have "
                     "been engaged. Both the company and the adviser declined to comment.",
                     "The company is said to be evaluating liability management options, including a "
                     "transaction involving an unrestricted subsidiary. No decision has been taken."])),
                 "bearish"),
        NewsItem(-40, "Blog", f"Short report alleges aggressive revenue recognition at {short}",
                 "A single anonymous author with a disclosed short position. No documentary support is "
                 "offered and no other source has reported the claim. Treat it as noise until it is "
                 "corroborated.", "bearish", signal=False),
        NewsItem(-22, "Octus", f"Ad hoc group of {short} lenders forms, retains counsel",
                 f"The group is reported to hold roughly {int(rng.integers(38, 72))}% of the first lien. "
                 f"Whether that is enough to block depends on the amendment threshold in the credit "
                 f"agreement, which is Step 6.", "neutral"),
        NewsItem(-10, "8-K", f"{short} draws on its revolving credit facility",
                 "A revolver draw at this stage is usually defensive: it takes cash onto the balance sheet "
                 "before a lender has the chance to restrict availability.", "bearish"),
        NewsItem(-3, "Octus", f"{short} first lien quoted {px - 1:.0f}/{px + 1:.0f}",
                 "Two-way but thin. Any size order moves it.", "neutral"),
        NewsItem(0, "Desk", "You are being shown size in this name",
                 f"A dealer is offering a block. Everything above is what you know; the rest is work you "
                 f"have not done yet.", "neutral"),
    ]
    if arch.key == "post_lme":
        items.insert(6, NewsItem(-48, "Octus", f"{short} completes exchange; excluded lenders retain counsel",
                                 "Participating lenders moved up; the rest were left behind a new senior "
                                 "tranche. Litigation has been threatened. On the historical record, roughly "
                                 "40% of companies that do this file within a year anyway.", "bearish"))
    if arch.key == "in_court":
        items.insert(8, NewsItem(-30, "Docket", f"{short} files voluntary Chapter 11 petitions",
                                 "First day motions include a DIP facility and a request to pay critical "
                                 "vendors. The DIP ranks ahead of everything in the pre-petition structure.",
                                 "bearish"))
    return items


OUT_OF_COURT = ("uptier", "dropdown", "nonprorata")


def _plan_flows(path, tranches, final, wf_end, group=None) -> list[tuple[str, str, float]]:
    if path == "recovers":
        return []
    if path in OUT_OF_COURT:
        # No plan and no new equity: an out-of-court transaction leaves each class holding
        # paper, some of it new and ranking ahead, some of it old and now behind. The divided
        # class's two halves sum to its aggregate recovery.
        flows = []
        for t in tranches:
            got = t.amount * final.get(t.id, 0.0) / 100
            if group and t.id == group.tranche_id:
                flows.append((t.name, "New priority debt, for the group",
                              round(t.amount * group.share * group.inside / 100, 1)))
                flows.append((t.name, "Old paper, left behind the new debt",
                              round(t.amount * (1 - group.share) * group.outside / 100, 1)))
            elif final[t.id] > 99:
                flows.append((t.name, "Unaffected, paid at par", round(got, 1)))
            else:
                flows.append((t.name, "Left in place, behind the new debt", round(got, 1)))
        return flows
    if path == "credit_bid":
        # A Section 363 sale, not a plan: the business is sold free and clear, the price goes
        # into the estate and is paid out by priority (Gatto ch. 16, p. 454). The bidding class
        # pays with its own claim, counted at face (§363(k)), so what it "receives" is the
        # company; everything ahead of it is paid in cash from the sale, and everything behind
        # it gets only what the price leaves after its bid.
        bidder = next(t for t in tranches if final[t.id] < 99)
        flows = []
        for t in tranches:
            got = round(t.amount * final.get(t.id, 0.0) / 100, 1)
            if t.id == bidder.id:
                flows.append((t.name, "The business, bought by credit bid", got))
            elif final[t.id] > 99:
                flows.append((t.name, "Repaid in cash from the sale proceeds", got))
            elif got > 0.5:
                flows.append((t.name, "Cash left over from the sale", got))
            else:
                flows.append((t.name, "Cancelled, no distribution", round(t.amount, 1)))
        return flows
    flows = []
    for t in tranches:
        got = t.amount * final.get(t.id, 0.0) / 100
        if got <= 0.5:
            flows.append((t.name, "Cancelled, no distribution", round(t.amount, 1)))
            continue
        if final[t.id] > 99:
            flows.append((t.name, "Reinstated or paid in cash", round(got, 1)))
        elif final[t.id] > 55:
            flows.append((t.name, "New first lien exit term loan", round(got * 0.55, 1)))
            flows.append((t.name, "New common equity", round(got * 0.45, 1)))
        else:
            flows.append((t.name, "New common equity", round(got * 0.88, 1)))
            flows.append((t.name, "Warrants", round(got * 0.12, 1)))
    return flows


# --------------------------------------------------------------------------- the universe
@lru_cache(maxsize=8)
def universe(seed: int = 20270111, n: int = 48) -> tuple[Situation, ...]:
    """`n` generated companies, with ids made unique."""
    out, seen = [], set()
    for i in range(n):
        s = generate(seed, i)
        if s.id in seen:
            s = generate(seed, i, cid=f"{s.id[:3]}{i % 10}")
        if s.id in seen:
            continue
        seen.add(s.id)
        out.append(s)
    return tuple(out)
