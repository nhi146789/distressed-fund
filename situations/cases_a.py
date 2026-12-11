"""Cases 1-3: Calderon Stores, Pinewell Health, Northwind Chemicals.

Every company here is fictional. The mechanics, the document language and the
outcome statistics are drawn from real market practice.
"""
from __future__ import annotations

from situations.blockers import Blocker
from situations.model import (Comp, DocTerms, Equity, Hidden, NewsItem, Situation, Tranche, YearInput,
                              build_year)


# =============================================================================== 1
def calderon() -> Situation:
    years = [build_year(y) for y in [
        YearInput("FY25", 2340, 0.345, 0.275, da=96, interest=61, tax_rate=0.25, capex=78, delta_nwc=12,
                  addbacks=[("Store closure costs", 14, 0.9), ("Management transition", 4, 0.8)],
                  cash=118, receivables=74, inventory=512, payables=288, ppe=640, intangibles=310,
                  rent=118, lease_liability=795),
        YearInput("FY26", 2250, 0.336, 0.279, da=95, interest=65, tax_rate=0.25, capex=70, delta_nwc=24,
                  addbacks=[("Store closure costs", 19, 0.8), ("Transformation programme", 22, 0.35),
                            ("Run-rate sourcing savings", 11, 0.1)],
                  cash=84, receivables=78, inventory=548, payables=304, ppe=615, intangibles=310,
                  rent=120, lease_liability=782),
        YearInput("LTM Mar-27", 2180, 0.329, 0.284, da=95, interest=68, tax_rate=0.25, capex=62, delta_nwc=18,
                  addbacks=[("Store closure costs", 16, 0.75), ("Transformation programme", 24, 0.30),
                            ("Run-rate sourcing savings", 18, 0.05), ("Litigation settlement", 6, 0.85)],
                  cash=52, receivables=81, inventory=566, payables=307, ppe=588, intangibles=310,
                  rent=120, lease_liability=771, factoring=65),
    ]]
    return Situation(
        id="CALD", name="Calderon Stores", sector="Specialty retail", stage="Early stress",
        as_of="March 2027", difficulty=2,
        one_liner="A home-goods chain with thinning margins, a big lease base and a term loan due in 18 months.",
        why_capital=(
            "Calderon is not raising capital. It is a secondary situation: the term loan has drifted from par "
            "to the mid-80s over nine months as comparable sales turned negative and the sponsor went quiet. "
            "The question is not why the company is borrowing. It is why this paper is for sale at this price, "
            "and who is selling. The answer to the second part is that two CLOs are up against their CCC buckets "
            "and a crossover fund is cutting retail exposure. That is technical selling, not a credit view, which "
            "is the kind of seller you want on the other side of your trade."),
        sources_uses=[
            ("Term loan B (2021 refinancing)", 650, 0.0),
            ("Senior unsecured notes (2021)", 300, 0.0),
            ("Repay 2019 facilities", 0.0, 795),
            ("Sponsor dividend", 0.0, 120),
            ("Fees and expenses", 0.0, 35),
        ],
        industry=(
            "Home goods retail is a slow-bleed industry rather than a collapsing one. Category demand tracks "
            "housing turnover, which has been weak for three years, and the national chains have been losing "
            "share to online marketplaces at roughly 150 basis points a year. The economics are unforgiving "
            "because the cost base is mostly fixed: a store's rent, its staff and its distribution network do "
            "not shrink when sales fall 6%. Gross margins are the first thing to go, because the standard "
            "response to soft traffic is promotion.\n\n"
            "What the industry is not is secularly dead. Households still buy furniture and kitchenware, and "
            "the better operators have held margins by cutting store count and pushing own-brand. The question "
            "for any given retailer is whether it has the balance sheet to finance that transition."
            "\n\nHow a home goods chain makes money. Merchandise is bought months ahead of the season, much "
            "of it from overseas suppliers, and sold at a mark-up that has to cover the store, the staff "
            "and the markdowns on whatever does not sell. A slowdown in how quickly inventory turns is "
            "the earliest sign that buying has run ahead of demand, and it shows on the balance sheet "
            "before it shows in margins."
            "\n\nThe figures that lead this industry are comparable-store sales split into traffic and "
            "average ticket, inventory per store against sales per store, and the markdown rate. Housing "
            "turnover leads all of them by two or three quarters, because people furnish homes when they "
            "move into them."
            "\n\nCompetition comes from three directions: online marketplaces that carry no stores, national"
            " discounters that use home goods to drive traffic, and furniture specialists with stronger "
            "own brands. None of them needs to win outright. A national chain with fixed costs only has "
            "to lose a point or two of share a year for its earnings to fall much faster than its sales."
            "\n\nWhen a retailer of this kind fails, lenders recover on inventory, receivables and the "
            "brand. The asset-based lender is secured on the inventory and is paid first in almost every "
            "outcome, the leases become a liability to be rejected, and term lenders hold whatever is "
            "left of the going concern."),
        business=(
            "Calderon runs 412 stores across 38 states, averaging 24,000 square feet, plus a website that is "
            "19% of sales and growing. Own-brand is 31% of the mix at roughly 1,200 basis points better gross "
            "margin than national brands, and management's plan is to push that to 45%. Average lease has "
            "5.8 years left. 86 stores are below the company's own four-wall profitability threshold, and "
            "management has disclosed it is 'evaluating the portfolio', which is how retailers say they would "
            "close stores if the leases let them."
            "\n\nThe segment note in the 10-K splits the business in two. Retail stores produced $1,766M of "
            "revenue in the last twelve months at a 6% segment margin; direct and digital produced $414M "
            "at 13%. A further $62M of corporate cost sits in neither. The website is the smaller "
            "business and the better one, and it is the part a buyer would value on its own."
            "\n\nThe leases are the largest fixed cost. Annual rent is $120M and the operating lease "
            "liability on the balance sheet is $771M. With 5.8 years of average remaining term, most of "
            "that rent cannot be avoided outside a court process. The 86 stores below the four-wall "
            "threshold are the ones management would close first, and every one of them has a landlord "
            "with a claim."
            "\n\nWorking capital is driven by inventory, which stands at $566M, by far the largest current "
            "asset and the collateral behind the $250M asset-based revolver, of which $95M is drawn. "
            "Inventory has to be bought before it is sold, so a retailer in a weak year needs more "
            "liquidity exactly when it has less."
            "\n\nCapital spending has fallen from $78M two years ago to $62M in the last twelve months, "
            "against depreciation of $95M. Store refurbishment is the first thing a stressed retailer "
            "defers, and the cost shows up later as lower traffic in the stores that were not refreshed."),
        management=(
            "Teresa Vance became CEO 14 months ago from a larger competitor where she ran merchandising. She "
            "has been credible and specific in public: she cut the dividend immediately, pulled guidance rather "
            "than lowering it twice, and has not promised a turnaround date. The CFO is the sponsor's man, in "
            "the seat since the 2021 recapitalisation, and his add-back schedule has become steadily more "
            "aggressive. The sponsor, Halberd Partners, took a $120M dividend in 2021 and has written the "
            "equity down to 0.3x cost. It has not signalled whether it will put in new money."
            "\n\nThe two of them do not agree, and the disagreement is visible in the filings. Vance's "
            "commentary on earnings calls is about store productivity, own-brand penetration and "
            "inventory discipline. The adjusted EBITDA presented alongside it carries four add-backs "
            "worth $64M in the last twelve months, among them a transformation programme in its third "
            "year and sourcing savings not yet realised. A chief executive who pulls guidance and a "
            "finance function that widens the definition of EBITDA are pulling in different directions; "
            "work out which one the lenders are listening to."
            "\n\nHalberd controls the board. There is no special committee and no restructuring adviser has "
            "been announced. The 2021 dividend was funded with debt, and a sponsor that has already taken"
            " its money out has every reason to keep its option on the equity alive for as long as the "
            "documents allow."
            "\n\nManagement's own equity is worth little at the current share price, and the incentive plan "
            "is tied to EBITDA targets set before the decline. Expect a new plan to be part of any "
            "transaction with lenders."
            "\n\nOn the management call, ask how they will deal with the notes, which mature three months "
            "before the term loan; how much of the $18M of sourcing savings is contracted rather than "
            "planned; and what it would cost to exit the 86 stores below threshold."),
        risk_flags={"Secular decline": 4, "Competitive dynamic": 4, "Cyclicality": 3, "Regulation": 1,
                    "Customer concentration": 1, "Product concentration": 2, "Fad or fashion": 3,
                    "Commodity exposure": 2},
        situation=(
            "Comparable sales were down 4.1% last quarter, the sixth consecutive negative quarter. Reported "
            "EBITDA is $98M against $164M two years ago. Management reports adjusted EBITDA of $162M, which "
            "is where the argument starts: $18M of that is 'run-rate sourcing savings' that have not yet been "
            "realised, and $24M is a 'transformation programme' now in its third consecutive year.\n\n"
            "The term loan matures in September 2028, but the notes mature in June 2028 and the loan has a "
            "springing maturity 91 days before that if more than $75M of notes remain outstanding. The real "
            "deadline is therefore March 2028, twelve months out. Liquidity is $207M and the company burned "
            "$50M of free cash flow over the last twelve months.\n\n"
            "In February the company quietly started a receivables factoring programme. $65M of receivables "
            "have been sold. It is disclosed in a footnote and not counted as debt."),
        years=years,
        comps=[Comp("National home chain, investment grade", 8.2, "Scale, net cash, not a fair comparison"),
               Comp("Mid-cap home goods, BB-", 6.4, "The closest comparable by size and margin"),
               Comp("Discount home retailer, B+", 5.1, "Lower margin, faster growth"),
               Comp("Furniture specialist, B", 5.6, "Similar lease intensity"),
               Comp("Precedent: Hartley Home LBO 2024", 6.8, "Peak multiple, stronger comps at the time")],
        asset_values=[("Owned distribution centres (4)", 185, 235),
                      ("Brand and private-label IP", 140, 210),
                      ("Inventory at net orderly liquidation", 268, 322),
                      ("Receivables, net of factoring", 12, 16),
                      ("Leasehold interests (below-market leases)", 0, 45)],
        tranches=[
            Tranche("CALD_TL", "Term Loan B", 2, 520, "S+425", 0.0855, "Sep 2028", 18, True, 84.5, 86.0,
                    note="$520M outstanding of $650M original. Two CLOs are sellers against CCC limits."),
            Tranche("CALD_UN", "7.25% Senior Notes", 5, 250, "7.25%", 0.0725, "Jun 2028", 15, False, 41.0, 44.0,
                    note="Thin market. Mostly held by two distressed funds who have been adding."),
        ],
        equity=Equity(shares=84.0, bid=1.42, ask=1.48,
                      note="Sponsor owns 71%. Borrow is available but expensive at roughly 9%."),
        abl_drawn=95, abl_commitment=250, trade_claims=186,
        docs=DocTerms(
            maintenance_covenant=None, covenant_headroom=None,
            repurchase_language="any_purchase",
            repurchase_quote=(
                "The Borrower may purchase Term Loans by way of assignment at any time, at a price "
                "above or below par, in each case on a non-pro rata basis and without regard to Section 2.13."),
            subordination_sacred=False,
            sacred_rights_quote=(
                "No amendment shall, without the consent of each Lender directly and adversely affected "
                "thereby, (i) extend the Maturity Date, (ii) reduce the principal amount or rate of interest, "
                "or (iii) release all or substantially all of the Collateral. Subordination of the Liens or "
                "the Obligations shall require only the consent of the Required Lenders."),
            required_lenders=0.501,
            trapdoor=True, unrestricted_basket=225, incremental_capacity=200,
            guarantor_release="ceases_to_be_wholly_owned",
            intercompany_debt_capped=False,
            blockers=[],
            forum="New York",
            notes=[
                "No maintenance covenant. Nothing here trips until a payment is missed or a maturity arrives.",
                "The brand and private-label IP sits in Calderon IP Holdings LLC, a wholly owned restricted "
                "subsidiary that is not a loan party guarantor.",
                "Section 6.06 permits investments in unrestricted subsidiaries from the general basket, the "
                "ratio basket and, critically, anything a non-loan-party restricted subsidiary received from "
                "another permitted investment. That is the trapdoor.",
            ]),
        news=[
            NewsItem(-120, "8-K", "Q4 comparable sales down 4.1%, guidance withdrawn",
                     "Sixth consecutive negative quarter. Management withdraws FY27 guidance and says it is "
                     "'evaluating the store portfolio'. Reported EBITDA of $98M for the trailing twelve months.",
                     "bearish"),
            NewsItem(-96, "10-K footnote", "Company begins selling receivables",
                     "Note 14 discloses a $100M receivables purchase agreement with $65M utilised. The "
                     "facility is off balance sheet and is not included in reported debt.", "bearish"),
            NewsItem(-74, "Bloomberg", "Two CLOs sell Calderon term loan into CCC bucket pressure",
                     "Market participants report block trades in the mid-80s from managers against their "
                     "CCC limits. Dealers describe the selling as forced rather than fundamental.", "neutral"),
            NewsItem(-52, "Octus", "Calderon retains advisers",
                     "The company has engaged a restructuring adviser and counsel, according to two people "
                     "familiar. A company spokesperson said it 'regularly works with outside advisers'.",
                     "bearish"),
            NewsItem(-40, "Bloomberg", "Sponsor Halberd said to be evaluating options for Calderon stake",
                     "Single-source report. Halberd declined to comment. The firm marked the position at "
                     "0.3x cost at the last reporting date.", "neutral", signal=False),
            NewsItem(-21, "Wire", "Calderon names new chief merchant from a competitor",
                     "The hire is a credible operator. Industry contacts regard it as a positive signal "
                     "about Vance's ability to attract talent.", "bullish"),
            NewsItem(-7, "Covenant Review", "Calderon documents flagged as weak",
                     "An analysis note highlights an open trapdoor, a $225M unrestricted subsidiary basket "
                     "and the absence of lien subordination from the sacred rights. The note observes the "
                     "brand IP is held outside the guarantor group.", "bearish"),
            NewsItem(0, "Wire", "Spring reset selling begins two weeks early",
                     "Stores began clearance markdowns ahead of schedule, which usually signals inventory "
                     "that did not sell through.", "bearish"),
            NewsItem(14, "Octus", "Lenders organise",
                     "Holders of roughly 54% of the term loan have signed non-disclosure agreements and "
                     "retained counsel. A cooperation agreement is being circulated.", "neutral"),
            NewsItem(31, "8-K", "Calderon designates Calderon Brand Holdings as an unrestricted subsidiary",
                     "The company has transferred the private-label trademarks to a newly designated "
                     "unrestricted subsidiary and licensed them back. The filing cites capacity under "
                     "Sections 6.06 and 6.08.", "bearish"),
            NewsItem(45, "Octus", "New money raised at the IP box",
                     "Calderon Brand Holdings has raised $190M secured on the transferred trademarks. "
                     "Proceeds are being used to fund an exchange offer available only to lenders who "
                     "signed the cooperation agreement.", "bearish"),
            NewsItem(63, "Wire", "Excluded lenders retain litigation counsel",
                     "Holders of approximately 41% of the term loan say they were not offered the exchange "
                     "and are evaluating claims against the company and the participating lenders.", "bearish"),
        ],
        hidden=Hidden(
            path="dropdown", path_label="Drop-down to an unrestricted subsidiary, then a non-pro-rata exchange",
            narrative=(
                "The documents decided this one before any of the financial analysis mattered. Calderon used "
                "the trapdoor: the IP sat in a non-loan-party restricted subsidiary, which had capacity to "
                "invest it onward into a newly designated unrestricted subsidiary, and nothing in the credit "
                "agreement stopped it. No lender vote was required at any point, which is why a cooperation "
                "agreement would not have helped.\n\n"
                "The brand came out of the collateral pool, $190M of new money came in secured on it, and the "
                "proceeds funded an exchange open only to the 54% who had signed up. Those lenders moved into "
                "paper secured on the IP and ranking ahead on the rest. The 41% who were not in the room kept "
                "a claim on a company whose most valuable asset had left.\n\n"
                "The company then filed a prepackaged case nine months later to clean up the structure. The "
                "arithmetic is the point. Before the transaction the enterprise was worth about $690M against "
                "$520M of term loan behind a $95M ABL: comfortably covered. After $180M of brand IP left the "
                "collateral pool, the estate the legacy lenders were left with was worth about $510M. Take off "
                "$28M of fees and the $95M ABL and $387M remains against $520M of loan, which is 74 cents in "
                "aggregate.\n\n"
                "That 74 was not shared evenly. Participating lenders held claims at the IP box as well and "
                "recovered 92. Excluded lenders recovered 58. The notes, out of the money on any version of "
                "these numbers, recovered 5."),
            weeks_to_resolution=19,
            ev_at_resolution=510, admin_costs=28, dip_new_money=0,
            final_prices={"CALD_TL": 74.0, "CALD_UN": 5.0},
            equity_final=0.0,
            fulcrum_id="CALD_TL",
            participated_bonus={"CALD_TL": 92.0},
            excluded_penalty={"CALD_TL": 58.0},
            plan_flows=[
                ("ABL revolver", "Reinstated ABL", 95.0),
                ("Term Loan B", "New first lien term loan", 150.0),
                ("Term Loan B", "New common equity", 235.0),
                ("7.25% Senior Notes", "Warrants (out of the money)", 12.5),
                ("Trade and other unsecured", "Cash pool", 11.0),
                ("Old equity", "Cancelled", 0.0),
            ],
            lesson=(
                "Step 6 is not paperwork. On these numbers the term loan was covered: $690M of value against "
                "$520M of loan behind a $95M ABL. A lender who did the financial work and skipped the documents "
                "would have bought at 85 expecting par and received 58. The trapdoor, the uncapped unrestricted "
                "subsidiary basket and the fact that the IP sat outside the guarantor group were all disclosed "
                "and all readable before the trade."),
        ),
        teaches=["The J.Crew trapdoor and drop-down mechanics",
                 "Why document analysis can override the credit analysis",
                 "Aggressive add-backs: run-rate savings and perpetual 'transformation' costs",
                 "Off balance sheet receivables factoring as hidden debt",
                 "Capitalising operating leases at 8x rent for a lease-heavy retailer"],
    )


# =============================================================================== 2
def pinewell() -> Situation:
    years = [build_year(y) for y in [
        YearInput("FY25", 1620, 0.238, 0.118, da=74, interest=96, tax_rate=0.25, capex=38, delta_nwc=22,
                  addbacks=[("Acquisition integration", 12, 0.7), ("De novo clinic losses", 9, 0.5)],
                  cash=96, receivables=312, inventory=18, payables=142, ppe=295, intangibles=1240,
                  rent=46, lease_liability=288),
        YearInput("FY26", 1545, 0.221, 0.123, da=76, interest=104, tax_rate=0.25, capex=34, delta_nwc=31,
                  addbacks=[("Acquisition integration", 10, 0.6), ("De novo clinic losses", 14, 0.4),
                            ("Payer dispute costs", 17, 0.75)],
                  cash=71, receivables=341, inventory=18, payables=140, ppe=281, intangibles=1240,
                  rent=47, lease_liability=274),
        YearInput("LTM Feb-27", 1480, 0.208, 0.127, da=77, interest=112, tax_rate=0.25, capex=31, delta_nwc=29,
                  addbacks=[("Acquisition integration", 8, 0.5), ("De novo clinic losses", 16, 0.35),
                            ("Payer dispute costs", 24, 0.7), ("Rate normalisation adjustment", 21, 0.15)],
                  cash=58, receivables=368, inventory=18, payables=138, ppe=268, intangibles=1240,
                  rent=48, lease_liability=261),
    ]]
    return Situation(
        id="PINE", name="Pinewell Health Partners", sector="Healthcare services", stage="Deteriorating",
        as_of="February 2027", difficulty=3,
        one_liner="Physician staffing hit by a reimbursement change, with receivables that keep growing.",
        why_capital=(
            "Pinewell is a 2021 LBO that has not worked. The original financing funded Clearview Capital's "
            "$2.4B purchase of a physician staffing platform at 11.5x adjusted EBITDA. The thesis was "
            "consolidation of a fragmented market. What arrived instead was a federal rule on out-of-network "
            "billing that removed the company's pricing leverage with insurers, and a labour market that "
            "repriced clinician pay upward at the same time.\n\n"
            "The first lien now trades at 61. The seller is a mix of CLOs with downgrade pressure and two "
            "crossover funds leaving healthcare entirely. The buyer base is distressed funds who believe the "
            "clinics themselves are a real business underneath the staffing contracts."),
        sources_uses=[("First lien term loan", 1200, 0.0), ("Second lien term loan", 300, 0.0),
                      ("Sponsor equity", 960, 0.0), ("Purchase of target", 0.0, 2380),
                      ("Refinance existing debt", 0.0, 0.0), ("Fees and expenses", 0.0, 80)],
        industry=(
            "Physician staffing sits between hospitals, which want to outsource clinician employment, and "
            "insurers, who decide what the work is worth. For a decade the leverage sat with the staffing "
            "companies: out-of-network billing gave them a credible threat in rate negotiations, and the "
            "private equity industry bought the sector aggressively on that basis.\n\n"
            "Federal rules on surprise billing removed that threat. Disputes now go to arbitration, which is "
            "slow and expensive and which insurers can afford to outlast. The result across the sector has "
            "been a one-time reset in realised rates of roughly 8 to 15%, against a cost base that is 70% "
            "clinician compensation and rose through the same period. Two of Pinewell's four largest listed "
            "peers have restructured since 2023."
            "\n\nHow the money flows. A staffing company employs or contracts the physicians and nurse "
            "anaesthetists, places them in hospital departments under multi-year agreements, and bills "
            "insurers for each patient seen. The hospital pays a subsidy where the billing does not cover"
            " the coverage it wants. Revenue therefore depends on three things the company does not fully"
            " control: patient volume, the rates insurers pay, and the subsidy hospitals will tolerate."
            "\n\nOutpatient surgery centres are a different industry with different economics. Procedures "
            "have been moving out of hospitals into lower-cost settings for two decades, because insurers"
            " and patients both prefer it. A centre earns a high margin on a fixed, licensed facility "
            "with surgeons attached, and centres trade at multiples well above staffing businesses, as "
            "the comparables in Step 5 show."
            "\n\nThe figures that lead the staffing half are realised rate per visit, the arbitration "
            "backlog and clinician wage inflation. For the surgery centres, they are case volume per "
            "centre and the mix of procedures."
            "\n\nWhen a business like this fails, the staffing contracts are worth little, because hospitals"
            " can terminate them and clinicians can leave. The surgery centres keep their value, because "
            "they are licensed, equipped facilities that keep operating whoever owns them."),
        business=(
            "Pinewell contracts with 214 hospitals to staff emergency departments and anaesthesia services, "
            "and separately owns 61 outpatient surgery centres. The two halves are very different businesses. "
            "Staffing is contract revenue with thin margins and no assets. The surgery centres own real "
            "estate and equipment, earn EBITDA margins of about 35%, and are growing.\n\n"
            "That split matters more than anything else in the file. On internal segment disclosure, the "
            "surgery centres generate roughly $118M of the company's EBITDA on $340M of revenue. The staffing "
            "business, on $1,140M of revenue, generates the rest, and is close to break-even after corporate "
            "costs. The surgery centres are held in subsidiaries that do guarantee the credit facilities."
            "\n\nThe segment note in the 10-K shows the split. Hospital staffing produced $1,140M of revenue"
            " and about $34M of segment EBITDA in the last twelve months, a 3% margin; the surgery "
            "centres produced $340M and about $118M. Corporate costs of $32M sit in neither, which is why"
            " the staffing business is close to break-even once they are charged."
            "\n\nReceivables are the working capital line to watch. They stand at 91 days of revenue, "
            "because claims are billed after the patient is seen and disputed claims sit in the "
            "arbitration queue until they are decided. A rising receivables balance in a staffing "
            "business is often unpaid disputes rather than growth."
            "\n\nInterest expense is $112M against reported EBITDA of $120M, so the business covers its "
            "interest and little else, and free cash flow has been negative for the last two years. "
            "Liquidity is $58M of cash and the undrawn part of a $250M asset-based revolver, of which "
            "$75M is drawn."
            "\n\nThe capital structure is a $1,180M first lien term loan due March 2028 and a $300M second "
            "lien term loan due September 2028. Each half of the business has a different natural buyer: "
            "hospital systems and other staffing platforms for the contracts, and ambulatory surgery "
            "operators and health systems for the centres."),
        management=(
            "The founder left in 2024. The current CEO came from the sponsor's operating partner bench and "
            "has focused on cost reduction rather than renegotiating the payer contracts. The CFO is "
            "well regarded and has been candid about the arbitration backlog, which is unusual and useful. "
            "Clearview has written the equity to zero but has publicly said it 'remains supportive', which "
            "means nothing until new money appears."
            "\n\nThe chief executive's focus on cost has produced results in the staffing half: scheduling "
            "has been tightened and unprofitable hospital contracts have been allowed to lapse at "
            "renewal. What it has not produced is a better price. The payer contracts are where the value"
            " was lost, and renegotiating them needs a team prepared to go out of network on a large "
            "insurer and absorb the revenue loss while the dispute runs. The current team has not been "
            "willing to."
            "\n\nThe chief financial officer's candour is worth using. The 10-K discloses the arbitration "
            "backlog and the share of awards collected, which most peers do not, and that lets you size "
            "the 'payer dispute costs' add-back yourself rather than take management's number."
            "\n\nAdjusted EBITDA carries four add-backs worth $69M in the last twelve months: acquisition "
            "integration, losses at newly opened centres, payer dispute costs and a 'rate normalisation "
            "adjustment' that assumes the reset in rates reverses. Step 3 is where you decide which of "
            "them survive."
            "\n\nClearview controls the board. It has written its equity to zero, has not publicly appointed"
            " restructuring advisers, and has said nothing specific about new money. A sponsor with no "
            "economic interest left tends to negotiate for what it can still get: fees, releases and a "
            "small share of whatever comes next."
            "\n\nOn the management call, ask what the surgery centres would fetch on their own, how long the"
            " arbitration backlog is, and what the staffing business earns after its share of corporate "
            "cost."),
        risk_flags={"Secular decline": 2, "Competitive dynamic": 3, "Cyclicality": 1, "Regulation": 5,
                    "Customer concentration": 3, "Product concentration": 2, "Fad or fashion": 1,
                    "Commodity exposure": 1},
        situation=(
            "Reported EBITDA is $120M against $194M two years ago. Management reports $189M adjusted, which "
            "includes $21M of a 'rate normalisation adjustment' representing arbitration awards the company "
            "expects to win but has not yet collected, and $16M of losses at clinics opened within 24 months.\n\n"
            "Receivables are the thing to watch. Days sales outstanding has gone from 70 to 91 over two "
            "years as arbitration cases pile up. $368M of receivables against $1,480M of revenue is a "
            "quarter of annual sales sitting unpaid. Some of it will never be collected, and the allowance "
            "has not moved.\n\n"
            "Interest expense is $112M against reported EBITDA of $120M. The company covers its interest "
            "and nothing else. The first lien matures in 2028. There is no maintenance covenant and no "
            "immediate liquidity crisis: $58M of cash and $175M available under the ABL. This company does "
            "not fail this quarter. It fails when someone decides it should."),
        years=years,
        comps=[Comp("Listed physician staffing peer", 5.8, "Post-restructuring, cleaner balance sheet"),
               Comp("Ambulatory surgery centre operator", 11.4, "The right comp for the clinic segment"),
               Comp("Hospital operator, BB", 7.6, "Different asset intensity"),
               Comp("Precedent: staffing platform sale 2026", 6.2, "Distressed sale, arguably a floor"),
               Comp("Precedent: ASC portfolio sale 2025", 12.1, "Strategic buyer, synergies paid for")],
        asset_values=[("61 surgery centres (sum of the parts at 11x)", 1180, 1400),
                      ("Staffing contracts and platform", 180, 420),
                      ("Net collectible receivables", 240, 300),
                      ("Owned real estate", 95, 130)],
        tranches=[
            Tranche("PINE_1L", "First Lien Term Loan", 2, 1180, "S+375", 0.0805, "Mar 2028", 13, True, 60.5, 62.0,
                    note="The liquid instrument. CLO selling has been steady for two quarters."),
            Tranche("PINE_2L", "Second Lien Term Loan", 4, 300, "S+750", 0.1180, "Sep 2028", 19, True, 19.0, 23.0,
                    note="Held by four funds. Very little trades. The quote is indicative."),
        ],
        equity=Equity(shares=0.0, bid=0.0, ask=0.0, note="Privately held by Clearview Capital. Not tradeable."),
        abl_drawn=75, abl_commitment=250, trade_claims=164,
        docs=DocTerms(
            maintenance_covenant=None, covenant_headroom=None,
            repurchase_language="any_purchase",
            repurchase_quote=(
                "The Borrower or any Affiliate may purchase Term Loans at any time pursuant to an open market "
                "purchase, a Dutch auction open to all Lenders, or any other transaction permitted hereunder."),
            subordination_sacred=False,
            sacred_rights_quote=(
                "Each Lender directly and adversely affected must consent to any extension of maturity, "
                "reduction of principal or interest, or release of all or substantially all Collateral or "
                "Guarantors. For the avoidance of doubt, the incurrence of Indebtedness secured by Liens "
                "ranking senior to the Obligations shall require only Required Lender consent."),
            required_lenders=0.501,
            trapdoor=False, unrestricted_basket=150, incremental_capacity=325,
            guarantor_release="ceases_to_be_subsidiary",
            intercompany_debt_capped=True,
            blockers=[],
            # J.Crew drafted narrowly, to intellectual property alone; Chewy with the
            # third-party carve-out, which leaves an affiliate transfer caught.
            lme_blockers=[Blocker("jcrew", ("ip_only",)), Blocker("chewy", ("third_party",))],
            forum="New York",
            notes=[
                "The surgery centre subsidiaries are guarantors and their equity is pledged. They cannot "
                "simply be moved out. This is a materially better document than Calderon's.",
                "But subordination is explicitly carved out of the sacred rights, and there is $325M of "
                "incremental capacity that can be designated senior. An uptier is available.",
                "There is no maintenance covenant, so there is no trigger that forces a conversation.",
            ]),
        news=[
            NewsItem(-140, "10-Q", "Days sales outstanding reaches 91",
                     "Receivables rose to $368M. The company attributes the increase to arbitration timing "
                     "and says it expects collection over the next 12 to 18 months.", "bearish"),
            NewsItem(-112, "Wire", "Second-largest payer moves Pinewell contracts to arbitration",
                     "Roughly 14% of staffing revenue is now subject to dispute. Historical award rates in "
                     "the sector have run between 55% and 70% of billed amounts.", "bearish"),
            NewsItem(-88, "Octus", "Pinewell explores sale of surgery centre portfolio",
                     "The company has held conversations with two strategic buyers about a portion of the "
                     "ambulatory business, according to three people familiar with the matter.", "bullish"),
            NewsItem(-70, "Moody's", "Pinewell downgraded to Caa1, outlook negative",
                     "The agency cites interest coverage near 1.0x and an unaddressed 2028 maturity. CLO "
                     "managers face bucket pressure at this rating.", "bearish"),
            NewsItem(-44, "Bloomberg", "Clearview said to be weighing new money for Pinewell",
                     "Single-source report. The sponsor has written the position to zero but describes "
                     "itself as supportive.", "neutral", signal=False),
            NewsItem(-20, "Wire", "Arbitration awards running ahead of company assumptions",
                     "Three decisions in the quarter came in at 68% of billed, against the 61% the company "
                     "has been accruing. On this evidence the receivable is more collectible than feared.",
                     "bullish"),
            NewsItem(0, "8-K", "Pinewell retains Houlihan Lokey and Kirkland",
                     "The company says the engagement is to 'evaluate strategic alternatives for the capital "
                     "structure'. The first lien traded down four points on the news.", "bearish"),
            NewsItem(18, "Octus", "First lien group organises with 63%",
                     "An ad hoc group of first lien lenders has signed a cooperation agreement. The group "
                     "is described as open to all first lien holders on equal terms.", "neutral"),
            NewsItem(34, "Octus", "Group proposes equitisation, sponsor resists",
                     "The first lien group has proposed converting roughly $700M of debt to equity, leaving "
                     "the sponsor with warrants. Clearview has countered seeking a 15% equity stake.", "neutral"),
            NewsItem(52, "Wire", "Surgery centre sale process reaches second round",
                     "Two bidders remain for a 24-centre portfolio at reported multiples above 11x.", "bullish"),
            NewsItem(71, "8-K", "Restructuring support agreement signed",
                     "Holders of 81% of the first lien and the sponsor have signed an RSA contemplating a "
                     "prepackaged Chapter 11. First lien lenders receive the equity. Second lien receives "
                     "warrants struck above the plan value. Trade creditors are paid in full.", "neutral"),
        ],
        hidden=Hidden(
            path="prepack", path_label="Consensual prepackaged Chapter 11",
            narrative=(
                "Pinewell is what happens when the documents are decent and the asset is real. The first "
                "lien group could not be primed without a fight, the surgery centres could not be moved out, "
                "and the sponsor had no leverage because its equity was worthless and it would not fund. "
                "That combination produces a negotiation rather than a knife fight.\n\n"
                "The surgery centre sale process set the valuation. Two bidders cleared 11x for a 24-centre "
                "portfolio, and once that print existed nobody could argue the segment was worth a blended "
                "7x. The plan valued the company at $1,470M: roughly $1,230M for the clinics and $240M for "
                "the staffing platform.\n\n"
                "The waterfall followed. $1,470M of enterprise value plus $58M of cash, less $48M of fees "
                "and the $150M DIP, leaves $1,330M. The ABL took $75M. Of the $1,255M remaining, the first "
                "lien took $1,109M against its $1,180M claim, which is 94 cents, paid as $400M of new first "
                "lien paper and 95% of the equity. The $146M left over went to the unsecured pool, where the "
                "second lien's $300M and $164M of trade claims shared it at about 31 cents. The second lien "
                "took 30 with its warrants.\n\n"
                "The case took 51 days from filing to confirmation, which is normal for a prepack."),
            weeks_to_resolution=17,
            ev_at_resolution=1470, admin_costs=48, dip_new_money=150,
            final_prices={"PINE_1L": 94.0, "PINE_2L": 30.0},
            plan_flows=[
                ("DIP facility", "Repaid in cash at exit", 150.0),
                ("ABL revolver", "Reinstated ABL", 75.0),
                ("First Lien Term Loan", "New first lien term loan", 400.0),
                ("First Lien Term Loan", "New common equity (95%)", 709.0),
                ("Second Lien Term Loan", "New common equity (5%)", 40.0),
                ("Second Lien Term Loan", "Warrants", 50.0),
                ("Trade and other unsecured", "Cash from the unsecured pool", 52.0),
                ("Old equity", "Cancelled", 0.0),
            ],
            equity_final=0.0,
            fulcrum_id="PINE_1L",
            lesson=(
                "The sum of the parts was the whole analysis. Consolidated EBITDA of $120M at a 7x blended "
                "multiple gives $840M and wipes out the second lien. Valuing the surgery centres at an "
                "ambulatory multiple and the staffing business at close to nothing gives $1,470M and puts "
                "the second lien in the money at 30. Both were defensible on the day. The segment disclosure "
                "was in the 10-K, and the market was quoting the second lien at 21 because most people were "
                "using the consolidated number."),
        ),
        teaches=["Sum-of-the-parts valuation when segments deserve different multiples",
                 "Receivables quality as the central earnings-quality question",
                 "Reading a prepackaged Chapter 11 and why consensual deals happen",
                 "How a J.Crew blocker and a guarantor-release blocker change the outcome",
                 "Second lien as an option on the valuation fight"],
    )


# =============================================================================== 3
def northwind() -> Situation:
    years = [build_year(y) for y in [
        YearInput("FY25", 1180, 0.284, 0.126, da=82, interest=44, tax_rate=0.25, capex=71, delta_nwc=-14,
                  addbacks=[("Turnaround maintenance", 8, 0.9)],
                  cash=102, receivables=148, inventory=196, payables=131, ppe=720, intangibles=145,
                  rent=12, lease_liability=58),
        YearInput("FY26", 962, 0.231, 0.148, da=84, interest=48, tax_rate=0.25, capex=64, delta_nwc=-32,
                  addbacks=[("Turnaround maintenance", 11, 0.9), ("Idle capacity costs", 9, 0.6)],
                  cash=88, receivables=121, inventory=172, payables=112, ppe=700, intangibles=145,
                  rent=12, lease_liability=52),
        YearInput("LTM Jan-27", 890, 0.198, 0.158, da=85, interest=51, tax_rate=0.25, capex=58, delta_nwc=-26,
                  addbacks=[("Turnaround maintenance", 9, 0.9), ("Idle capacity costs", 14, 0.55),
                            ("Mid-cycle margin normalisation", 32, 0.2)],
                  cash=79, receivables=108, inventory=161, payables=114, ppe=673, intangibles=145,
                  rent=12, lease_liability=47),
    ]]
    return Situation(
        id="NRTH", name="Northwind Chemicals", sector="Commodity chemicals", stage="Cyclical trough",
        as_of="January 2027", difficulty=4,
        one_liner="A commodity producer at the bottom of its cycle, where the ratios look like a default.",
        why_capital=(
            "Northwind is not raising anything and does not need to. Its bonds trade at 67 because the "
            "trailing numbers look like a company in trouble: 10.1x leverage, 1.4x interest coverage, two "
            "years of falling revenue. The sellers are index funds tracking downgrades and a few credit funds "
            "that mark to trailing EBITDA.\n\n"
            "The question is whether trailing EBITDA is the right denominator for a business whose earnings "
            "move with a commodity spread that has a forty-year history of mean reversion."),
        sources_uses=[("Senior secured notes (2022)", 420, 0.0), ("Senior unsecured notes (2022)", 200, 0.0),
                      ("Refinance 2017 notes", 0.0, 540), ("Capacity expansion", 0.0, 60),
                      ("Fees", 0.0, 20)],
        industry=(
            "Northwind makes two intermediate chemicals used in coatings and adhesives. The base product is "
            "a commodity: buyers switch on price, and the only durable advantage is being low on the industry "
            "cost curve. Margins are the spread between the product price and the feedstock, and that spread "
            "is violently cyclical. Over the last forty years it has traded between $180 and $620 a tonne, "
            "averaging about $380. It is currently $214.\n\n"
            "Two things drive the recovery in these cycles, and both are visible. First, high-cost capacity "
            "shuts: three plants in Europe have announced closures in the last nine months, representing "
            "about 6% of global supply. Second, no new capacity gets financed at trough prices, so the "
            "supply response to the next demand upturn is slow. The industry has had four of these cycles "
            "since 1990, and the trough has lasted between five and eleven quarters. This one is in its "
            "seventh quarter."
            "\n\nFeedstock is the other half of the spread. North American producers buy feedstock priced "
            "off natural gas liquids, which has been cheap relative to the oil-based feedstock most of "
            "the world uses, and that gap is why the lowest-cost plants in the industry sit on the Gulf "
            "Coast. When it narrows, the advantage narrows with it."
            "\n\nDemand comes from coatings, adhesives and sealants, which follow construction, vehicle "
            "production and general industrial activity. Volume falls by a few per cent in a downturn and"
            " recovers with the economy; the price falls much further, because the plants keep running "
            "and the product has to clear."
            "\n\nThe figures that lead this industry are the spread itself, industry operating rates, "
            "announced closures and new capacity under construction, and inventory held by distributors. "
            "Distributors run their stocks down in a downturn and rebuild them in the recovery, which "
            "exaggerates both."
            "\n\nWhen a producer like this fails, lenders recover on the plants, the land and the permits, "
            "and a low-cost plant has a buyer at almost any point in the cycle."),
        business=(
            "Northwind operates three plants. The Gulf Coast facility is genuinely advantaged: it sits on a "
            "pipeline with feedstock costs in the lowest quartile globally, runs at 94% utilisation even in "
            "this market, and would be the last plant in the industry to shut. The other two are mid-cost "
            "and are currently running at 61% and 54%.\n\n"
            "Replacement cost for the Gulf Coast plant alone is north of $900M and it would take five years "
            "to permit and build. This matters for the valuation: at the trough, an EBITDA multiple tells "
            "you almost nothing, and asset value tells you a great deal."
            "\n\nThe 10-K reports two segments. Base chemicals produced $587M of revenue in the last twelve "
            "months at a 5% segment margin; specialty intermediates produced $303M at 11%, because those "
            "grades are formulated to customer specifications and sold on contracts that pass feedstock "
            "costs through. Corporate costs of $26M are not allocated. Both segments run through the same"
            " three plants."
            "\n\nRevenue has fallen from $1,180M to $890M in two years and reported EBITDA from $186M to "
            "$36M. That is operating leverage at the bottom of a cycle: volume held up far better than "
            "price, and the plants cost almost the same to run either way."
            "\n\nThe response has been sensible. Capital spending is down from $71M to $58M, below "
            "depreciation of $85M, without skipping the scheduled maintenance turnarounds. Free cash flow"
            " is negative after $51M of interest, and liquidity rests on $79M of cash and an undrawn "
            "$135M revolver. The revolver carries a springing leverage test that applies only once more "
            "than 35% of it is drawn, so drawing it is itself a decision with consequences."
            "\n\nNothing in the debt matures before April 2030, when the $420M of senior secured notes fall "
            "due; the $200M of senior notes follow in October 2031."),
        management=(
            "The management team has run this company through two previous cycles and did not do anything "
            "foolish at the top. The 2022 refinancing pushed maturities to 2030 and 2031 before the market "
            "turned, which is the single most important decision in this file. They cut capex to maintenance "
            "immediately, released working capital as volumes fell, and have not cut the maintenance "
            "turnarounds, which would have borrowed earnings from the future."
            "\n\nTheir public commentary has been consistent through the downturn. They describe the trough "
            "as a trough, give guidance on volume rather than margin, and have not introduced new add-"
            "backs to manage the narrative. The add-backs that exist are modest and explained: turnaround"
            " maintenance, idle capacity at the two mid-cost plants, and a 'mid-cycle margin "
            "normalisation' that is management's view of where the spread will settle. The last is an "
            "opinion rather than an adjustment, and it is labelled as one."
            "\n\nThe company is listed and widely held, with no controlling sponsor. That changes the "
            "dynamics of any negotiation: there is no private equity owner looking for a liability "
            "management exercise, and the board has no reason to do anything except carry the business "
            "through the cycle."
            "\n\nManagement owns shares bought in the market as well as granted equity, so their interests "
            "sit closer to the equity's than to the lenders'. In a cyclical trough that is not a problem."
            " It becomes one only if the trough outlasts the liquidity."
            "\n\nThe questions worth asking on the management call are about time and money: how many "
            "quarters at current spreads the balance sheet can fund without drawing the revolver past its"
            " covenant trigger, which of the two mid-cost plants would be idled first, and what "
            "restarting it would cost."
            "\n\nA team that has been right through two cycles has earned the benefit of the doubt on its "
            "forecasts, though not on the timing of the recovery, which nobody controls."),
        risk_flags={"Secular decline": 1, "Competitive dynamic": 3, "Cyclicality": 5, "Regulation": 2,
                    "Customer concentration": 2, "Product concentration": 4, "Fad or fashion": 1,
                    "Commodity exposure": 5},
        situation=(
            "Reported EBITDA for the last twelve months is $36M, against $187M in FY24. Leverage on that "
            "number is 15.6x gross. Management reports $91M adjusted, which includes a $32M 'mid-cycle margin "
            "normalisation' that is not a permitted add-back under any definition and which you should ignore "
            "on principle, even though the underlying point it makes is correct.\n\n"
            "The things that keep this company alive: no maturity until 2030, a maintenance covenant that is "
            "springing only on the undrawn revolver, $214M of liquidity, and working capital that releases "
            "cash as volumes fall. Free cash flow was negative $18M in the trough year, which for a company "
            "of this size is close to nothing.\n\n"
            "The thing that would kill it: a trough lasting another three years, or a feedstock shock that "
            "inverts the Gulf Coast advantage."),
        years=years,
        comps=[Comp("Diversified chemical major, BBB", 8.4, "Mid-cycle multiple on mid-cycle earnings"),
               Comp("Commodity chemical peer, BB-", 6.9, "Also at trough; multiple is on trailing"),
               Comp("Specialty chemical, BB+", 10.2, "Not comparable: different margin structure"),
               Comp("Precedent: Gulf plant sale 2024", 7.8, "Mid-cycle EBITDA basis, strategic buyer"),
               Comp("Precedent: distressed chemical sale 2023", 5.1, "Trough sale, forced seller")],
        asset_values=[("Gulf Coast plant (replacement cost basis)", 760, 980),
                      ("Two mid-cost plants", 180, 310),
                      ("Working capital at liquidation", 150, 195),
                      ("Land and permits", 40, 70)],
        tranches=[
            Tranche("NRTH_SN", "6.75% Senior Secured Notes", 3, 420, "6.75%", 0.0675, "Apr 2030", 39, True,
                    79.0, 80.5, note="First lien on all three plants. The 2022 refinancing was well timed."),
            Tranche("NRTH_UN", "8.00% Senior Notes", 5, 200, "8.00%", 0.0800, "Oct 2031", 57, False, 66.0, 68.0,
                    note="Index selling on the downgrade. The most sensitive instrument to the cycle."),
        ],
        equity=Equity(shares=112.0, bid=3.05, ask=3.14,
                      note="Listed. Down 71% from the 2024 peak. Borrow is cheap and plentiful at 1.5%."),
        abl_drawn=0, abl_commitment=135, trade_claims=94,
        docs=DocTerms(
            maintenance_covenant="Springing first lien net leverage <= 5.50x, tested only when the revolver "
                                 "is more than 35% drawn",
            covenant_headroom=None,
            repurchase_language="dutch_auction_only",
            repurchase_quote=(
                "The Issuer may repurchase Notes only (i) in the open market, (ii) through a tender offer "
                "made to all Holders on identical terms, or (iii) pursuant to a Dutch auction conducted on "
                "a pro rata basis among all Holders."),
            subordination_sacred=True,
            sacred_rights_quote=(
                "No amendment, waiver or consent shall, without the consent of each Holder affected thereby, "
                "subordinate the Liens securing the Notes or the Obligations in right of payment to any other "
                "Indebtedness, or release any material portion of the Collateral."),
            required_lenders=0.6667,
            trapdoor=False, unrestricted_basket=60, incremental_capacity=85,
            guarantor_release="ceases_to_be_subsidiary",
            intercompany_debt_capped=True,
            blockers=["Secured intercompany debt prohibited, which blocks double-dip structures"],
            # The single $60M basket is an Envision blocker; the sacred subordination right
            # reaches the waterfall too, which is the Serta form.
            lme_blockers=[Blocker("serta_uptier"), Blocker("jcrew"), Blocker("envision")],
            forum="New York",
            notes=[
                "This is a strong document. A bond indenture with sacred-rights subordination protection, "
                "a two-thirds amendment threshold and small baskets. There is no realistic LME here.",
                "The springing covenant only tests when the revolver is drawn, and the revolver is undrawn.",
                "No maturity before April 2030 gives the company at least three years of runway.",
            ]),
        news=[
            NewsItem(-160, "Wire", "Product spreads hit a fourteen-year low of $198 per tonne",
                     "The spread has now been below $250 for seven consecutive quarters, the second-longest "
                     "stretch on record.", "bearish"),
            NewsItem(-134, "S&P", "Northwind downgraded to B-, outlook stable",
                     "The agency cites trough leverage above 15x but notes the absence of near-term "
                     "maturities and adequate liquidity.", "bearish"),
            NewsItem(-98, "Wire", "European producer announces closure of two plants",
                     "Approximately 4% of global capacity will exit by the end of next year. Management of "
                     "the closing producer cited structurally higher energy costs.", "bullish"),
            NewsItem(-76, "10-Q", "Working capital release offsets operating losses",
                     "Inventory and receivables released $26M in the quarter. Free cash flow was negative "
                     "$4M despite an operating loss.", "neutral"),
            NewsItem(-55, "Wire", "Third closure announced, bringing capacity exits to 6%",
                     "A second European producer will idle a plant permanently. Industry utilisation is "
                     "projected to rise above 84% next year on unchanged demand.", "bullish"),
            NewsItem(-30, "Bloomberg", "Northwind said to have approached lenders about a waiver",
                     "Single-source report. The company has no financial maintenance covenant in effect and "
                     "a spokesperson called the report 'inaccurate'.", "bearish", signal=False),
            NewsItem(-12, "Wire", "Spreads tick up to $214 as restocking begins",
                     "Distributors report the first inventory build in six quarters. One trade publication "
                     "describes the move as 'the first genuine sign of a floor'.", "bullish"),
            NewsItem(0, "10-K", "Full year results: reported EBITDA $36M",
                     "Management guides to 'mid-cycle normalisation over the medium term' and reports $91M "
                     "of adjusted EBITDA including a $32M normalisation adjustment.", "neutral"),
            NewsItem(26, "Wire", "Spreads reach $268 as Asian demand recovers",
                     "Two quarters of consecutive improvement. Utilisation at Northwind's mid-cost plants "
                     "has risen to 71% and 66%.", "bullish"),
            NewsItem(58, "8-K", "Q1 EBITDA of $31M, ahead of consensus",
                     "A single quarter annualising above $120M. The company restored its capex programme "
                     "at the Gulf Coast facility.", "bullish"),
            NewsItem(84, "Wire", "Spreads at $341, approaching the long-run average",
                     "Industry utilisation above 86%. Two analysts upgrade the sector.", "bullish"),
            NewsItem(112, "Moody's", "Northwind upgraded to B2, outlook positive",
                     "The agency cites trailing leverage falling below 5x and expects further improvement.",
                     "bullish"),
        ],
        hidden=Hidden(
            path="recovers", path_label="Cycle turns, no restructuring",
            narrative=(
                "Nothing happened. That is the point of this case.\n\n"
                "The spread bottomed at $198, three quarters after the capacity closures were announced, and "
                "recovered to $341 within a year. EBITDA went from $36M trailing to an $140M run rate. "
                "Leverage went from 15.6x to 4.1x without a single dollar of debt being repaid, because the "
                "denominator moved. The secured notes went from 79 to 101 and the unsecured from 67 to 99.\n\n"
                "Anyone who shorted this on the trailing ratios lost money, and anyone who bought the "
                "unsecured notes at 67 made 48% plus two years of 8% coupons. The company never breached a "
                "covenant, never drew the revolver, and never had a maturity to address."),
            weeks_to_resolution=26,
            ev_at_resolution=1180, admin_costs=0, dip_new_money=0,
            final_prices={"NRTH_SN": 101.0, "NRTH_UN": 99.0},
            equity_final=7.85,
            fulcrum_id="",
            lesson=(
                "Distressed is not the same as defaulted, and trailing EBITDA is the wrong denominator for "
                "a cyclical. Everything that mattered here was knowable: maturities in 2030 and 2031, an "
                "undrawn revolver, a covenant that could not be tripped, a plant in the lowest cost quartile, "
                "and six percent of industry supply announcing closure. The ratios screamed default and the "
                "structure made default nearly impossible.\n\n"
                "The discipline this case teaches is to normalise. Mid-cycle EBITDA of roughly $150M against "
                "$620M of debt is 4.1x on a business with a long-lived, low-cost asset. The $32M "
                "normalisation add-back management reported was intellectually dishonest as an add-back and "
                "directionally correct as an observation, which is the kind of thing you have to be able to "
                "hold in your head at the same time."),
        ),
        teaches=["Normalising earnings through a commodity cycle",
                 "Replacement cost and position on the cost curve as the real valuation anchor",
                 "Why a strong indenture with sacred-rights protection removes LME risk entirely",
                 "Reading supply-side capacity closures as the turn signal",
                 "The danger of shorting a cyclical at the trough on trailing ratios"],
    )
