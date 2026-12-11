"""The data model for a case.

A Situation is one company at one moment in time, with everything a credit analyst
would have in front of them: the story, the industry, three years of statements,
the capital structure, the credit agreement terms, and a news tape.

The statements are built from a small set of drivers so every line reconciles by
construction. You give revenue, margins, a few balance-sheet drivers; the module
derives the income statement, cash flow and balance sheet from them. The tests
check the identities hold.

The `hidden` block is the answer key: how this situation actually resolves. The
player never sees it until they close the case.
"""
from __future__ import annotations

from dataclasses import dataclass, field
from typing import Literal

from situations.blockers import Blocker

Rank = Literal[1, 2, 3, 4, 5, 6]

SENIORITY = {
    1: "ABL revolver",
    2: "First lien term loan",
    3: "First lien notes",
    4: "Second lien",
    5: "Senior unsecured",
    6: "Subordinated",
}


# --------------------------------------------------------------------------- statements
@dataclass
class YearInput:
    """The drivers for one fiscal year. Everything else is derived."""
    label: str                  # "FY23", "LTM"
    revenue: float              # $M
    gross_margin: float         # % of revenue
    sga_pct: float              # % of revenue
    da: float                   # depreciation and amortization, $M
    interest: float             # cash + PIK interest expense, $M
    tax_rate: float
    capex: float
    delta_nwc: float            # increase in net working capital (a use of cash)
    # Items management adds back. Each is (label, amount, legitimacy) where
    # legitimacy runs 0 (pure fiction) to 1 (genuinely non-recurring).
    addbacks: list[tuple[str, float, float]] = field(default_factory=list)
    # Balance sheet
    cash: float = 0.0
    receivables: float = 0.0
    inventory: float = 0.0
    payables: float = 0.0
    ppe: float = 0.0
    intangibles: float = 0.0
    rent: float = 0.0           # annual operating lease rent, for the 8x test
    lease_liability: float = 0.0  # reported operating lease liability
    factoring: float = 0.0      # receivables sold under a factoring programme


@dataclass
class YearFigures:
    """A fully derived set of statements for one year."""
    label: str
    revenue: float
    cogs: float
    gross_profit: float
    sga: float
    da: float
    ebitda: float               # as reported, before add-backs
    ebit: float
    interest: float
    pretax: float
    tax: float
    net_income: float
    adjusted_ebitda: float      # management's number, every add-back allowed
    honest_ebitda: float        # add-backs weighted by how legitimate they are
    addbacks: list[tuple[str, float, float]]
    capex: float
    delta_nwc: float
    cfo: float
    fcf: float
    cash: float
    receivables: float
    inventory: float
    payables: float
    ppe: float
    intangibles: float
    nwc: float
    rent: float
    lease_liability: float
    factoring: float

    @property
    def total_addbacks(self) -> float:
        return sum(a[1] for a in self.addbacks)


def build_year(y: YearInput) -> YearFigures:
    cogs = y.revenue * (1 - y.gross_margin)
    gross = y.revenue - cogs
    sga = y.revenue * y.sga_pct
    ebitda = gross - sga
    ebit = ebitda - y.da
    pretax = ebit - y.interest
    tax = max(0.0, pretax) * y.tax_rate
    ni = pretax - tax
    adj = ebitda + sum(a[1] for a in y.addbacks)
    honest = ebitda + sum(a[1] * a[2] for a in y.addbacks)
    cfo = ni + y.da - y.delta_nwc
    nwc = y.receivables + y.inventory - y.payables
    return YearFigures(
        label=y.label, revenue=y.revenue, cogs=cogs, gross_profit=gross, sga=sga, da=y.da,
        ebitda=ebitda, ebit=ebit, interest=y.interest, pretax=pretax, tax=tax, net_income=ni,
        adjusted_ebitda=adj, honest_ebitda=honest, addbacks=list(y.addbacks), capex=y.capex,
        delta_nwc=y.delta_nwc, cfo=cfo, fcf=cfo - y.capex, cash=y.cash, receivables=y.receivables,
        inventory=y.inventory, payables=y.payables, ppe=y.ppe, intangibles=y.intangibles, nwc=nwc,
        rent=y.rent, lease_liability=y.lease_liability, factoring=y.factoring)


# --------------------------------------------------------------------------- capital structure
@dataclass
class Tranche:
    id: str
    name: str
    rank: Rank
    amount: float               # $M outstanding
    coupon: str                 # "S+450" or "8.75%"
    cash_coupon: float          # all-in rate as a decimal, for carry
    maturity: str               # "Jun 2027"
    months_to_maturity: int
    secured: bool
    bid: float                  # price, % of par (equity in $/share)
    ask: float
    borrowable: bool = True     # can it be shorted
    note: str = ""              # one line of colour: who holds it, how it trades

    @property
    def mid(self) -> float:
        return (self.bid + self.ask) / 2

    @property
    def seniority_label(self) -> str:
        return SENIORITY[self.rank]


@dataclass
class Equity:
    shares: float               # millions
    bid: float                  # $ per share
    ask: float
    note: str = ""

    @property
    def mid(self) -> float:
        return (self.bid + self.ask) / 2


# --------------------------------------------------------------------------- documents
@dataclass
class DocTerms:
    """The credit agreement provisions that decide what can be done to you.

    These are the Step 6 flags. Together they determine which liability management
    exercises are available to the sponsor, and how a court is likely to rule.
    """
    maintenance_covenant: str | None      # e.g. "Net leverage <= 6.00x, tested quarterly" or None for cov-lite
    covenant_headroom: float | None       # share of cushion left, None if cov-lite
    repurchase_language: str              # "open_market" | "any_purchase" | "dutch_auction_only"
    repurchase_quote: str                 # the actual words
    subordination_sacred: bool            # does lien/payment subordination need every affected lender?
    sacred_rights_quote: str
    required_lenders: float               # share needed to amend, e.g. 0.501
    trapdoor: bool                        # can non-loan-party subs on-invest into unrestricted subs?
    unrestricted_basket: float            # $M of investment capacity into unrestricted subsidiaries
    incremental_capacity: float           # $M of new debt that can be designated senior
    guarantor_release: str                # "ceases_to_be_wholly_owned" | "ceases_to_be_subsidiary"
    intercompany_debt_capped: bool        # blocks double-dip / pari-plus
    blockers: list[str]                   # named protections present
    forum: str                            # "Fifth Circuit" | "New York" | "Delaware"
    notes: list[str] = field(default_factory=list)
    # Can the Required Lenders direct the agent to credit bid the Obligations in a sale under
    # Section 363? Without it a credit bid needs every lender, and a loan-to-own sale is off the
    # table. Bankruptcy Code §363(k) gives a secured creditor the right to bid its claim at face
    # (Gatto ch. 16, p. 455; Moyer p. 343); the document decides who may exercise it.
    credit_bid_authority: bool = True
    # The named LME blockers, with the carve-outs negotiated into each (`situations.blockers`).
    # `credit.lme` reads these, never the display lines: each one's line is put into
    # `blockers` here, so the page cannot show a blocker the engine does not apply.
    lme_blockers: list[Blocker] = field(default_factory=list)
    # Does the pro rata sharing provision bind only lenders of the same class, so that loans
    # whose maturity has been extended are a class of their own? That is what an
    # extend-and-exchange needs (`reference/text/quest-software-lme.txt` [p. 10], [p. 11]):
    # the source calls it the usual drafting; False here means sharing reaches every lender
    # of the facility whatever its maturity, which shuts the route.
    sharing_by_class: bool = False

    def __post_init__(self):
        kinds = [b.kind for b in self.lme_blockers]
        if len(set(kinds)) != len(kinds):
            raise ValueError(f"a blocker is named twice: {kinds}")
        if "serta_uptier" in kinds and not self.subordination_sacred:
            raise ValueError("a Serta uptier blocker makes subordination a sacred right")
        lines = [b.line for b in self.lme_blockers if b.line not in self.blockers]
        if lines:
            self.blockers = lines + [x for x in self.blockers if x != "None of substance"]


# --------------------------------------------------------------------------- context
@dataclass
class NewsItem:
    day: int                    # days from the case start; negative is history
    source: str                 # "8-K", "Bloomberg", "Octus", "Docket"
    headline: str
    body: str
    impact: str = "neutral"     # "bullish" | "bearish" | "neutral"
    signal: bool = True         # True = real information, False = noise


@dataclass
class Comp:
    """A comparable company, with the pieces its multiple is built from.

    `ev_ebitda` came first and everything already depends on it, so the components are
    **back-solved from it** rather than the other way round: enterprise value is the
    multiple times the comp's EBITDA, and net debt and market capitalisation split that
    EV at a chosen leverage. The arithmetic therefore closes exactly — a player who
    computes `(market_cap + net_debt) / ebitda` gets the stated multiple to a rounding
    step — and not one of the fifty-four cases revalues by a cent.

    The point of carrying them is that a multiple handed over is a fact to accept, while
    a multiple built is a calculation that can go wrong in the place it usually does:
    enterprise value. The leader comp is deliberately the one with **net cash**, so
    `EV = market cap + net debt` with a negative net debt is the first thing the set
    tests. Getting that backwards inflates its EV and drags the top of the field up,
    which is exactly the mistake the note is warning about.
    """
    name: str
    ev_ebitda: float
    note: str = ""
    # the components, all $M
    market_cap: float = 0.0
    net_debt: float = 0.0          # negative where the company has net cash
    ebitda: float = 0.0
    revenue: float = 0.0
    growth: float = 0.0            # revenue growth, as a decimal

    @property
    def ev(self) -> float:
        return self.market_cap + self.net_debt

    @property
    def margin(self) -> float:
        return self.ebitda / self.revenue if self.revenue else 0.0

    @property
    def leverage(self) -> float:
        return self.net_debt / self.ebitda if self.ebitda else 0.0

    @property
    def derived_multiple(self) -> float:
        """What the components say the multiple is. Should equal `ev_ebitda`."""
        return self.ev / self.ebitda if self.ebitda else 0.0

    @property
    def has_components(self) -> bool:
        return self.ebitda > 0


@dataclass
class Hidden:
    """The answer key."""
    path: str                   # "uptier" | "dropdown" | "prepack" | "freefall" | "double_dip" | "recovers" | "nonprorata" | "credit_bid"
    path_label: str
    narrative: str              # what happens, told as a story
    weeks_to_resolution: int
    ev_at_resolution: float     # enterprise value used in the waterfall, $M
    admin_costs: float          # $M off the top
    dip_new_money: float        # $M ranking ahead
    # Final price per tranche id, % of par. Equity is $/share.
    final_prices: dict[str, float]
    equity_final: float
    fulcrum_id: str             # which tranche is the fulcrum at resolution
    lesson: str                 # what this case was teaching
    participated_bonus: dict[str, float] = field(default_factory=dict)  # price if you joined the group
    excluded_penalty: dict[str, float] = field(default_factory=dict)    # price if you were left out
    # The plan of reorganisation, as a set of flows: (old claim, new security, $M of value).
    # This is what a disclosure statement actually shows, and it is the thing a recovery
    # percentage hides: which NEW paper you end up holding.
    plan_flows: list[tuple[str, str, float]] = field(default_factory=list)


@dataclass
class Situation:
    id: str
    name: str
    sector: str
    stage: str                  # "Early stress" | "Deteriorating" | ...
    as_of: str                  # "March 2027"
    difficulty: int             # 1..5
    one_liner: str
    # Step 1
    why_capital: str
    sources_uses: list[tuple[str, float, float]]   # (label, source $M, use $M)
    # Step 2
    industry: str
    business: str
    management: str
    risk_flags: dict[str, int]  # Gatto's eight business risks, scored 1 (low) to 5 (high)
    situation: str              # what is happening right now
    # Step 3
    years: list[YearFigures]
    # Step 5
    comps: list[Comp]
    asset_values: list[tuple[str, float, float]]   # (asset, low $M, high $M) for liquidation
    # Capital structure
    tranches: list[Tranche]
    equity: Equity
    abl_drawn: float
    abl_commitment: float
    trade_claims: float
    # Step 6
    docs: DocTerms
    # Context
    news: list[NewsItem]
    hidden: Hidden
    teaches: list[str]

    # ---- convenience
    def tranche(self, tid: str) -> Tranche:
        return next(t for t in self.tranches if t.id == tid)

    @property
    def ltm(self) -> YearFigures:
        return self.years[-1]

    @property
    def total_debt(self) -> float:
        return sum(t.amount for t in self.tranches)

    @property
    def secured_debt(self) -> float:
        return sum(t.amount for t in self.tranches if t.secured)

    def leverage(self, ebitda: float | None = None) -> float:
        e = ebitda if ebitda is not None else self.ltm.adjusted_ebitda
        return (self.total_debt - self.ltm.cash) / e if e > 0 else 99.0

    def leverage_through(self, rank: Rank, ebitda: float | None = None) -> float:
        e = ebitda if ebitda is not None else self.ltm.adjusted_ebitda
        d = sum(t.amount for t in self.tranches if t.rank <= rank)
        return (d - self.ltm.cash) / e if e > 0 else 99.0

    def coverage(self, ebitda: float | None = None) -> float:
        e = ebitda if ebitda is not None else self.ltm.adjusted_ebitda
        return e / self.ltm.interest if self.ltm.interest > 0 else 99.0

    @property
    def liquidity(self) -> float:
        return self.ltm.cash + max(0.0, self.abl_commitment - self.abl_drawn)
