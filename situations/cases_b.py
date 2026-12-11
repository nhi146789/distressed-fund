"""Cases 4-6: Halcyon Software, Meridian Freight, Tamarind Energy.

Every company here is fictional. The mechanics, the document language and the
outcome statistics are drawn from real market practice.
"""
from __future__ import annotations

from situations.model import (Comp, DocTerms, Equity, Hidden, NewsItem, Situation, Tranche, YearInput,
                              build_year)


# =============================================================================== 4
def halcyon() -> Situation:
    years = [build_year(y) for y in [
        YearInput("FY25", 498, 0.781, 0.612, da=112, interest=92, tax_rate=0.25, capex=9, delta_nwc=-11,
                  addbacks=[("Sponsor monitoring fee", 8, 0.6), ("Stock compensation", 34, 0.2),
                            ("Acquisition costs", 14, 0.7)],
                  cash=74, receivables=118, inventory=0, payables=41, ppe=38, intangibles=1680,
                  rent=14, lease_liability=61),
        YearInput("FY26", 521, 0.774, 0.618, da=118, interest=104, tax_rate=0.25, capex=8, delta_nwc=-6,
                  addbacks=[("Sponsor monitoring fee", 8, 0.6), ("Stock compensation", 38, 0.2),
                            ("Acquisition costs", 11, 0.7), ("Run-rate cost actions", 19, 0.25)],
                  cash=58, receivables=109, inventory=0, payables=38, ppe=35, intangibles=1680,
                  rent=14, lease_liability=55),
        YearInput("LTM Apr-27", 540, 0.768, 0.629, da=124, interest=118, tax_rate=0.25, capex=7, delta_nwc=-4,
                  addbacks=[("Sponsor monitoring fee", 8, 0.55), ("Stock compensation", 41, 0.15),
                            ("Acquisition costs", 6, 0.6), ("Run-rate cost actions", 27, 0.2),
                            ("Capitalised development", 31, 0.05)],
                  cash=41, receivables=102, inventory=0, payables=35, ppe=33, intangibles=1680,
                  rent=14, lease_liability=49),
    ]]
    return Situation(
        id="HALC", name="Halcyon Software Group", sector="Enterprise software", stage="Pre-LME",
        as_of="April 2027", difficulty=5,
        one_liner="A sponsor-owned software LBO at 9.8x with the loosest documents in the market.",
        why_capital=(
            "Halcyon was bought by Stanmore Equity in 2021 at 18x adjusted EBITDA, funded with a $1,250M "
            "unitranche that has since amortised to $1,150M. The thesis was price increases on a sticky "
            "installed base and a bolt-on acquisition programme. Revenue has grown 4% a year since, which is "
            "not bad and is nowhere near enough to service the debt.\n\n"
            "The loan trades at 72. Two of the largest holders have been building positions since the mid-60s "
            "and are not trading. That by itself tells you something: when the biggest holders stop selling a "
            "distressed loan, they are usually organising."),
        sources_uses=[("Unitranche term loan", 1250, 0.0), ("Sponsor equity", 740, 0.0),
                      ("Purchase of Halcyon", 0.0, 1890), ("Fees and expenses", 0.0, 100)],
        industry=(
            "Enterprise software of this kind is a genuinely good business and that is exactly why it ends "
            "up over-levered. Gross retention above 90% and gross margins near 80% persuade lenders to "
            "advance at multiples that would be absurd anywhere else. The credit risk is not that the "
            "business disappears. It is that the business grows at 4% while the debt costs 10%.\n\n"
            "The competitive picture is stable. Halcyon's product is embedded in customer workflows and "
            "switching costs are high. There is no new entrant eating the installed base. There is also no "
            "scenario in which this business grows into its capital structure."
            "\n\nHow a business like this makes money. Customers sign multi-year subscriptions, usually "
            "invoiced annually in advance, for software that sits inside their compliance and reporting "
            "processes. Replacing it means re-validating those processes with regulators and auditors, "
            "which is why customers rarely leave over price alone. Growth comes from selling more modules"
            " and seats to existing customers and from price increases at renewal; new customers are "
            "expensive to win and slow to sign."
            "\n\nThe figures that lead this industry are annual recurring revenue, gross and net revenue "
            "retention, the cost of acquiring a customer, and the length of the sales cycle. Revenue in "
            "the income statement lags all of them, because subscription revenue is recognised over the "
            "contract term."
            "\n\nMid-market financial institutions are a steady customer base. They consolidate slowly, "
            "through mergers between banks and credit unions, and each merger can remove a customer when "
            "the two institutions run different systems."
            "\n\nLenders to software companies have learned to lend against recurring revenue rather than "
            "EBITDA, and the documents written in the easy years reflect it: covenant-light terms, "
            "generous EBITDA definitions and wide baskets. When a software company fails there is nothing"
            " tangible to sell. The value is the customer base, and it holds only as long as the product "
            "keeps being supported."),
        business=(
            "Halcyon sells compliance and workflow software to mid-market financial institutions. 2,100 "
            "customers, average contract value $257k, gross retention 91% and net retention 104%. Revenue "
            "is 86% recurring. The product is good and the engineering organisation is intact.\n\n"
            "The number to interrogate is capitalised development. $31M of engineering spend went to the "
            "balance sheet rather than the income statement this year, up from $12M two years ago, while "
            "headcount in engineering was flat. That is not a capex decision. That is an EBITDA decision."
            "\n\nThe segment note splits $540M of revenue into subscription, $464M at a 19% segment margin, "
            "and services and licence, $76M at 5%. Corporate costs of $17M are not allocated. "
            "Subscription is the business; services exist to implement it."
            "\n\nReported EBITDA is $75M, down from $84M two years ago even as revenue grew from $498M to "
            "$540M. Management's adjusted figure is $188M, built from five add-backs worth $113M: stock "
            "compensation, capitalised development, run-rate cost actions, a sponsor monitoring fee and "
            "acquisition costs. The gap between those two numbers is most of Step 3 for this company."
            "\n\nDepreciation and amortisation is $124M, much of it amortisation of acquired intangibles and"
            " of development capitalised in earlier years. That is why the income statement and the cash "
            "flow statement tell different stories, and why free cash flow, negative $46M in the last "
            "twelve months after $118M of interest, is the figure to anchor on."
            "\n\nThe capital structure is simple: a $1,150M unitranche term loan due June 2029 and a $140M "
            "revolver, of which $70M is drawn. One loan and one lender group means one negotiation, and "
            "it also means that whoever controls a majority of that loan controls what the document "
            "allows."
            "\n\nCustomer count, contract value and retention are disclosed in the 10-K's business section; "
            "the 10-Qs show whether net retention has started to slip since the price increases took "
            "effect."),
        management=(
            "The founder-CEO left in 2025 after disagreeing with the sponsor about pricing. The replacement "
            "is a career software executive who has done what sponsors hire such people to do: raised prices "
            "11% on renewal, cut sales and marketing from 34% to 28% of revenue, and capitalised more "
            "development. Net retention has held so far, which is the thing to watch, because the first sign "
            "that the price increases have gone too far will appear there before it appears in revenue.\n\n"
            "Stanmore Equity is the relevant actor in this file, not management. Stanmore has done two "
            "liability management transactions in other portfolio companies in the last three years. Both "
            "primed non-participating lenders. This is a sponsor with a track record and a playbook."
            "\n\nThe chief financial officer joined with the new chief executive and built the adjusted "
            "EBITDA bridge the lenders now receive. It has grown from $56M of add-backs two years ago to "
            "$113M in the last twelve months, faster than any operating change would explain. The largest"
            " single item is stock compensation, a real cost paid in a different currency."
            " The most contentious is capitalised development, which Step 3 should read alongside the"
            " balance sheet and the flat engineering headcount."
            "\n\nThe board is controlled by Stanmore, with two independent directors. Lenders should assume "
            "Stanmore will talk to the largest holders first, and that holders who are not in the room "
            "will see the terms only when they are announced."
            "\n\nManagement's equity sits behind $1,150M of debt and is worth little at current prices, so "
            "their incentives depend on what Stanmore decides."
            "\n\nThe questions to put on the management call are about the price increases and the cost "
            "cuts: how many customers have been through a renewal at the new price, what net retention "
            "looks like for that group alone, and how much of the cut in sales and marketing came from "
            "the team that wins new customers."),
        risk_flags={"Secular decline": 1, "Competitive dynamic": 2, "Cyclicality": 2, "Regulation": 2,
                    "Customer concentration": 2, "Product concentration": 3, "Fad or fashion": 1,
                    "Commodity exposure": 1},
        situation=(
            "Reported EBITDA is $75M. Management reports $188M adjusted. The gap is the largest in this "
            "library and most of it is defensible only in the loosest sense: $41M of stock compensation, "
            "$31M of capitalised development that is really an operating cost, $27M of 'run-rate cost "
            "actions' not yet taken, and an $8M fee paid to the sponsor for existing.\n\n"
            "On reported EBITDA, leverage is 14.8x. On management's number, 5.9x. On a defensible number "
            "of roughly $108M, it is 10.3x. Interest expense is $118M against $75M of reported EBITDA. The "
            "company does not cover its interest and is funding the shortfall from the revolver.\n\n"
            "Liquidity is $111M and falling by roughly $20M a quarter. The maturity is not until 2029, so "
            "this is not a maturity problem. It is a cash problem with about five quarters on the clock, "
            "which is exactly the window in which a sponsor with capacity and a loose credit agreement does "
            "something creative."),
        years=years,
        comps=[Comp("Listed vertical SaaS, growing 12%", 14.2, "Growth and leverage are not comparable"),
               Comp("Mature compliance software, BB", 9.8, "The nearest public analogue"),
               Comp("Precedent: compliance platform sale 2026", 11.4, "Strategic buyer, 8% growth"),
               Comp("Precedent: distressed software sale 2025", 6.9, "Lender-led sale after a restructuring"),
               Comp("Precedent: take-private 2024", 12.6, "Peak of the cycle")],
        asset_values=[("Customer contracts and installed base", 720, 960),
                      ("Source code and IP", 180, 300),
                      ("Receivables", 120, 138),
                      ("Everything else", 10, 25)],
        tranches=[
            Tranche("HALC_TL", "Unitranche Term Loan", 2, 1150, "S+575", 0.1005, "Jun 2029", 26, True,
                    71.0, 73.0,
                    note="A single tranche. Two holders have roughly 31% between them and have stopped selling."),
        ],
        equity=Equity(shares=0.0, bid=0.0, ask=0.0, note="Stanmore Equity owns 100%. Not tradeable."),
        abl_drawn=70, abl_commitment=140, trade_claims=48,
        docs=DocTerms(
            maintenance_covenant=None, covenant_headroom=None,
            repurchase_language="open_market",
            repurchase_quote=(
                "The Borrower may purchase Term Loans from individual Lenders on a non-pro rata basis "
                "pursuant to open market purchases, or pursuant to a Dutch auction open to all Lenders, in "
                "each case notwithstanding the requirements of Section 2.18."),
            subordination_sacred=False,
            sacred_rights_quote=(
                "Amendments require the consent of Lenders holding more than 50% of the Term Loans, except "
                "that each directly and adversely affected Lender must consent to an extension of maturity, "
                "a reduction in principal or interest, or a release of all or substantially all Collateral."),
            required_lenders=0.501,
            trapdoor=True, unrestricted_basket=280, incremental_capacity=400,
            guarantor_release="ceases_to_be_wholly_owned",
            intercompany_debt_capped=False,
            blockers=[],
            forum="Fifth Circuit",
            notes=[
                "This is the Serta fact pattern. The repurchase exception says 'open market purchases', "
                "and the Fifth Circuit held in 2024 that an open market purchase means a purchase on the "
                "secondary market, not a privately negotiated exchange with a hand-picked majority.",
                "Subordination is not a sacred right, so a bare majority can approve priming debt.",
                "$400M of incremental capacity can be designated senior to the existing loan.",
                "Section 2.18 shares payments pro rata among all Term Lenders, whatever the maturity of "
                "their loans, so lenders who agree to extend stay in the class they must share with. The "
                "extend-and-exchange that replaced the Serta form in 2025 is shut here, which leaves the "
                "sponsor the open market purchase route and its litigation risk.",
                "Credit agreement is governed by New York law but the company is headquartered in Texas, "
                "so a bankruptcy case would most likely be filed in the Southern District of Texas and "
                "appeals would run to the Fifth Circuit.",
            ]),
        news=[
            NewsItem(-150, "10-K", "FY26 results: revenue +3.6%, adjusted EBITDA $188M",
                     "Reported EBITDA was $75M. The reconciliation adds back $41M of stock compensation, "
                     "$31M of capitalised development, $27M of unrealised cost actions and an $8M sponsor fee.",
                     "bearish"),
            NewsItem(-128, "Bloomberg", "Halcyon loan quoted below 70 for the first time",
                     "A $40M block traded at 68.5. Dealers report two large holders bidding rather than "
                     "offering.", "neutral"),
            NewsItem(-104, "Wire", "Net revenue retention holds at 104%",
                     "The price increases have not yet produced churn. One sell-side analyst calls this "
                     "'the single most important number in the credit'.", "bullish"),
            NewsItem(-82, "Covenant Review", "Halcyon documents among the weakest outstanding",
                     "The note flags an 'open market purchase' exception, absent subordination protection, "
                     "a $280M unrestricted subsidiary basket, an open trapdoor and $400M of incremental "
                     "capacity. It concludes that 'virtually every known liability management structure is "
                     "available to this borrower'.", "bearish"),
            NewsItem(-60, "Octus", "Stanmore Equity hires restructuring counsel for Halcyon",
                     "The sponsor, not the company, has retained counsel. Three people familiar describe "
                     "the mandate as 'evaluating capital structure options'.", "bearish"),
            NewsItem(-38, "Octus", "Lender group forms, roughly 54% signed",
                     "An ad hoc group has signed a cooperation agreement and retained counsel. The "
                     "agreement is described as closed, limited to the holders needed to reach a majority, "
                     "with a steering committee premium.", "neutral"),
            NewsItem(-20, "Bloomberg", "Halcyon said to have received a rescue financing proposal",
                     "Single-source report describing a $250M new money proposal from an unnamed third "
                     "party. Two people familiar dispute that any third party is involved.",
                     "neutral", signal=False),
            NewsItem(0, "Wire", "Liquidity reported at $111M",
                     "Quarterly filing shows $41M of cash and $70M drawn on the $140M revolver. Cash burn "
                     "was $19M in the quarter.", "bearish"),
            NewsItem(22, "Octus", "Group and sponsor negotiating a priming transaction",
                     "The cooperation agreement group and Stanmore are discussing $300M of new money "
                     "ranking ahead of the existing loan, with an exchange available only to group members. "
                     "Lenders outside the group have not been contacted.", "bearish"),
            NewsItem(41, "8-K", "Halcyon completes super-priority financing and exchange",
                     "The company amended the credit agreement with 54% consent to permit super-priority "
                     "debt, funded $300M of new first-out money from group members, and exchanged the "
                     "group's existing loans into second-out paper at 88 cents. Non-participating loans "
                     "remain outstanding, stripped of covenants and ranking third.", "bearish"),
            NewsItem(55, "Wire", "Excluded lenders sue in the Southern District of Texas",
                     "Holders of 46% of the original loan allege breach of the pro rata sharing provision, "
                     "arguing the transaction was not an open market purchase within the meaning of the "
                     "credit agreement.", "neutral"),
            NewsItem(96, "Docket", "Halcyon files prearranged Chapter 11",
                     "Fourteen months after the exchange. The plan gives first-out and second-out lenders "
                     "the equity. The excluded lenders' claims are disputed and their adversary proceeding "
                     "is pending.", "bearish"),
        ],
        hidden=Hidden(
            path="uptier", path_label="Non-pro-rata uptier, then litigation in the Fifth Circuit",
            narrative=(
                "The sponsor did exactly what its documents permitted and its track record predicted. A "
                "closed cooperation agreement assembled 54%, which was enough, and the 46% left outside were "
                "never contacted. The amendment permitted super-priority debt with Required Lender consent "
                "because subordination was not a sacred right. $300M of new money came in first-out, the "
                "group exchanged into second-out at 88, and the non-participating loans were left third in "
                "line with their covenants stripped.\n\n"
                "On the day of the exchange the participants were marked at 88 and the excluded at 22. That "
                "gap is what everyone remembers about these transactions, and it is the wrong thing to "
                "remember.\n\n"
                "Fourteen months later the company filed anyway, which is the normal outcome: roughly 40% of "
                "coercive liability management transactions are in bankruptcy within a year and 71% within "
                "three. The exchange had not reduced the debt by a dollar. It had only reordered it, and "
                "added $300M of new money ranking ahead of everyone.\n\n"
                "Here is the arithmetic nobody in the cooperation agreement did. The enterprise was worth "
                "$880M. Take off $62M of professional fees, repay the $300M of first-out new money in full, "
                "and clear the $70M ABL, and $448M remains against $1,150M of original term loan. That is "
                "39 cents in aggregate, and no amount of document engineering changes it. The exchange "
                "decided who got the 39 cents, not how large it was.\n\n"
                "Then the forum mattered. The credit agreement said 'open market purchases', and the Fifth "
                "Circuit had already held in Serta that those words mean a purchase on the secondary market, "
                "not a privately negotiated exchange with a hand-picked majority. The excluded lenders won, "
                "and damages were measured by the pro rata sharing provision, which requires a lender "
                "receiving a disproportionate payment to buy participations at face value. Roughly $170M "
                "moved from the participants to the excluded. The judgment narrowed the gap between "
                "the two; it did not close it, and thirteen points is about what a non-pro-rata "
                "exchange leaves between the lenders inside the room and the lenders outside it.\n\n"
                "Participants finished at 45. Excluded finished at 32. Both had bought or held at 72."),
            weeks_to_resolution=39,
            ev_at_resolution=880, admin_costs=62, dip_new_money=300,
            final_prices={"HALC_TL": 39.0},
            equity_final=0.0,
            fulcrum_id="HALC_TL",
            # 54% at 45 and 46% at 32 is the 39 cents above: the exchange divides the pool,
            # it does not enlarge it. A 13-point gap sits inside the 11-15 points observed
            # between in-group and out-group in real non-pro-rata exchanges (CLAUDE.md §7).
            participated_bonus={"HALC_TL": 45.0},
            excluded_penalty={"HALC_TL": 32.0},
            plan_flows=[
                ("First-out new money", "Repaid in full", 300.0),
                ("ABL revolver", "Reinstated ABL", 70.0),
                ("Unitranche Term Loan", "New common equity", 448.0),
                ("Sponsor equity", "Cancelled", 0.0),
            ],
            lesson=(
                "The whole industry argument about uptiers is a fight over the division of a pool, and this "
                "case is built to make you see the pool first. $880M of enterprise value against $1,150M of "
                "term loan, behind $300M of new money and $70M of ABL, is 39 cents however it is sliced. "
                "Joining the group was worth six points. Being excluded cost seven. Buying the loan at 72 "
                "cost more than a third of your money inside the group and more than half outside it.\n\n"
                "The trade in this situation was not which side of the cooperation agreement to be on. It "
                "was not to own it at 72 at all, and if you had conviction, to be short. The signals were "
                "all in the file before the exchange: reported EBITDA of $75M against $118M of interest, "
                "$188M of adjusted EBITDA that no honest analyst could defend, five quarters of liquidity, "
                "a sponsor with two priming transactions already behind it, and a published note saying "
                "every known liability management structure was available to this borrower.\n\n"
                "The secondary lesson is that a closed cooperation agreement is not a safe harbour. The "
                "participants took litigation risk they did not price, in a circuit that had already ruled "
                "against the exact language in their own credit agreement. Had the loan carried the Mitel "
                "wording, 'purchase by way of assignment at any time', which New York's Appellate Division "
                "upheld, the excluded lenders would have stayed at 22 and the participants would have kept "
                "their 72. Four words in Section 2.18, and the circuit the case lands in, were worth thirty "
                "points."),
        ),
        teaches=["Uptier and priming mechanics, and the Serta fact pattern",
                 "Cooperation agreements: open, closed and tiered, and what each is worth",
                 "Why the exact words of the repurchase exception decide the outcome",
                 "Litigation risk as a real position risk for participating lenders",
                 "Capitalised development and stock compensation as EBITDA manipulation",
                 "Why most coercive LMEs end in bankruptcy anyway"],
    )


# =============================================================================== 5
def meridian() -> Situation:
    years = [build_year(y) for y in [
        YearInput("FY25", 1420, 0.186, 0.082, da=104, interest=78, tax_rate=0.25, capex=96, delta_nwc=14,
                  addbacks=[("Network reconfiguration", 11, 0.8)],
                  cash=84, receivables=186, inventory=24, payables=142, ppe=880, intangibles=210,
                  rent=92, lease_liability=430),
        YearInput("FY26", 1310, 0.162, 0.089, da=108, interest=86, tax_rate=0.25, capex=72, delta_nwc=-8,
                  addbacks=[("Network reconfiguration", 16, 0.7), ("Terminal closures", 12, 0.85)],
                  cash=62, receivables=168, inventory=22, payables=130, ppe=845, intangibles=210,
                  rent=90, lease_liability=408),
        YearInput("LTM Mar-27", 1250, 0.148, 0.094, da=110, interest=94, tax_rate=0.25, capex=54, delta_nwc=-22,
                  addbacks=[("Network reconfiguration", 14, 0.6), ("Terminal closures", 18, 0.8),
                            ("Restructuring professional fees", 26, 0.9)],
                  cash=118, receivables=151, inventory=20, payables=133, ppe=802, intangibles=210,
                  rent=88, lease_liability=385),
    ]]
    return Situation(
        id="MERI", name="Meridian Freight Systems", sector="Transportation and logistics", stage="In Chapter 11",
        as_of="March 2027", difficulty=4,
        one_liner="Four months into a free-fall Chapter 11, with a valuation fight between the loan and the committee.",
        why_capital=(
            "Meridian filed without a plan in November. The DIP that keeps it alive was provided by its own "
            "first lien lenders: $220M of commitments, of which only $75M is new money and $145M is a "
            "roll-up of prepetition claims into super-priority status. The creditors' committee objected "
            "and lost on everything except the roll-up ratio, which came down from 3:1 to roughly 2:1.\n\n"
            "The trade now is the valuation fight. The first lien says the company is worth $720M. The "
            "committee says $1,050M. Where the number lands decides whether the unsecured notes are worth "
            "4 cents or 30, and they currently trade at 9."),
        sources_uses=[("DIP term loan: new money", 75, 0.0), ("DIP term loan: roll-up", 145, 0.0),
                      ("Fund operations through plan", 0.0, 138),
                      ("Adequate protection and fees", 0.0, 82)],
        industry=(
            "Less-than-truckload freight is a network business with brutal operating leverage. The cost base "
            "is terminals, tractors and drivers, and it does not flex with volume. Tonnage fell 11% over two "
            "years as goods demand normalised after the pandemic, and pricing fell with it because the "
            "industry had added capacity into the boom.\n\n"
            "The industry's recent history is instructive: when a large LTL carrier fails, its freight does "
            "not disappear. It moves to competitors within weeks and the terminals get sold, often for more "
            "than the going concern was worth. That is the committee's problem and the first lien's "
            "opportunity, and it is why the liquidation analysis matters as much as the going-concern "
            "valuation here."
            "\n\nHow an LTL carrier makes money. Shipments too small to fill a trailer are collected from "
            "many customers, consolidated at a local terminal, moved overnight between terminals on "
            "linehaul routes, and broken down again for delivery. Density is everything: the more "
            "shipments a network carries on the same routes and through the same terminals, the lower the"
            " cost of each one, which is why the largest carriers earn margins the smaller ones cannot "
            "reach."
            "\n\nPricing is set through annual contract renewals with large shippers and published tariffs "
            "for the rest, plus a fuel surcharge that passes diesel costs through with a lag. In a "
            "downturn the large carriers protect their density by holding price; the smaller ones cut "
            "price to keep freight, and lose margin either way."
            "\n\nThe figures that lead this industry are tonnage per day, shipments per day, revenue per "
            "hundredweight excluding fuel, and the operating ratio, which is operating costs as a share "
            "of revenue. A carrier with an operating ratio above 100 loses money on its freight before it"
            " pays any interest."
            "\n\nTerminals in the right places are scarce. Zoning around metropolitan areas makes new "
            "freight terminals very hard to permit, so existing ones are often worth more to a competitor"
            " than their book value suggests."),
        business=(
            "Meridian runs 142 terminals, of which 38 are owned, and 4,100 tractors. The owned terminals "
            "are the asset: several sit on industrial land in supply-constrained metropolitan markets and "
            "have appraised well above book. Two competitors have made unsolicited approaches for subsets "
            "of the network.\n\n"
            "Operations have stabilised in Chapter 11. Shedding 23 unprofitable terminals and rejecting "
            "their leases took roughly $40M of annual cost out. The business is running at close to "
            "break-even at the operating line, after depreciation, for the first time in six quarters."
            "\n\nThe segment note shows two businesses. The LTL network produced $1,100M of revenue in the "
            "last twelve months at a 7% segment margin; logistics and brokerage, which arranges freight "
            "on other carriers' trucks and owns no equipment, produced $150M at 12%. Corporate costs of "
            "$26M are not allocated."
            "\n\nRevenue has fallen from $1,420M to $1,250M in two years and reported EBITDA from $148M to "
            "$68M. Management's adjusted figure of $126M adds back network reconfiguration, terminal "
            "closures and $26M of restructuring professional fees; the last is a real cost of the case, "
            "but it ends when the case does."
            "\n\nThe fleet is the other large asset. Capital spending has been cut from $96M to $54M, "
            "against depreciation of $110M, so the average tractor is getting older. A fleet that is not "
            "replaced costs more in fuel and repairs each year and is worth less at auction."
            "\n\nThe leased terminals carry $88M of annual rent and a $385M operating lease liability. "
            "Chapter 11 lets the company reject the leases it does not want, and each rejected landlord "
            "becomes an unsecured creditor."
            "\n\nThe capital structure in the case is a $220M super-priority DIP term loan, a $555M first "
            "lien term loan and $400M of senior notes, with $118M of cash on hand."
            "\n\nThe two unsolicited approaches for parts of the network are the clearest evidence yet of "
            "what the terminals are worth to someone else, and both sides of the valuation fight will "
            "cite them."),
        management=(
            "The CEO was replaced by the board sixty days before the filing and a chief restructuring "
            "officer now runs the case. The CRO has been effective: the first-day motions were clean, the "
            "terminal rejections were done early, and the business did not lose its largest customers, "
            "which is the usual way a freight company dies in Chapter 11.\n\n"
            "The equity is worthless and the old sponsor has stopped attending."
            "\n\nThe chief restructuring officer reports to a board whose independent directors form the "
            "restructuring committee. The committee's duty is to maximise the value of the estate, which "
            "in practice means choosing between a plan that keeps the network together and a sale of the "
            "terminals, and it will be judged on which produces more."
            "\n\nThe first decisions set the shape of the case. The company took a $220M DIP from its own "
            "first lien group, $75M of new money and $145M rolled up from prepetition claims; kept paying"
            " critical vendors and drivers; and moved early to reject the leases on terminals it did not "
            "need. Each of those choices favoured keeping the business running, which is what a debtor's "
            "management usually wants and what the first lien, as DIP lender, has funded."
            "\n\nThe creditors are organised. The first lien lenders act as an ad hoc group with their own "
            "advisers. The official committee of unsecured creditors represents the noteholders, trade "
            "creditors and the landlords whose leases were rejected, and it has a financial adviser "
            "building its own valuation."
            "\n\nThe old sponsor took a $140M dividend eighteen months before the filing, and that payment, "
            "not its equity, is now the reason it has to pay attention."
            "\n\nThe questions to put to the company are about operations rather than finance: whether the "
            "largest customers have renewed for next year, how many drivers have left since the filing, "
            "and what the remaining terminals would fetch if sold."),
        risk_flags={"Secular decline": 2, "Competitive dynamic": 4, "Cyclicality": 4, "Regulation": 2,
                    "Customer concentration": 2, "Product concentration": 3, "Fad or fashion": 1,
                    "Commodity exposure": 3},
        situation=(
            "The case is four months old. The exclusivity period runs for another 60 days. The first lien "
            "group has filed a plan valuing the company at $720M, under which they take all the equity and "
            "unsecured creditors receive a $25M cash pool. The committee has retained its own banker, who "
            "values the company at $1,050M, and is threatening to seek standing to pursue estate claims "
            "relating to a 2024 dividend recapitalisation.\n\n"
            "The dividend claim is real but not large: $140M was paid to the sponsor eighteen months before "
            "the filing when the company was arguably already insolvent. A fraudulent conveyance action "
            "would take two years and the sponsor would settle. The committee is using it as leverage, "
            "which is what unsecured committees do when the valuation is against them.\n\n"
            "Two bidders have expressed interest in the terminal network at prices that, annualised across "
            "the owned real estate, imply more than the first lien's going-concern number. That is the "
            "crack in the first lien's position."),
        years=years,
        comps=[Comp("Large listed LTL carrier", 9.1, "Scale and density Meridian does not have"),
               Comp("Mid-size LTL carrier, BB", 6.8, "The right operating comp"),
               Comp("Precedent: LTL terminal portfolio sale 2024", 0.0,
                    "Sold on a per-door basis, not an EBITDA multiple. The relevant precedent."),
               Comp("Precedent: regional carrier Chapter 11 2025", 5.4, "Going-concern sale"),
               Comp("Precedent: carrier liquidation 2023", 0.0, "Terminals realised 1.4x appraised value")],
        asset_values=[("38 owned terminals (appraised)", 420, 610),
                      ("Tractors and trailers at auction", 165, 215),
                      ("Receivables", 128, 145),
                      ("Customer list and brand", 30, 90)],
        tranches=[
            Tranche("MERI_DIP", "DIP Term Loan (super-priority)", 1, 220, "S+900", 0.1380, "Nov 2027", 8, True,
                    99.0, 100.0, borrowable=False,
                    note="$75M new money, $145M roll-up. Held by the first lien group. Effectively money good."),
            Tranche("MERI_1L", "First Lien Term Loan", 2, 555, "S+400", 0.0830, "Defaulted", 0, True, 77.0, 79.5,
                    note="$700M original, less the $145M rolled up. The group holds about 68%."),
            Tranche("MERI_UN", "6.50% Senior Notes", 5, 400, "6.50%", 0.0650, "Defaulted", 0, False, 8.0, 10.0,
                    note="The valuation fight instrument. Committee-aligned funds have been accumulating."),
        ],
        equity=Equity(shares=46.0, bid=0.03, ask=0.07, note="Trading on the pink sheets. Cancelled under any plan."),
        abl_drawn=0, abl_commitment=0, trade_claims=212,
        docs=DocTerms(
            maintenance_covenant="Defaulted; covenants no longer operative",
            covenant_headroom=None,
            repurchase_language="dutch_auction_only",
            repurchase_quote="Not applicable. The company is in Chapter 11 and the automatic stay is in effect.",
            subordination_sacred=True,
            sacred_rights_quote=(
                "Plan treatment is governed by the Bankruptcy Code, not the credit agreement. Section 1129(b) "
                "requires that a dissenting class be treated fairly and equitably, and that no junior class "
                "receive value until the dissenting class is paid in full."),
            required_lenders=0.6667,
            trapdoor=False, unrestricted_basket=0, incremental_capacity=0,
            guarantor_release="ceases_to_be_subsidiary",
            intercompany_debt_capped=True,
            blockers=["The automatic stay. No liability management is possible inside Chapter 11.",
                      "Absolute priority rule: unsecured creditors must be paid in full before equity "
                      "receives anything.",
                      "Section 1129(b) cram-down requires a judicial valuation finding."],
            forum="Delaware",
            notes=[
                "The DIP roll-up converted $145M of prepetition first lien claims into super-priority "
                "claims that are paid ahead of everything. The committee objected and the ratio was cut "
                "from 3:1 to roughly 2:1.",
                "Administrative and professional claims are running at roughly $7M a month and must be "
                "paid in full in cash at confirmation.",
                "The committee is seeking standing to pursue a fraudulent conveyance action over the 2024 "
                "dividend. If granted, it is settlement leverage rather than a realistic recovery.",
            ]),
        news=[
            NewsItem(-120, "Docket", "Meridian files Chapter 11 in Delaware",
                     "A free-fall filing with no restructuring support agreement. First day motions seek "
                     "$220M of debtor-in-possession financing from the prepetition first lien lenders.",
                     "bearish"),
            NewsItem(-112, "Docket", "Committee objects to DIP roll-up",
                     "The official committee of unsecured creditors objects to a 3:1 roll-up, calling it "
                     "'a transfer of value from unsecured creditors to the first lien under the guise of "
                     "financing'.", "neutral"),
            NewsItem(-98, "Docket", "Final DIP order entered with a reduced roll-up",
                     "The court approved $220M with the roll-up reduced to roughly 2:1. The committee "
                     "preserved its challenge rights with a 75-day investigation period.", "bullish"),
            NewsItem(-74, "Docket", "Debtors reject 23 terminal leases",
                     "Annual cost savings of approximately $40M. Rejection damages claims will add to the "
                     "unsecured pool.", "neutral"),
            NewsItem(-52, "Wire", "Operations stabilise, monthly operating reports show break-even",
                     "The February operating report shows operating income of approximately $1M after "
                     "depreciation, the first month without an operating loss in six quarters.", "bullish"),
            NewsItem(-30, "Docket", "First lien files plan at a $720M enterprise value",
                     "The plan gives the first lien all of the reorganised equity and unsecured creditors a "
                     "$25M cash pool. The committee's financial adviser has valued the company at $1,050M.",
                     "neutral"),
            NewsItem(-14, "Wire", "Two bidders approach for the owned terminal portfolio",
                     "Unsolicited indications for subsets of the 38 owned terminals. One is reported at a "
                     "level implying well above the appraised value in the first lien's plan.", "bullish"),
            NewsItem(0, "Docket", "Committee seeks standing on the 2024 dividend recapitalisation",
                     "The committee alleges $140M paid to the sponsor eighteen months pre-petition was a "
                     "constructive fraudulent conveyance. The sponsor calls the claim meritless.", "neutral"),
            NewsItem(21, "Docket", "Court sets a valuation hearing",
                     "The judge has scheduled a two-day contested valuation hearing and encouraged the "
                     "parties to mediate first.", "neutral"),
            NewsItem(44, "Octus", "Mediation produces a settlement framework",
                     "The parties have agreed a settlement at an implied enterprise value of $845M, with "
                     "the unsecured pool increased to $64M plus warrants and the dividend claim released.",
                     "bullish"),
            NewsItem(68, "Docket", "Plan confirmed",
                     "The plan was confirmed with the support of all voting classes. Emergence is expected "
                     "within three weeks.", "neutral"),
        ],
        hidden=Hidden(
            path="freefall", path_label="Contested Chapter 11 settled at mediation",
            narrative=(
                "The terminal bids settled the valuation fight. Once two parties put real numbers on the "
                "owned real estate, the first lien's $720M going-concern valuation stopped being credible, "
                "because the liquidation value of the assets was approaching it. The committee's $1,050M was "
                "never credible either. The mediator landed on $845M, which is roughly where the asset value "
                "and a reasonable multiple on normalised EBITDA meet.\n\n"
                "The waterfall did the rest. $845M of value, less $62M of administrative and professional "
                "claims accrued over eleven months, less the $220M DIP which is paid in full, leaves $563M "
                "against $555M of first lien. The first lien took 90 cents plus the reorganised equity, and "
                "the $64M unsecured pool went against $400M of notes and $212M of trade and rejection "
                "claims, which is roughly 10 cents, with warrants worth perhaps another 3.\n\n"
                "The notes traded at 9 before the mediation and recovered 13. That is a 44% return in four "
                "months on a position almost everyone described as a zero."),
            weeks_to_resolution=10,
            ev_at_resolution=845, admin_costs=62, dip_new_money=0,  # the DIP sits in the tranche stack
            final_prices={"MERI_DIP": 100.0, "MERI_1L": 90.0, "MERI_UN": 13.0},
            plan_flows=[
                ("DIP Term Loan (super-priority)", "Repaid in cash at exit", 220.0),
                ("First Lien Term Loan", "New first lien term loan", 200.0),
                ("First Lien Term Loan", "New common equity", 300.0),
                ("6.50% Senior Notes", "Cash from the unsecured pool", 42.0),
                ("6.50% Senior Notes", "Warrants", 10.0),
                ("Trade and other unsecured", "Cash from the unsecured pool", 22.0),
                ("Old equity", "Cancelled", 0.0),
            ],
            equity_final=0.0,
            fulcrum_id="MERI_1L",
            lesson=(
                "Administrative costs are not a rounding error. $62M of professional fees over an eleven-month "
                "case is 7% of the enterprise value, and it comes out ahead of every creditor. A case that "
                "settles in month four leaves materially more for the unsecured class than the same case "
                "litigated to a valuation ruling in month fourteen, which is why committees and first lien "
                "groups usually settle even when both think they would win.\n\n"
                "The second lesson is that in an asset-heavy business, the liquidation analysis sets the "
                "floor under the going-concern negotiation. The first lien could not hold a $720M valuation "
                "once the terminals attracted real bids, because any creditor could point to a higher number "
                "achievable by selling the company in pieces."),
        ),
        teaches=["DIP financing, roll-ups and why committees fight them",
                 "The valuation fight as the central event of a contested case",
                 "Administrative costs compounding against junior creditors over time",
                 "Liquidation value as the floor under a going-concern negotiation",
                 "Fraudulent conveyance claims as settlement leverage rather than recovery"],
    )


# =============================================================================== 6
def tamarind() -> Situation:
    years = [build_year(y) for y in [
        YearInput("FY25", 845, 0.342, 0.128, da=132, interest=86, tax_rate=0.25, capex=118, delta_nwc=9,
                  addbacks=[("Well impairment", 22, 0.9)],
                  cash=71, receivables=96, inventory=34, payables=88, ppe=1240, intangibles=0,
                  rent=8, lease_liability=34),
        YearInput("FY26", 762, 0.298, 0.139, da=128, interest=118, tax_rate=0.25, capex=84, delta_nwc=-12,
                  addbacks=[("Well impairment", 31, 0.85), ("Transaction costs", 24, 0.8)],
                  cash=58, receivables=84, inventory=31, payables=85, ppe=1180, intangibles=0,
                  rent=8, lease_liability=30),
        YearInput("LTM Feb-27", 720, 0.271, 0.148, da=124, interest=142, tax_rate=0.25, capex=62, delta_nwc=-18,
                  addbacks=[("Well impairment", 28, 0.85), ("Transaction costs", 11, 0.7),
                            ("Hedged price normalisation", 24, 0.25)],
                  cash=44, receivables=76, inventory=28, payables=92, ppe=1095, intangibles=0,
                  rent=8, lease_liability=27),
    ]]
    return Situation(
        id="TAMA", name="Tamarind Energy", sector="Oil and gas production", stage="Post-LME, re-defaulting",
        as_of="February 2027", difficulty=5,
        one_liner="Fourteen months after a double-dip financing, the debt is higher and the wells are depleting.",
        why_capital=(
            "Tamarind raised $250M of new money in December 2025 through a double-dip structure, at a point "
            "when it could not access any conventional market. The transaction bought eighteen months of "
            "liquidity and did not reduce debt by a dollar. Total debt went up, interest expense went from "
            "$118M to $142M, and production has continued to decline.\n\n"
            "This is the most common outcome in the market and the one least visible in the headline "
            "statistics. Roughly 40% of coercive liability management transactions are in bankruptcy within "
            "a year and 71% within three. Tamarind is fourteen months in."),
        sources_uses=[("New money term loan at Tamarind Finance Sub", 250, 0.0),
                      ("Fund operations and interest", 0.0, 170),
                      ("Repay revolver borrowings", 0.0, 55),
                      ("Fees, backstop and advisers", 0.0, 25)],
        industry=(
            "Onshore oil and gas production is a depleting-asset business, which is the single most "
            "important thing to understand about its credit. A well declines 25 to 40% in its first year "
            "and the only way to hold production flat is to keep drilling. Capital expenditure is therefore "
            "not discretionary in the way it is for a manufacturer: cutting capex to preserve liquidity is "
            "borrowing from next year's production, and the bill always arrives.\n\n"
            "The reserve-based lending market reprices twice a year through borrowing base redeterminations. "
            "When prices fall, the borrowing base falls with them, which removes liquidity exactly when it "
            "is most needed. This is the mechanism that kills energy credits, and it operates faster than "
            "any covenant."
            "\n\nHow a producer makes money. It sells oil, gas and natural gas liquids at the benchmark "
            "price less a differential for quality and transport, and its costs fall into three groups: "
            "drilling and completing new wells, operating the ones already producing, and royalties and "
            "taxes paid to mineral owners and governments. Operating cost per barrel rises as production "
            "falls, because much of it is fixed per well."
            "\n\nMost producers hedge part of the next year or two of production. The hedges protect cash "
            "flow and the borrowing base while they last, and when they roll off the company is exposed "
            "to the strip price on the day."
            "\n\nThe figures that lead this industry are the strip price for the next two years, the "
            "producer's hedge book, its decline rate, the cost to drill and complete a well, and the "
            "borrowing base at the next redetermination."
            "\n\nWhen a producer fails, the reserves are the collateral, valued at the strip. Proved "
            "developed producing reserves support secured debt because they produce cash without new "
            "capital. Undeveloped acreage is an option on higher prices and on someone else's capital, "
            "and in a restructuring it is usually valued that way."),
        business=(
            "Tamarind operates 640 producing wells across two basins. The better acreage is largely drilled "
            "out. Production has fallen from 41,000 to 32,000 barrels of oil equivalent per day over two "
            "years, and the decline has accelerated as capex has been cut from $118M to $62M.\n\n"
            "The proved developed producing reserve report, which is the only part of a reserve report worth "
            "much in a distressed situation, shows a PV-10 of $880M at strip pricing. The total proved "
            "number management quotes is $1,640M, but more than half of that is undeveloped acreage that "
            "would require capital this company does not have."
            "\n\nThe segment note reports upstream, $518M of revenue in the last twelve months at a 17% "
            "segment margin, and midstream and gathering, $202M at 11%. The gathering system in the "
            "larger basin moves Tamarind's own production and third-party volumes on fee-based contracts,"
            " which is why it is valued on a different multiple. Corporate costs of $23M are not "
            "allocated."
            "\n\nRevenue has fallen from $845M to $720M in two years and reported EBITDA from $181M to $89M."
            " Management's adjusted figure of $152M adds back a well impairment, transaction costs from "
            "the double-dip financing, and a 'hedged price normalisation' that presents earnings at "
            "prices the company is not receiving."
            "\n\nDepreciation, depletion and amortisation is $124M, double the $62M of capital spending. For"
            " a producer that gap means the reserve base is being run down: production falls, and the "
            "borrowing base follows it."
            "\n\nInterest expense of $142M is larger than reported EBITDA. Free cash flow was negative $97M "
            "in the last twelve months, and liquidity is $44M of cash plus what remains of the reserve-"
            "based facility, $86M drawn of a $180M commitment, until the next redetermination."
            "\n\nThe capital structure is three layers deep: the $250M double-dip term loan at the finance "
            "subsidiary, the $610M legacy first lien term loan due June 2028, and $180M of senior notes "
            "due March 2029."),
        management=(
            "The management team negotiated the double-dip and presented it to the market as a refinancing. "
            "It was not a refinancing. It was a liquidity bridge that subordinated the existing lenders "
            "structurally without their consent and added $24M of annual interest expense.\n\n"
            "The chief executive has since said the company is 'evaluating all alternatives', which at this "
            "stage of an energy credit means the reserve-based lender is about to redetermine the borrowing "
            "base downward and everyone knows it."
            "\n\nThe double dip is the decision that defines this team. The finance subsidiary borrowed "
            "$250M and lent the proceeds on to the operating companies, which also guaranteed the loan, "
            "so the new lenders hold two claims for one advance. The existing lenders were not asked. The"
            " legacy lenders are now organised and advised, and they regard management as having acted "
            "for the new money rather than for the company's creditors as a whole."
            "\n\nOperationally the team has done what a team short of cash does: cut drilling, which lifts "
            "this year's free cash flow and steepens next year's decline. The adjusted EBITDA bridge adds"
            " back $63M in the last twelve months, including the hedged price normalisation."
            "\n\nThe equity is listed and trades at a fraction of its former value. Management's own "
            "holdings are worth little, and their incentive is a solution that keeps the company "
            "operating and them in post."
            "\n\nThe reserve-based lender holds the timetable. Its next redetermination sets how much the "
            "company can borrow, and the current ratio covenant in that facility is the test most likely "
            "to fail first."
            "\n\nOn the management call, ask what borrowing base the company expects at the next "
            "redetermination, how much of next year's production is hedged and at what price, and what "
            "drilling programme the current budget funds."
            "\n\nNone of the answers needs to be taken on trust; each can be checked against the filings "
            "and, within months, against the borrowing base notice itself."),
        risk_flags={"Secular decline": 3, "Competitive dynamic": 2, "Cyclicality": 5, "Regulation": 3,
                    "Customer concentration": 1, "Product concentration": 5, "Fad or fashion": 1,
                    "Commodity exposure": 5},
        situation=(
            "The structure left by the December 2025 transaction is the whole case. A newly formed "
            "subsidiary, Tamarind Finance Sub, borrowed $250M. The operating companies guaranteed that loan "
            "on a secured basis using pari debt and lien capacity, which is the first claim. The finance "
            "subsidiary then on-lent the proceeds to the parent through a secured intercompany note ranking "
            "alongside the existing term loan, and pledged that note to the new lenders, which is the second "
            "claim.\n\n"
            "For $250M of new money, the new lenders hold roughly $500M of claims against the estate. Their "
            "total recovery is capped at paying them in full, but they can collect from two places. The "
            "legacy term loan was not primed in the formal sense, and it was substantially diluted.\n\n"
            "Liquidity is $94M. The spring borrowing base redetermination is due in six weeks and the "
            "reserve-based lender has already signalled a reduction from $180M to approximately $120M, "
            "which would trigger a $60M deficiency payable over six months. The company does not have it."),
        years=years,
        comps=[Comp("Listed onshore producer, BB", 4.1, "Mid-cap, better acreage, far less leverage"),
               Comp("Small-cap producer, B-", 3.2, "Similar decline profile"),
               Comp("Precedent: PDP package sale 2026", 0.0, "Sold on PV-10, not a multiple"),
               Comp("Precedent: energy Chapter 11 2025", 3.6, "Lender-led, equity wiped"),
               Comp("Precedent: acreage sale 2024", 0.0, "Undeveloped acreage sold for very little")],
        asset_values=[("PDP reserves at PV-10, strip pricing", 790, 940),
                      ("Undeveloped acreage", 60, 190),
                      ("Midstream and gathering assets", 95, 145),
                      ("Working capital", 40, 60)],
        tranches=[
            Tranche("TAMA_DD", "Double-Dip Term Loan (Finance Sub)", 2, 250, "S+850", 0.1330, "Dec 2029", 34,
                    True, 88.0, 91.0,
                    note="$250M drawn with roughly $500M of claims: a guarantee claim plus a pledged "
                         "intercompany note. Held by the four funds that provided it."),
            Tranche("TAMA_TL", "Legacy First Lien Term Loan", 2, 610, "S+450", 0.0880, "Jun 2028", 16, True,
                    46.0, 49.0,
                    note="Diluted by the double dip. The largest and most contentious tranche."),
            Tranche("TAMA_UN", "7.75% Senior Notes", 5, 180, "7.75%", 0.0775, "Mar 2029", 25, False, 11.0, 14.0,
                    note="Thin. Several holders exited after the December transaction."),
        ],
        equity=Equity(shares=58.0, bid=0.41, ask=0.46,
                      note="Listed. Borrow is tight and expensive at roughly 14%."),
        abl_drawn=86, abl_commitment=180, trade_claims=118,
        docs=DocTerms(
            maintenance_covenant="Reserve-based facility: borrowing base redetermined semi-annually; "
                                 "current ratio >= 1.00x",
            covenant_headroom=0.06,
            repurchase_language="any_purchase",
            repurchase_quote=(
                "The Borrower and its Subsidiaries may purchase Loans at any time on a non-pro rata basis, "
                "and may designate any Subsidiary as an Unrestricted Subsidiary subject to the Investment "
                "baskets set forth in Section 6.04."),
            subordination_sacred=False,
            sacred_rights_quote=(
                "Required Lenders may amend any provision except those requiring the consent of each "
                "affected Lender: maturity, principal, interest rate, and release of all or substantially "
                "all Collateral. The incurrence of secured Indebtedness by a Subsidiary, and the guarantee "
                "thereof by the Loan Parties, shall not constitute subordination for these purposes."),
            required_lenders=0.501,
            trapdoor=False, unrestricted_basket=140, incremental_capacity=0,
            guarantor_release="ceases_to_be_wholly_owned",
            intercompany_debt_capped=False,
            blockers=[],
            forum="Fifth Circuit",
            notes=[
                "The uncapped secured intercompany debt capacity is what permitted the double dip. There "
                "is no limit on the Loan Parties guaranteeing a subsidiary's borrowings, and no limit on "
                "secured intercompany notes.",
                "The December 2025 transaction has already happened. The question now is not whether it "
                "can be done, but how the two claims are treated in a bankruptcy.",
                "The borrowing base redetermination is the clock in this credit, not a covenant.",
            ]),
        news=[
            NewsItem(-420, "8-K", "Tamarind completes $250M financing at a new finance subsidiary",
                     "The company describes the transaction as 'a financing that extends our runway and "
                     "provides flexibility'. The new loan is guaranteed by the operating companies and "
                     "on-lent to the parent through a secured intercompany note.", "neutral"),
            NewsItem(-380, "Covenant Review", "Tamarind financing is a double dip",
                     "The note explains that the new lenders hold two claims for one advance: a guarantee "
                     "claim against the operating companies and a pledged intercompany note ranking "
                     "alongside the existing term loan. Legacy lenders are diluted.", "bearish"),
            NewsItem(-300, "Wire", "Production falls to 35,400 boe/d",
                     "Down 9% year on year as the capital programme was reduced.", "bearish"),
            NewsItem(-180, "Wire", "Autumn borrowing base redetermination holds at $180M",
                     "Lenders left the base unchanged despite lower production, citing hedges in place "
                     "through 2026.", "bullish"),
            NewsItem(-120, "10-K", "Reserve report: PDP PV-10 of $880M at strip",
                     "Total proved PV-10 of $1,640M, of which $760M is proved undeveloped and would "
                     "require capital the company has not budgeted.", "neutral"),
            NewsItem(-74, "Wire", "Hedges roll off at the end of the first quarter",
                     "Approximately 70% of 2026 production was hedged at $74. The 2027 book covers 22% at "
                     "$68. Spot is $61.", "bearish"),
            NewsItem(-62, "Bloomberg", "Tamarind said to have attracted strategic interest in its midstream assets",
                     "Single-source report describing preliminary conversations about the gathering system. "
                     "The company declined to comment and no process has been launched.",
                     "bullish", signal=False),
            NewsItem(-40, "Wire", "Production falls to 32,100 boe/d",
                     "Capital expenditure of $62M against a maintenance requirement management has "
                     "previously estimated at $105M.", "bearish"),
            NewsItem(-18, "Bloomberg", "Legacy lenders organise and retain counsel",
                     "Holders of roughly 59% of the legacy term loan have formed a group. Lawyers are "
                     "examining whether the December transaction breached the credit agreement.", "neutral"),
            NewsItem(0, "Wire", "Reserve-based lender signals a borrowing base cut",
                     "The spring redetermination is expected to reduce the base from $180M to roughly "
                     "$120M, triggering a deficiency payable over six months.", "bearish"),
            NewsItem(26, "8-K", "Company confirms a $58M borrowing base deficiency",
                     "Tamarind has elected the six-month repayment option. Liquidity after the first "
                     "instalment is approximately $52M.", "bearish"),
            NewsItem(52, "Wire", "Coupon payment on the senior notes missed, grace period invoked",
                     "The company did not pay $7.0M due on the 7.75% notes and has entered the 30-day "
                     "grace period.", "bearish"),
            NewsItem(88, "Docket", "Tamarind files Chapter 11 in the Southern District of Texas",
                     "The filing includes a restructuring support agreement with the double-dip lenders, "
                     "who will provide a $90M DIP. The legacy term loan group objects.", "bearish"),
        ],
        hidden=Hidden(
            path="double_dip", path_label="Chapter 11 fourteen months after the LME, double-dip claims allowed",
            narrative=(
                "The borrowing base redetermination did what borrowing base redeterminations do. A $58M "
                "deficiency against $94M of liquidity left no room, the coupon was missed six weeks later, "
                "and the company filed four months after that.\n\n"
                "The fight in the case was over the double dip. The legacy term loan group argued the two "
                "claims should be collapsed into one, that the guarantee and the intercompany note were a "
                "single advance of $250M dressed up as two, and that allowing both was a fraud on the "
                "creditor body. They lost. Guarantees are joint and several and are guarantees of payment, "
                "and the structure had been disclosed in a public filing fourteen months earlier. The court "
                "allowed both claims, capped at a 100% recovery in aggregate.\n\n"
                "The arithmetic then ran as it was designed to. Enterprise value of $880M on the producing "
                "reserves and the midstream assets, less $74M of administrative claims and the $90M DIP, "
                "leaves $716M. The ABL took its $86M first, leaving $630M for the pari secured class. The "
                "double-dip lenders brought roughly $500M of claims to that pool against the legacy loan's "
                "$610M, and because their recovery is capped at the $250M they actually advanced, they took "
                "$250M and stopped. The legacy loan took the remaining $380M against $610M, which is 62 "
                "cents. The notes, $180M behind all of it, recovered 4 from a small pool of unencumbered "
                "value.\n\n"
                "Without the December transaction there would have been $630M against $610M of legacy loan. "
                "The legacy lenders would have been close to whole.\n\n"
                "For $250M of new money provided at the worst possible moment, the double-dip lenders earned "
                "their coupon and got out whole. The legacy lenders, who were at 46 when the case started "
                "and could have been close to par had they blocked the December transaction, recovered 62."),
            weeks_to_resolution=23,
            ev_at_resolution=880, admin_costs=74, dip_new_money=90,
            final_prices={"TAMA_DD": 100.0, "TAMA_TL": 62.0, "TAMA_UN": 4.0},
            plan_flows=[
                ("DIP facility", "Repaid in cash at exit", 90.0),
                ("ABL revolver", "Reinstated ABL", 86.0),
                ("Double-Dip Term Loan (Finance Sub)", "New first lien term loan", 250.0),
                ("Legacy First Lien Term Loan", "New common equity", 378.0),
                ("7.75% Senior Notes", "Warrants", 7.0),
                ("Old equity", "Cancelled", 0.0),
            ],
            equity_final=0.0,
            fulcrum_id="TAMA_TL",
            lesson=(
                "A double dip is not priming and it is not harmless. The legacy lenders kept their lien and "
                "their rank, and they still lost roughly 38 points of recovery, because the pool they share "
                "has another $500M of claims in it that were not there before.\n\n"
                "The structural lesson is that uncapped secured intercompany debt capacity and unlimited "
                "guarantee capacity are the provisions that permit this, and they appear in documents that "
                "look otherwise respectable. Northwind's indenture prohibits exactly these and is the reason "
                "no liability management was possible there.\n\n"
                "The market lesson is the timing one. Fourteen months is close to the median: of coercive "
                "liability management transactions that end in bankruptcy, the mean time from transaction to "
                "filing is about seventeen months. An LME is rarely a solution. It is usually a loan against "
                "the next restructuring."),
        ),
        teaches=["Double-dip and pari-plus mechanics, and why two claims for one advance works",
                 "Borrowing base redeterminations as the real clock in an energy credit",
                 "PDP versus total proved reserves, and why only PDP counts in distress",
                 "Depleting assets: why cutting capex borrows from next year's production",
                 "Why most liability management transactions end in bankruptcy anyway"],
    )
