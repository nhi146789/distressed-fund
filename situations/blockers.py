"""The named liability management blockers, and the carve-outs negotiated into them.

Source: "A Guide to Liability Management Blockers in the U.S. Loan Market", *The Banking
Law Journal* 143:3 (March 2026), pp. 119-127 (`reference/text/lme-blockers-banking-law-
journal.txt`). Each blocker is listed there with its restrictions and its "common points of
negotiation": the carve-outs a borrower asks for. The restrictions and carve-outs below are
paraphrased from those lists, page cited; nothing here is quoted.

What a blocker *does* is decided in `credit.lme`: this module is the catalogue only, so the
data model can print a blocker without importing the engine.

A blocker closes one or more **routes**. A route is one way of doing a structure, and a
structure (`credit.lme.Structure`) is available if any of its routes is open:

    dropdown.unrestricted   assets moved to an unrestricted subsidiary (J.Crew, Envision)
    dropdown.nonguarantor   assets moved to a non-guarantor restricted subsidiary (Pluralsight)
    dropdown.release        a guarantor released by selling a minority stake (Chewy)
    uptier.subordination    priming debt under a separate agreement, existing debt subordinated (Serta)
    uptier.waterfall        priming inside the same agreement, by rewriting its waterfall (NYDJ)
    uptier.extend_exchange  an extended class exchanged, pro rata within it, into priming debt
                            (Better Health, Oregon Tool, Quest, 2025; quest-software-lme.txt pp. 10-11)
    exchange                a non-pro-rata buyback or exchange (Serta)
    double_dip              one advance, two claims (At Home)
    vote                    debt issued to the majority to carry a vote (Incora)

A carve-out either **lets a route through** (`lets_through`) or narrows the blocker in a way
that leaves this game's structures blocked (`lets_through=()`), and says which in `why`.
The source's own warning, p. 122: a blocker that is not itself a sacred right can be waived
by the Required Lenders, so it binds only a deal done with outsiders. `Blocker.sacred`
carries that.
"""
from __future__ import annotations

from dataclasses import dataclass, field

ROUTES = ("dropdown.unrestricted", "dropdown.nonguarantor", "dropdown.release",
          "uptier.subordination", "uptier.waterfall", "uptier.extend_exchange", "exchange",
          "double_dip", "vote")

ROUTE_LABEL = {
    "dropdown.unrestricted": "a drop-down to an unrestricted subsidiary",
    "dropdown.nonguarantor": "a drop-down to a non-guarantor restricted subsidiary",
    "dropdown.release": "a guarantor release by selling a minority stake",
    "uptier.subordination": "priming debt under a separate agreement",
    "uptier.waterfall": "priming inside the agreement by rewriting its waterfall",
    "uptier.extend_exchange": "an extend-and-exchange into priming debt",
    "exchange": "a non-pro-rata exchange",
    "double_dip": "a double dip or pari-plus financing",
    "vote": "debt issued to the majority to carry a vote",
}


@dataclass(frozen=True)
class CarveOut:
    key: str
    text: str                       # what the carve-out says, paraphrased
    lets_through: tuple[str, ...]   # routes it reopens; () narrows the blocker but reopens nothing
    why: str                        # how a deal slips through it, or why one does not
    contest: str = "medium"         # litigation risk of a deal that runs through it


@dataclass(frozen=True)
class BlockerKind:
    key: str
    name: str
    year: int
    family: str                     # "drop-down" | "uptier" | "non-pro-rata exchange" | "other" | "omni"
    restriction: str                # what it forbids, paraphrased
    blocks: tuple[str, ...]         # routes it closes
    page: int                       # page of the Banking Law Journal article
    carve_outs: dict[str, CarveOut] = field(default_factory=dict)


def _c(*xs: CarveOut) -> dict[str, CarveOut]:
    return {x.key: x for x in xs}


ALL_ROUTES = ROUTES

KINDS: dict[str, BlockerKind] = {k.key: k for k in [
    BlockerKind(
        "jcrew", "J.Crew blocker", 2016, "drop-down",
        "no unrestricted subsidiary may own or exclusively license Material Assets, and no "
        "subsidiary that does may be designated unrestricted",
        ("dropdown.unrestricted",), 123, _c(
            CarveOut("ip_only", "Material Assets means Material Intellectual Property only",
                     ("dropdown.unrestricted",),
                     "Only intellectual property is protected, so any other valuable asset (real "
                     "estate, a subsidiary's shares, receivables) can still go to an unrestricted "
                     "subsidiary.", "low"),
            CarveOut("transfers_only", "it restricts transfers of Material Assets, not ownership",
                     ("dropdown.unrestricted",),
                     "A subsidiary that already owns the asset can be designated unrestricted, or the "
                     "asset can be built inside one: neither is a transfer.", "medium"),
            CarveOut("arms_length", "arm's-length transactions that do not materially interfere "
                     "with the ordinary course of business are excepted",
                     ("dropdown.unrestricted",),
                     "A transfer papered as arm's length, a licence at a fair fee for example, is "
                     "outside the blocker; whether it really is arm's length is for a court.", "high"),
            CarveOut("financing_purpose_only", "it applies only to transfers made to raise debt "
                     "secured on the transferred asset",
                     ("dropdown.unrestricted",),
                     "Move the asset for a stated business reason and finance it later: the transfer "
                     "was not made to raise debt.", "high"),
        )),
    BlockerKind(
        "envision", "Envision blocker", 2022, "drop-down",
        "transfers and designations to unrestricted subsidiaries may use only a dedicated "
        "basket, which cannot be topped up from other baskets or rebuilt from returns",
        ("dropdown.unrestricted",), 123, _c(
            CarveOut("extra_baskets", "the general investment basket and the builder basket may "
                     "also be used", ("dropdown.unrestricted",),
                     "The other baskets are back in play, so the trapdoor's capacity reaches the "
                     "unrestricted subsidiary again.", "low"),
            CarveOut("investments_only", "it limits investments in unrestricted subsidiaries only",
                     ("dropdown.unrestricted",),
                     "A designation, or a transfer that is not an investment, goes around the "
                     "dedicated basket.", "medium"),
        )),
    BlockerKind(
        "pluralsight", "Pluralsight blocker", 2024, "drop-down",
        "no non-guarantor subsidiary, restricted or not, may own or exclusively license "
        "Material Assets",
        ("dropdown.nonguarantor",), 123, _c(
            CarveOut("ip_only", "Material Assets means Material Intellectual Property only",
                     ("dropdown.nonguarantor",),
                     "Assets other than intellectual property can still move to a non-guarantor.",
                     "low"),
            CarveOut("transfers_only", "it restricts transfers of Material Assets, not ownership",
                     ("dropdown.nonguarantor",),
                     "A non-guarantor that comes to own the asset other than by transfer is outside it.",
                     "medium"),
            CarveOut("arms_length", "arm's-length transactions in the ordinary course are excepted",
                     ("dropdown.nonguarantor",),
                     "A transfer papered as arm's length is outside the blocker.", "high"),
            CarveOut("transfer_pricing", "transfer pricing and cost-sharing arrangements are excepted",
                     ("dropdown.nonguarantor",),
                     "An intellectual-property cost-sharing arrangement can move the economic "
                     "ownership of the asset to a non-guarantor.", "medium"),
            CarveOut("tax_planning", "tax planning transactions are excepted",
                     ("dropdown.nonguarantor",),
                     "An asset moved for a tax reason is outside the blocker, and a tax reason can "
                     "usually be found.", "medium"),
            CarveOut("financing_purpose_only", "it applies only to transfers made to raise debt "
                     "secured on the transferred asset", ("dropdown.nonguarantor",),
                     "Move first for another reason, finance later.", "high"),
        )),
    BlockerKind(
        "nydj", "NYDJ blocker", 2018, "uptier",
        "changes to the payment waterfall and the pro rata sharing provisions need every lender",
        ("uptier.waterfall",), 124, _c(
            CarveOut("excluded_provisions", "some provisions of the waterfall and pro rata "
                     "sharing are excluded from the protection", ("uptier.waterfall",),
                     "The excluded provisions are the ones a first-out tranche is built from, so a "
                     "majority can still rewrite the order of payment.", "medium"),
            CarveOut("affected_classes", "only the affected classes, not every lender, must consent",
                     (), "Narrower, but the lenders left behind are an affected class, so they still "
                     "have to agree.", "low"),
        )),
    BlockerKind(
        "serta_uptier", "Serta uptier blocker", 2020, "uptier",
        "subordinating the liens or the payment obligations, or an adverse change to pro rata "
        "sharing or the waterfall, or anything with the same effect, needs every lender",
        ("uptier.subordination", "uptier.waterfall", "uptier.extend_exchange"), 124, _c(
            CarveOut("affected_only", "only the affected lenders must consent", (),
                     "Narrower, but a lender being primed is affected, so the holdouts still have "
                     "a veto.", "low"),
            CarveOut("borrowed_money_only", "it applies only to debt for borrowed money", (),
                     "Priming debt is debt for borrowed money, so an uptier is still caught.", "low"),
            CarveOut("new_money_only", "it applies only to new money", ("uptier.subordination", "uptier.extend_exchange"),
                     "A roll-up that exchanges existing loans into priming debt raises no new money, "
                     "so the majority can prime the holdouts with their own exchanged paper.", "high"),
            CarveOut("substantially_all", "it applies only to subordination of all or substantially "
                     "all of the collateral", ("uptier.subordination", "uptier.extend_exchange"),
                     "Priming on part of the collateral, the most valuable part, needs only a majority.",
                     "medium"),
            CarveOut("dip_excluded", "DIP financings and use of cash collateral in a bankruptcy are "
                     "excluded", (),
                     "Matters only inside Chapter 11; an out-of-court uptier is still caught.", "low"),
            CarveOut("otherwise_permitted", "debt otherwise permitted by the agreement or the "
                     "intercreditor agreement is excluded", ("uptier.subordination", "uptier.extend_exchange"),
                     "The incremental capacity is debt the agreement already permits, so it can be "
                     "designated senior without asking the holdouts.", "medium"),
            CarveOut("pro_rata_offer", "subordination is allowed if every affected lender was "
                     "offered a pro rata share on the same terms", (),
                     "A priming deal is allowed only if offered to everyone, which is no longer a "
                     "non-pro-rata uptier: nobody is left behind.", "low"),
        )),
    BlockerKind(
        "serta_exchange", "Serta non-pro-rata exchange blocker", 2020, "non-pro-rata exchange",
        "buybacks by the borrower or its affiliates must be offered to every lender pro rata for "
        "cash, and the pro rata and assignment provisions need affected lenders to change",
        ("exchange",), 125, _c(
            CarveOut("private_offers_capped", "privately negotiated non-pro-rata purchases are "
                     "allowed up to a cap", ("exchange",),
                     "A selected group can still be bought out ahead of the rest, up to the cap.",
                     "low"),
            CarveOut("private_offers_unlimited", "privately negotiated non-pro-rata purchases are "
                     "allowed without limit", ("exchange",),
                     "The blocker states the pro rata rule and then takes it back.", "low"),
        )),
    BlockerKind(
        "chewy", "Chewy blocker", 2018, "other",
        "a guarantor is not released merely because it stops being wholly owned, and a transfer "
        "that makes it so counts as an investment at fair market value",
        ("dropdown.release",), 125, _c(
            CarveOut("primary_purpose", "transactions whose primary purpose is not the release are "
                     "excepted", ("dropdown.release",),
                     "Give the minority sale another stated purpose and the release follows.", "high"),
            CarveOut("bona_fide", "transactions for a bona fide business purpose are excepted",
                     ("dropdown.release",),
                     "A business purpose is easy to state and hard to disprove.", "high"),
            CarveOut("third_party", "transactions with non-affiliated third parties are excepted", (),
                     "A genuine sale to an outsider is a disposition, not a strip; the Chewy move "
                     "went to an affiliate, which is still caught.", "low"),
            CarveOut("deemed_investment", "any deemed investment in the resulting non-wholly owned "
                     "subsidiary is permitted", (),
                     "Removes the investment charge but not the rule that the guarantee survives.",
                     "low"),
        )),
    BlockerKind(
        "incora", "Incora blocker", 2022, "other",
        "incremental debt incurred to influence a vote carries no vote, and undrawn commitments "
        "vote only once drawn",
        ("vote",), 126, _c(
            CarveOut("draw_conditions", "commitments vote as soon as the conditions to draw are "
                     "met", (),
                     "Undrawn commitments vote earlier, but debt issued to sway a vote still "
                     "carries none.", "low"),
        )),
    BlockerKind(
        "at_home", "At Home blocker", 2023, "other",
        "non-guarantors may not hold liens on, or debt of, the borrower group; unrestricted "
        "subsidiaries may not be co-obligors; and pari passu secured debt may take no extra "
        "collateral or guarantees",
        ("double_dip",), 126, _c(
            CarveOut("unrestricted_only", "it applies only to unrestricted subsidiaries, and "
                     "intercompany debt owed to a non-guarantor restricted subsidiary is allowed "
                     "if unsecured or subordinated", (),
                     "The intercompany claim it allows is unsecured or subordinated, so it cannot "
                     "be the pari passu second claim a double dip needs.", "low"),
            CarveOut("unsub_credit_support", "unrestricted subsidiaries may guarantee specified "
                     "permitted debt of the borrower group", ("double_dip",),
                     "New debt can take guarantees the existing lenders do not have, which is the "
                     "pari-plus.", "medium"),
        )),
    BlockerKind(
        "omni", "Omni-blocker", 2025, "omni",
        "any liability management transaction, defined by its outcome (existing debt replaced "
        "by senior debt through structural or lien subordination, removal of collateral, or "
        "changed payment rights or maturity), is prohibited",
        ROUTES, 127, _c(
            CarveOut("pro_rata_offers", "transactions offered to every lender pro rata are excepted",
                     (), "Every structure here works by leaving someone out, so each is still "
                     "caught.", "low"),
            CarveOut("priming_only", "the defined term covers only priming debt transactions",
                     ("double_dip", "dropdown.release", "vote"),
                     "A double dip dilutes without priming, and a guarantor release strips "
                     "collateral without new debt; neither is a priming transaction.", "high"),
            CarveOut("bona_fide", "transactions with a bona fide business rationale are excepted",
                     ROUTES,
                     "Untested in court, and every sponsor will say its transaction had a business "
                     "rationale.", "high"),
        )),
]}


# These say "needs every (affected) lender" in their own terms, so they cannot be anything
# but sacred rights; the others are covenants a majority can waive unless the document lists
# them among the sacred rights.
SACRED_BY_NATURE = ("nydj", "serta_uptier", "serta_exchange")


@dataclass(frozen=True)
class Blocker:
    """One named blocker as written into a particular document."""
    kind: str                                  # a key of KINDS
    carve_outs: tuple[str, ...] = ()           # keys of that kind's carve-outs present
    sacred: bool = True                        # can only every (affected) lender waive it?

    def __post_init__(self):
        k = KINDS[self.kind]                   # KeyError on an unknown blocker
        if not self.sacred and self.kind in SACRED_BY_NATURE:
            raise ValueError(f"the {k.name} is itself a sacred right")
        bad = [c for c in self.carve_outs if c not in k.carve_outs]
        if bad:
            raise ValueError(f"{k.name} has no carve-out {bad}")

    @property
    def spec(self) -> BlockerKind:
        return KINDS[self.kind]

    def leaks(self, route: str) -> CarveOut | None:
        """The first carve-out present that lets `route` through, if any."""
        for c in self.carve_outs:
            co = self.spec.carve_outs[c]
            if route in co.lets_through:
                return co
        return None

    @property
    def line(self) -> str:
        """The blocker as the document page prints it."""
        k = self.spec
        out = f"{k.name} ({k.year}): {k.restriction}."
        if self.carve_outs:
            out += " Carve-outs: " + "; ".join(k.carve_outs[c].text for c in self.carve_outs) + "."
        if not self.sacred:
            out += (" Not a sacred right: the Required Lenders can waive it.")
        return out


# Every name a blocker is known by, so a display line cannot claim one the engine ignores.
NAMED = ("J.Crew", "Envision", "Pluralsight", "NYDJ", "Serta", "Chewy", "Incora", "At Home",
         "Omni")
