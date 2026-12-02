"""The written write-ups for a generated company: industry, business and management.

`procedural.py` decides what a company *is*; this module says it in words. Two rules:

**Every number is the company's own.** Revenue paths, margins, working-capital days,
segment figures and covenant terms are read from the statements, the segment note and the
credit agreement the generator built, so the prose cannot contradict the 10-K. A figure
that is a fact about the company and nothing else (the largest customer's share, how much
of the cost base is fixed) comes from the generator's main stream, as it always has.

**Variety comes from a stream of its own.** Each company has a second random stream,
seeded from (seed, index) like the first, used only for choosing between phrasings. The
main stream is drawn exactly as before, so adding or rewording a variant here never moves
a price, a recovery or a resolution.

Nothing here reads the `hidden` block: the write-ups are shown before COMMIT.
"""
from __future__ import annotations

# --------------------------------------------------------------------------- sector banks
# For each sector: how the industry earns money, what leads it, and what a lender is
# actually secured on when it goes wrong. Two phrasings of the first, so two names in one
# sector do not open identically.
SECTOR_HOW = {
    "Specialty retail": [
        "Specialty retailers buy finished goods, mark them up and sell them through a fleet of leased "
        "stores and a website. The gross margin pays for the stores; everything that matters happens "
        "below it, in rent, wages and the markdowns needed to clear what did not sell at full price.",
        "A specialty chain is a portfolio of leases with a merchandising operation attached. Each store "
        "has to earn its rent and staff out of its own gross profit, and the chain earns money only on "
        "the stores that do, which is why a store count can fall while the business improves.",
    ],
    "Healthcare services": [
        "Healthcare services companies are paid per procedure or per visit, mostly by insurers and "
        "government programmes that set the price. The provider controls volume and cost, not rate, so "
        "margin is decided by clinician productivity and by the mix of payers behind each patient.",
        "A services provider in healthcare sells clinician time at prices someone else sets. Commercial "
        "insurers pay most, government programmes least, and a shift of a few points in the payer mix "
        "moves margin more than any cost programme can.",
    ],
    "Enterprise software": [
        "Enterprise software companies sell subscriptions that renew each year, so most of next year's "
        "revenue is already contracted. The cost is almost all people, much of it spent on products that "
        "will not earn anything for two or three years.",
        "A software business earns its revenue up front in the sales effort and keeps it through renewals. "
        "Once a customer is live, serving them costs little, which is why gross margins are high and why "
        "the real question is how much it costs to win and keep each dollar of recurring revenue.",
    ],
    "Commodity chemicals": [
        "Commodity chemical producers turn a feedstock, usually natural gas or a refinery by-product, into "
        "an intermediate that other manufacturers buy on specification. Nobody pays for a brand: the "
        "lowest-cost plant sets the price and everyone else earns the spread they are dealt.",
        "A commodity chemicals business sells a molecule that is identical whoever makes it. Price is set "
        "by the marginal plant in the industry, so profit is the spread between product and feedstock "
        "multiplied by how full the plants run.",
    ],
    "Trucking and logistics": [
        "Trucking companies sell capacity by the mile. Revenue is loaded miles times rate; the costs are "
        "drivers, fuel and a fleet that depreciates whether or not it is moving, which makes the business "
        "far more sensitive to utilisation than its revenue line suggests.",
        "A carrier earns a rate per loaded mile and pays for every empty one. Contract rates reset once a "
        "year, spot rates every day, and the share of the fleet exposed to spot decides how quickly a "
        "freight downturn reaches the income statement.",
    ],
    "Oil and gas production": [
        "Exploration and production companies own the right to extract hydrocarbons from a defined area and "
        "sell what they produce at the market price. A well produces most in its first year and declines "
        "after, so standing still requires drilling new wells every year.",
        "A producer is a depleting asset with a drilling programme attached. Production from existing wells "
        "falls every month, the market sets the price, and the business is only as good as the reserves it "
        "can replace at a cost below what it sells them for.",
    ],
    "Building products": [
        "Building products manufacturers make the materials that go into houses and commercial buildings, "
        "and sell most of them through distributors and big-box retailers. Demand follows construction "
        "activity with a lag, and input costs follow commodity prices with almost none.",
        "A building products company sits between commodity inputs and a construction cycle it does not "
        "control. When starts fall, volume goes first and price follows, and the question is always "
        "whether the price increases of the good years survive the bad one.",
    ],
    "Consumer packaged goods": [
        "Packaged goods companies make branded products for supermarket shelves. The brand earns a price "
        "premium over private label, and the cost of defending it is trade spend: payments to retailers "
        "for shelf space, promotion and placement that rarely come back out once they are in.",
        "A consumer brands business sells through a handful of very large retailers who control the shelf. "
        "Volume is steady; what moves is the price premium over the retailer's own label, and the share "
        "of gross sales handed back to those retailers as trade spend.",
    ],
    "Business services": [
        "Business services companies sell people's time on contracts: outsourced operations, field work or "
        "specialist support. Revenue is visible because it is contracted; margin depends on keeping staff "
        "utilised and on passing wage inflation through at renewal.",
        "A services business is a set of contracts and the people who deliver them. The contracts give "
        "visibility and the people are most of the cost, so the economics come down to renewal rates, "
        "utilisation and whether price increases keep pace with wages.",
    ],
    "Leisure and lodging": [
        "Lodging and leisure companies sell rooms and experiences by the night. Revenue per available room "
        "is occupancy times rate, and almost every cost, from staff to property tax, is there whether the "
        "room is full or empty, which makes earnings swing far more than revenue.",
        "A hotel and leisure business is a fixed cost base looking for occupancy. Rate and occupancy move "
        "with travel demand and the wider economy, and because the costs do not move with them, a small "
        "change in revenue per room is a large change in EBITDA.",
    ],
}

SECTOR_WATCH = {
    "Specialty retail": "The numbers that lead this industry are comparable-store sales, traffic against ticket, "
                        "inventory per store against sales per store, and the markdown rate. Inventory growing "
                        "faster than sales is the earliest warning a retailer gives.",
    "Healthcare services": "What leads this industry is reimbursement: annual rate updates from government "
                           "programmes, contract renegotiations with the large commercial payers, and denial "
                           "rates on submitted claims. On the cost side, clinician wage inflation and agency "
                           "staffing usage.",
    "Enterprise software": "The leading figures are annual recurring revenue, net revenue retention, gross "
                           "churn and the cost of acquiring a new customer. Bookings tell you about next year; "
                           "reported revenue tells you about last year.",
    "Commodity chemicals": "The industry is led by the product-to-feedstock spread, industry operating rates "
                           "and announced capacity additions. Spreads mean-revert, but the timing depends on "
                           "who closes a plant first, and nobody wants to be first.",
    "Trucking and logistics": "The industry is led by spot rates against contract rates, tender rejection "
                              "rates, the number of trucks entering and leaving the market, and diesel. When "
                              "spot trades below contract, contract rates follow at the next bid season.",
    "Oil and gas production": "What leads this business is the strip price, the hedge book, the decline rate "
                              "of the existing wells and the cost to drill and complete a new one. The reserve "
                              "report is the document that sets how much the banks will lend.",
    "Building products": "The industry is led by housing starts, existing home sales, remodelling spend and the "
                         "inventory held by distributors. Distributors destock before end demand falls, so "
                         "volume drops first and fastest at the manufacturer.",
    "Consumer packaged goods": "The figures that lead this industry are scanner data on volume and price, "
                               "private-label share, trade spend as a share of gross sales, and the input "
                               "costs behind each product: packaging, grains, oils and freight.",
    "Business services": "The leading numbers are contract renewal rates, the pipeline of rebids, "
                         "utilisation, staff turnover and wage inflation. A lost rebid shows up in revenue "
                         "a year after the decision was made.",
    "Leisure and lodging": "The industry is led by revenue per available room, forward bookings, group and "
                           "corporate travel demand, and new supply in each market. Forward bookings are the "
                           "only figure that tells you about next quarter.",
}

SECTOR_DEFAULT = {
    "Specialty retail": "When a retailer fails, lenders recover on inventory, receivables and the brand, "
                        "and the leases become a liability to be rejected. Asset-based lenders sit first "
                        "because inventory turns into cash in a liquidation; term lenders hold what is left.",
    "Healthcare services": "When a provider fails, the value is in the licences, the payer contracts and the "
                           "sites, all of which need clinicians to stay. A healthcare estate is worth far "
                           "more operating than liquidated, which tends to push these cases towards a sale.",
    "Enterprise software": "When a software company fails, almost nothing is tangible. The value is the "
                           "recurring revenue base, and it holds only as long as customers renew, so recovery "
                           "depends on keeping the business running through the process.",
    "Commodity chemicals": "When a chemicals producer fails, lenders recover on the plants, the land and "
                           "the permits. A plant that would take years to permit and build again has value "
                           "even at the bottom of a cycle, which supports secured recoveries.",
    "Trucking and logistics": "When a carrier fails, the fleet is sold at auction and the terminals are sold "
                              "or re-let. Used truck prices fall in exactly the downturns that cause the "
                              "failures, so collateral values are lowest when they are needed.",
    "Oil and gas production": "When a producer fails, the reserves are the collateral, valued at the strip on "
                              "the day. Proved developed producing reserves support secured debt; undeveloped "
                              "acreage is an option on prices that lenders rarely get paid for.",
    "Building products": "When a building products company fails, lenders recover on the plants, the "
                         "distribution network and working capital. The plants have value to a competitor, "
                         "which makes a sale a realistic outcome even in a downturn.",
    "Consumer packaged goods": "When a packaged goods company fails, the brands carry the value. A brand can "
                               "be sold apart from the plants and keeps its worth if it stays on the shelf, "
                               "which makes a sale or a carve-out the usual route.",
    "Business services": "When a services company fails, the contracts are the value, and many of them can be "
                         "terminated on a change of control or a filing. Recovery depends on keeping "
                         "customers and the staff who serve them through the process.",
    "Leisure and lodging": "When a lodging company fails, the owned properties carry the value, measured per "
                           "room against recent sales in the same market. Management contracts and franchise "
                           "fees are worth something, but only while the properties stay flagged.",
}

# How the business is run day to day, as an analyst would describe it in Step 2.
SECTOR_MODEL = {
    "Specialty retail": "Inventory is bought months before the season it sells in, so a wrong call on "
                        "product shows up first as excess stock and only later as markdowns.",
    "Healthcare services": "Most revenue is billed after the service and collected weeks later, so the "
                           "quality of the billing function shows in receivables before it shows in revenue.",
    "Enterprise software": "Customers sign annual or multi-year contracts and are invoiced in advance, which "
                           "gives the business deferred revenue and makes its working capital a source of cash.",
    "Commodity chemicals": "Plants run continuously and are cheapest at full rates, so producers keep running "
                           "into a weak market and the industry clears through price rather than volume.",
    "Trucking and logistics": "The fleet is replaced on a cycle of roughly five to seven years, and deferring "
                              "replacement saves cash today at the cost of fuel, repairs and drivers later.",
    "Oil and gas production": "Production is sold at market prices less a differential to the benchmark, and "
                              "part of next year's output is usually hedged; the hedge book is in the 10-K.",
    "Building products": "Price increases are announced to distributors ahead of each season, and whether "
                         "they hold is decided by competitors' announcements rather than by demand.",
    "Consumer packaged goods": "Products are made in owned plants and by co-packers, then sold to retailers "
                               "who expect promotional funding each year as a condition of the shelf.",
    "Business services": "Contracts run for several years and are rebid at the end, so revenue is visible "
                         "but each renewal is a chance to lose the account or reprice it.",
    "Leisure and lodging": "Rooms are sold through direct channels, online travel agents and group sales, "
                           "and the agents' commission is the biggest cost that varies with occupancy.",
}

# --------------------------------------------------------------------------- archetype banks
HISTORY = {
    "cyclical_trough": [
        "The capital structure was put in place near the top of the last cycle, at leverage that looked "
        "conservative on peak earnings. Management has not issued equity and has not cut maintenance "
        "spending, which is a bet that the cycle turns before the maturities arrive.",
        "The team spent the upcycle on capacity and a modest acquisition, financed with debt sized on "
        "peak earnings. They have since stopped growth spending and are running the plants for cash.",
    ],
    "secular_decline": [
        "For several years the company has bought revenue to offset decline, through small acquisitions "
        "at multiples above where the business itself trades. Each one was presented as transformational, "
        "and the organic decline has continued underneath.",
        "Management has returned cash to the sponsor while the core shrank, and has spent the rest on "
        "cost programmes that recur every year under a new name.",
    ],
    "levered_misfire": [
        "The buyout plan assumed growth and margin expansion that has not arrived. Leverage was set on "
        "the plan's earnings, not the actual ones, and the gap has been bridged so far with add-backs "
        "rather than with cash.",
        "The sponsor paid a full price and financed it on the plan's numbers. The first two years "
        "missed, and the response has been a cost programme and a round of senior hires below the "
        "chief executive.",
    ],
    "liquidity_wall": [
        "The business has been run sensibly; the problem is the calendar. Management deferred the "
        "refinancing while markets were open in the hope of better terms, and the window is now narrower "
        "than the maturity profile needs.",
        "Capital allocation has been unremarkable: maintenance spending kept up, no large acquisitions, no "
        "dividends. The difficulty is a maturity that arrives before the market will refinance it.",
    ],
    "covenant_breach": [
        "Management has spent the last year managing the reported numbers rather than the business: new "
        "add-backs, a sale-leaseback and a slowdown in payables to protect the quarter-end figures.",
        "The company has met every target it gave lenders so far, each time with less room, and has said "
        "it will approach them only if it needs to. The lenders expect to be asked.",
    ],
    "post_lme": [
        "Management and the sponsor ran a liability management exercise that bought time and new money "
        "at the cost of the excluded lenders. The operating plan behind it assumed a recovery that has "
        "not come through.",
        "The last two years were spent on the capital structure rather than the business: an exchange, "
        "new priority debt and a litigation reserve. The operations were left to run themselves.",
    ],
    "in_court": [
        "The company filed after a missed interest payment and a failed sale process. Management stayed, "
        "which is usual, and their business plan is the basis of the debtor's valuation, which is why "
        "creditors are questioning it.",
        "The filing followed a run on trade credit: suppliers moved to cash in advance and liquidity went "
        "within a quarter. The same team is running the case and has produced a plan that creditors call "
        "too conservative.",
    ],
}

BOARD = {
    "Early stress": "The board has not formed a special committee yet. Watch for one: it is usually the "
                    "first formal sign that a transaction with lenders is being prepared.",
    "Deteriorating": "The board has added an independent director with restructuring experience, and the "
                     "company has retained an investment bank and counsel to explore 'balance sheet "
                     "alternatives', which is the phrase that precedes most liability management exercises.",
    "Cyclical trough": "The board is unchanged and has not retained restructuring advisers, which is "
                       "consistent with a team that expects the cycle to do the work.",
    "Post-LME": "Two independent directors sit on a transaction committee formed for the exchange. The "
                "excluded lenders have asked whether that committee was independent in fact, and the "
                "question is now in the litigation.",
    "In Chapter 11": "A restructuring committee of independent directors controls the case, with its own "
                     "counsel. Their duty runs to the estate as a whole, which means to whoever holds the "
                     "fulcrum, not to the sponsor who appointed them.",
}

CEO_BACKGROUND = [
    "a former operating executive at a larger competitor",
    "an operating partner placed by the sponsor",
    "the company's long-serving head of operations, promoted from within",
    "a turnaround executive hired for this role",
    "a former finance chief from elsewhere in the sector",
    "the founder's successor, chosen by the sponsor at the buyout",
]

CLOSE_INDUSTRY = [
    "What to check in Step 2: whether the pressure on this business is the industry's or its own. The two "
    "are underwritten differently, and the financial statements alone will not tell you which it is.",
    "The test for Step 2 is simple to state and hard to answer: would a better-run peer be in the same "
    "position? If yes, this is an industry problem and the value depends on the cycle; if no, it is a "
    "company problem and the value depends on fixing it.",
    "Before Step 3, decide whether peers are suffering the same thing. A sector-wide problem shows up in the "
    "comparables; a company-specific one shows up only here, and that changes which multiple is fair.",
]

CLOSE_BUSINESS = [
    "None of this is the enterprise value. It is the map you need before Step 3 adjusts the earnings and "
    "Step 4 forecasts them.",
    "Keep the segment split and the cash conversion in view when you reach Step 4: the forecast should "
    "move each segment on its own drivers, not the consolidated line on one growth rate.",
    "The 10-K has the segment note and the working capital lines behind these figures; the 10-Qs show "
    "whether the last quarter changed any of them.",
]


SOTP_LINE = [
    "A single multiple on consolidated EBITDA will price the strong segment too low and the weak one too "
    "high, which is why sum of the parts can change which tranche is the fulcrum.",
    "Value the segments separately. A blended multiple averages a business worth a premium with one worth "
    "a discount, and the error lands on whichever tranche sits nearest the break.",
    "Sum of the parts, not a blended multiple, is the honest way to value a company built like this, "
    "and it can move the fulcrum by a tranche.",
    "The consolidated figures hide that split, and the split is what a buyer would pay for: a "
    "sum-of-the-parts value can sit well away from a single multiple on the whole.",
]

LEVER_LINE = [
    "That gap is operating leverage, and it is why the forecast in Step 4 matters more than the trailing "
    "figures in Step 3.",
    "The difference between those two rates of change is what a fixed cost base does, and it runs the "
    "same way on the way back up.",
    "When revenue and earnings move at different speeds, the fixed costs are the reason; build that into "
    "the downside case rather than applying one margin to a lower revenue line.",
]

SWITCHING = [
    "Switching costs for the customer are {switching}, which is the single biggest determinant of whether "
    "pricing holds when volume falls.",
    "Customers face {switching} switching costs, and that decides more than anything else whether the "
    "company can hold price in a weak year.",
    "Switching costs are {switching}; in a downturn that is what separates a volume problem from a price "
    "problem.",
]

VALUATION = [
    "Valuation: mid-cycle enterprise values in this sector run at roughly {lo:.1f}x to {hi:.1f}x EBITDA in "
    "this universe. Most of that value rests on {kind}, which tells you what is left to lend against.",
    "Valuation: expect roughly {lo:.1f}x to {hi:.1f}x mid-cycle EBITDA for a business like this, with the "
    "value resting on {kind}. Where in that range this company belongs is a Step 5 question.",
    "On valuation, the sector trades at about {lo:.1f}x to {hi:.1f}x mid-cycle EBITDA here, and the value "
    "sits mainly in {kind}. Trailing earnings at the wrong point in the cycle make either end misleading.",
]

MIXED_CLOSE = [
    "Take their operating commentary seriously and their add-backs only as far as you can trace them.",
    "Listen to what they say about the business and test every reconciling item between reported and "
    "adjusted earnings.",
    "Their read of the operations is useful; their adjusted figures need building again from the filing.",
]

LENDERS = {
    "Early stress": [
        "Lender relations are quiet. The company holds a quarterly call for its lenders and answers questions "
        "in writing, and nobody has yet asked for anything beyond what the agreement requires.",
        "Lenders hear from the company once a quarter. No group has organised, which leaves management "
        "free to talk to whichever holders it chooses first.",
    ],
    "Deteriorating": [
        "Lenders have started to organise. A group of the larger holders has retained counsel, and the "
        "company has offered them private information under confidentiality agreements.",
        "Relations with lenders are cordial and wary. The company has asked several holders to sign "
        "non-disclosure agreements, which usually means a proposal is being prepared.",
    ],
    "Cyclical trough": [
        "Lender relations are good. The company has kept its lenders informed through the downturn and has "
        "not asked them for anything, which is a position worth a good deal if it does need to.",
        "The lenders have been told to expect weak quarters and have not been surprised by any of them. "
        "That credibility is an asset if the company ever needs an amendment.",
    ],
    "Post-LME": [
        "Lender relations are split. The participating group talks to the company regularly; the excluded "
        "holders talk to it through their litigation counsel.",
        "The lender base is two camps. Those inside the exchange have a seat at the table; those outside "
        "it have a lawsuit and a lower-ranking claim.",
    ],
    "In Chapter 11": [
        "Creditors deal with the company through the case: an official committee of unsecured creditors, an "
        "ad hoc group of secured lenders, and the court's schedule.",
        "Every conversation with management now runs through advisers and the docket. The committee's "
        "financial adviser is building its own valuation.",
    ],
}

INCENTIVES = [
    "Incentives: management's equity is worth little at current prices, so a new management incentive plan "
    "is an input into any restructuring, and they know it. Their interest is in a deal that keeps them, not "
    "in which class of lenders comes out ahead.",
    "Incentives: the team's options are well under water. Whoever controls the restructuring decides their "
    "next incentive plan, which tends to make management a quiet ally of the largest creditor group.",
    "Incentives: management owns little that is worth anything today. Expect them to favour whichever "
    "solution keeps the company intact and them in post, whatever it does to recoveries further down.",
]

INCENTIVES_COURT = [
    "Incentives: the debtors have proposed a key employee incentive plan tied to emergence. Creditors will "
    "object to the size and accept the principle, because a team that leaves mid-case takes value with it.",
    "Incentives: a retention and incentive plan is before the court. Its targets reward a quick emergence, "
    "which aligns management with whoever proposes the fastest plan rather than the richest one.",
]

CALL_CLOSE = [
    "The answers matter less than whether they are consistent with the filings.",
    "Write down what they say and test it against the next quarter's filing.",
    "Compare each answer with the 10-K and the latest 10-Q; inconsistency is the finding.",
    "Note what they decline to answer; it is often the most informative part of the call.",
]


# --------------------------------------------------------------------------- helpers
def _pick(prng, options):
    return options[int(prng.integers(len(options)))]


def _pct(a: float, b: float) -> str:
    """Signed change from b to a, as words a reader can say aloud."""
    if not b:
        return "unchanged"
    ch = a / b - 1
    if abs(ch) < 0.005:
        return "flat"
    return f"{'up' if ch > 0 else 'down'} {abs(ch):.0%}"


def _m(v: float) -> str:
    """Dollars in millions, with the sign in front of the dollar where a reader expects it."""
    return f"-${-v:,.0f}M" if v < 0 else f"${v:,.0f}M"


def _days(balance: float, base: float) -> float:
    return balance / base * 365 if base else 0.0


# --------------------------------------------------------------------------- industry
def industry(prng, sector, arch, pressure: str, top4: int, switching: str, years) -> str:
    first, ltm = years[0], years[-1]
    gm_lo, gm_hi = sector.gm
    gm = ltm.gross_profit / ltm.revenue if ltm.revenue else 0.0
    if gm < gm_lo:
        where = "below the range its peers earn, which points at something specific to this company"
    elif gm > gm_hi:
        where = "above the range its peers earn, which is worth understanding before you assume it lasts"
    else:
        where = "inside the range its peers earn"
    position = (
        f"Where this company sits: revenue is {_pct(ltm.revenue, first.revenue)} over two years, from "
        f"${first.revenue:,.0f}M in {first.label} to ${ltm.revenue:,.0f}M in the last twelve months. Gross "
        f"margin is {gm:.1%}, {where}; for this sector that range runs roughly {gm_lo:.0%} to {gm_hi:.0%}.")
    m_lo, m_hi = sector.multiple
    valuation = _pick(prng, VALUATION).format(lo=m_lo, hi=m_hi, kind="hard assets" if sector.asset_heavy
                                               else "contracts, customers and people")
    barrier = _pick(prng, ['high: the assets take years to permit and build',
                           'high, because a new entrant needs plant, permits and years',
                           'high: replacing this capacity would take capital and time few would commit']
                    if sector.asset_heavy else
                    ['moderate: capital is not the barrier, distribution is',
                     'moderate, set by customer relationships rather than by money',
                     'moderate: anyone can start, but reaching the customer takes years'])
    return (
        f"{sector.name}. The economics come down to one thing: {sector.driver}.\n\n"
        f"{_pick(prng, SECTOR_HOW[sector.name])}\n\n"
        f"{pressure}\n\n"
        f"{SECTOR_WATCH[sector.name]}\n\n"
        f"Competitive structure: the top four participants hold roughly {top4}% of the market, and the rest "
        f"is fragmented. Barriers to entry are {barrier}. "
        f"{_pick(prng, SWITCHING).format(switching=switching)}\n\n"
        f"{valuation}\n\n"
        f"{position}\n\n"
        f"{SECTOR_DEFAULT[sector.name]}\n\n"
        f"{_pick(prng, CLOSE_INDUSTRY)}")


# --------------------------------------------------------------------------- business
def business(prng, name, sector, years, segs, corporate: float,
             fixed_share: int, top_customer: int, renews_in: int) -> str:
    first, ltm = years[0], years[-1]
    # The segment the margin lives in, from the segment note itself.
    total_seg_rev = sum(s.revenue for s in segs) or 1.0
    total_seg_eb = sum(s.ebitda for s in segs) or 1.0
    best = max(segs, key=lambda s: s.ebitda / total_seg_eb - s.revenue / total_seg_rev)
    seg_lines = "; ".join(
        f"{s.name}, ${s.revenue:,.0f}M of revenue at a {s.margin:.0%} segment margin ({s.note})"
        for s in segs)
    seg_par = (
        f"It reports {len(segs)} segments: {seg_lines}. A further ${corporate:,.0f}M of corporate cost is "
        f"not allocated to any of them. The segments are not equal: {best.name} earns "
        f"{best.ebitda / total_seg_eb:.0%} of segment EBITDA on {best.revenue / total_seg_rev:.0%} of revenue. "
        f"{_pick(prng, SOTP_LINE)}")

    eb_first, eb_ltm = first.ebitda, ltm.ebitda
    lever = (
        f"Fixed cost base: roughly {fixed_share}% of the cost structure does not flex with volume inside a "
        f"year. Over the last two years revenue is {_pct(ltm.revenue, first.revenue)} and reported EBITDA "
        f"{_pct(eb_ltm, eb_first)}, from {_m(eb_first)} to {_m(eb_ltm)}. {_pick(prng, LEVER_LINE)}")

    capex_pct = ltm.capex / ltm.revenue if ltm.revenue else 0.0
    da_pct = ltm.da / ltm.revenue if ltm.revenue else 0.0
    if ltm.capex < ltm.da * 0.85:
        capex_read = _pick(prng, [
            "Capital spending is running below depreciation, which flatters free cash flow today and will "
            "have to be caught up.",
            "Spending is below the depreciation charge, so the asset base is shrinking; the cash saved is "
            "borrowed from later years.",
            "With capital spending under depreciation, part of today's free cash flow is deferred maintenance, "
            "not earnings."])
    elif ltm.capex > ltm.da * 1.15:
        capex_read = _pick(prng, [
            "Capital spending is running above depreciation, so part of it is growth spending that could be cut.",
            "Spending exceeds depreciation, which leaves room to cut growth projects if liquidity tightens."])
    else:
        capex_read = _pick(prng, [
            "Capital spending is roughly in line with depreciation, which is what maintenance looks like.",
            "Spending and depreciation are close, which suggests the business is maintaining its assets and "
            "little more."])
    cash_par = (
        f"Cash conversion: capital expenditure was ${ltm.capex:,.0f}M in the last twelve months, "
        f"{capex_pct:.1%} of revenue, against depreciation and amortisation of ${ltm.da:,.0f}M "
        f"({da_pct:.1%}). {capex_read} After ${ltm.interest:,.0f}M of interest, free cash flow was "
        f"{_m(ltm.fcf)}.")

    dso = _days(ltm.receivables, ltm.revenue)
    dpo = _days(ltm.payables, ltm.cogs)
    inv = (f", inventory at {_days(ltm.inventory, ltm.cogs):.0f} days of cost of sales"
           if ltm.inventory > 0 else "")
    wc_par = (
        f"Working capital: receivables stand at {dso:.0f} days of sales{inv}, and payables at {dpo:.0f} "
        f"days of cost of sales. {SECTOR_MODEL[sector.name]}")

    customer_par = (
        f"Customer concentration: the largest customer is about {top_customer}% of revenue, on a contract "
        f"that renews inside {renews_in} months.")

    return (
        f"{name} reported ${ltm.ebitda:,.0f}M of EBITDA before add-backs on ${ltm.revenue:,.0f}M of "
        f"revenue in the last twelve months.\n\n"
        f"{seg_par}\n\n{lever}\n\n{cash_par}\n\n{wc_par}\n\n{customer_par}\n\n"
        f"{_pick(prng, CLOSE_BUSINESS)}")


# --------------------------------------------------------------------------- management
def management(prng, arch, quality: float, sponsor: str, years, docs, tranches) -> str:
    ltm = years[-1]
    # The add-back with the least to stand on, and how many years it has been taken.
    weakest = min(ltm.addbacks, key=lambda a: a[2]) if ltm.addbacks else None
    if weakest:
        runs = sum(1 for y in years if any(a[0] == weakest[0] for a in y.addbacks))
        tenure_text = ("for the first time this year" if runs == 1
                       else f"in each of the last {runs} years")
    ceo_years = int(prng.integers(2, 9))
    background = _pick(prng, CEO_BACKGROUND)

    if quality > 0.66:
        cfo = f"The chief financial officer has been in post for {int(prng.integers(3, 8))} years."
        core = _pick(prng, [
            "The team is credible. They cut discretionary spending early, kept maintenance capital intact "
            "rather than borrowing earnings from next year, and have been accurate in their guidance for six "
            "consecutive quarters. When a management team's forecasts have been right, their downside case "
            "is worth something, and it is the place to start your own.",
            "The team has a record worth weighing. Guidance has been met or beaten in most recent quarters, "
            "cost actions were taken before they were forced, and the add-backs have shrunk rather than grown. "
            "Their downside case is a fair starting point, though still not a substitute for your own.",
            "Management is competent and candid. They flagged the weakness a quarter before it showed in the "
            "numbers, protected maintenance spending, and have not stretched the definition of EBITDA to "
            "cover the gap. A team like this is an asset in any negotiation with lenders."])
    elif quality > 0.33:
        cfo = f"The chief financial officer joined {int(prng.integers(1, 3))} years ago from the sponsor's portfolio."
        addback = (f"Their adjusted EBITDA has included '{weakest[0]}' {tenure_text}, "
                   f"${weakest[1]:,.0f}M in the last twelve months, and it is the add-back with the least "
                   f"behind it. " if weakest else "")
        core = ("The team is mixed: operationally competent, financially optimistic. " + addback +
                _pick(prng, MIXED_CLOSE))
    else:
        cfo = "The chief financial officer is interim, appointed after the previous one left this year."
        core = _pick(prng, [
            "The team has lost credibility. Two guidance cuts in four quarters, a chief financial officer "
            "departure described as planned, and a working capital build that looks like channel stuffing in "
            "the quarter before the miss. Verify everything independently.",
            "The team's guidance has not survived contact with the results: the full-year outlook was cut "
            "twice, and the explanation changed each time. The previous finance chief left the same month as the "
            "second cut. Treat any forecast they give as an upper bound, and any add-back as unproven until "
            "you can trace it to a note.",
            "Credibility is low. The last outlook was withdrawn rather than revised, the finance function has "
            "turned over, and the earnings call now spends longer on adjustments than on the business. Build "
            "your own forecast from the segment figures and use theirs only to see how far apart you are."])
    tenure_read = _pick(prng, [
        "That is recent enough that the plan in front of lenders is still largely theirs to prove.",
        "Recent enough, then, that they can still point to a predecessor for some of what went wrong."]
        if ceo_years <= 3 else [
        "That is long enough that the results in the filings are their own, not a predecessor's.",
        "Long enough to own the strategy, so the record in the filings is a fair test of them.",
        "Every decision behind the current numbers was taken on their watch."])
    profile = (f"The chief executive is {background}, in the role for {ceo_years} years. {tenure_read} {cfo}")
    gap = ltm.adjusted_ebitda - ltm.ebitda
    disclosure = (
        f"Disclosure: the adjusted EBITDA the company reports adds back {len(ltm.addbacks)} "
        f"item{'s' if len(ltm.addbacks) != 1 else ''} worth {_m(gap)}, "
        f"{gap / ltm.ebitda:.0%} of reported EBITDA. "
        + _pick(prng, ["How readily management walks you through each one is itself a read on the team.",
                       "Each should be traceable to a note in the 10-K; one that is not is a finding.",
                       "The size of that bridge, and its trend, says as much about the team as their record."])
        if ltm.ebitda > 0 else
        f"Disclosure: the company reports adjusted EBITDA of {_m(ltm.adjusted_ebitda)} against reported "
        f"EBITDA of {_m(ltm.ebitda)}. Treat the adjusted figure with suspicion until each item is traced.")

    incentives = _pick(prng, INCENTIVES_COURT if arch.stage == "In Chapter 11" else INCENTIVES)

    nearest = min(tranches, key=lambda t: t.months_to_maturity)
    asks = [f"how they plan to address the {nearest.name} due in {nearest.maturity}"]
    if docs.maintenance_covenant:
        asks.append(f"what the forecast shows against the covenant ({docs.maintenance_covenant})")
    else:
        asks.append(_pick(prng, [
            "how much liquidity they would need to see before talking to lenders, since no covenant forces "
            "the conversation",
            "at what level of cash they would open talks with lenders, given that the document has no "
            "maintenance test",
            "what would make them approach lenders before a maturity, since nothing in the agreement obliges "
            "them to"]))
    if weakest:
        asks.append(f"what has to happen for '{weakest[0]}' to stop being an add-back")
    questions = ("On the management call, ask " + "; ".join(asks[:-1]) + "; and " + asks[-1] + ". " +
                 _pick(prng, CALL_CLOSE))

    return (f"{profile}\n\n{core}\n\n{disclosure}\n\n{_pick(prng, HISTORY[arch.key])}\n\n{BOARD[arch.stage]}\n\n"
            f"{_pick(prng, LENDERS[arch.stage])}\n\n{sponsor}\n\n{incentives}\n\n{questions}")
