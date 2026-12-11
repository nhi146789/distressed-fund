# situations/ — the companies, their filings and the market

Go here to add or change a case, the generated universe, quarters and segments, the 10-K and
10-Qs, or the macro layer (curve, cycle, spread grid, rating). The calibration figures every
case is built from are below.

Files: `model.py` (dataclasses), `cases_a.py`, `cases_b.py` (the six authored cases),
`procedural.py` (generated universe), `prose.py` (the generated names' industry, business and
management write-ups), `library.py` (registry), `reporting.py` (quarters,
segments, run-rate, working capital), `filing.py` (10-K + three 10-Qs per name), `macro.py`.

Imports nothing from `career/` or `web/`. Generated situations reach the rest through
`library.register`. Not to be confused with `economy/macro_model.py`, the old Market Map
universe (see `docs/roadmap.md`).

## The case library

| id | Company | Stage | Resolution | Core lesson |
|---|---|---|---|---|
| CALD | Calderon Stores | Early stress | Drop-down, then non-pro-rata exchange | Documents override credit analysis |
| PINE | Pinewell Health Partners | Deteriorating | Consensual prepack | Sum-of-the-parts changes the fulcrum |
| MERI | Meridian Freight Systems | In Chapter 11 | Contested, settled at mediation | DIP roll-ups; admin costs compound |
| NRTH | Northwind Chemicals | Cyclical trough | Recovers, no restructuring | Distressed is not defaulted |
| HALC | Halcyon Software Group | Pre-LME | Uptier, then Fifth Circuit litigation (sharing across the facility shuts the extend-and-exchange) | The pool is fixed; the LME only divides it |
| TAMA | Tamarind Energy | Post-LME | Chapter 11 fourteen months later | Double dips; LMEs mostly delay |

**Every case must carry:** industry, business and management write-ups of 300+ words each; three
years of statements built from drivers so they reconcile; a capital structure with bid/ask;
credit agreement terms as the Step 6 flags; 10+ dated news items including at least one
single-source red herring; a hidden resolution with per-tranche prices, plan flows and a lesson.
All 54 meet it: `test_situations.py` holds the authored six and `test_procedural.py` the 48
generated names. Every figure in a write-up is the case's own, and the business write-up quotes
its 10-K segment note.

**Deliberate analytical traps,** at least one per case: perpetual "transformation" costs,
unrealised run-rate savings, capitalised development, off balance sheet receivables factoring,
operating leases needing capitalisation at 8x rent, aggressive total-proved reserve figures.
A real trap is findable: disclosed in a footnote, named here, and held by a test.

**To add a case:** copy the shape of one in `cases_a.py`, register it in `library.py`, run the
tests; they flag recoveries that do not reconcile, a plan distributing more than the estate, a
junior out-recovering a senior, or a path the documents forbid.

## The generated universe

`procedural.py` builds complete `Situation` objects from a seed: ten sectors, seven stress archetypes, three years of statements from drivers (real interest expense), correlated document weaknesses, eleven dated news items with a red herring, and a resolution. Two tested rules: **the resolution is computed, never asserted** (final prices come from the same waterfall at the stated enterprise value); **the path must be permitted by its own document** (`_permits` delegates to `credit.lme.available_structures`, and for a credit bid reads the agent's authority). Market EV differs from true EV by up to 30% either way, which is a generated name's edge; in authored cases the mispricing is a specific findable thing. One seed drives it; each company has its own random stream, so C017 is identical whether the universe holds 20 firms or 200.

The write-ups (`prose.py`) follow two rules. **Every number is the company's own**: revenue paths, margins, working-capital days, capex against depreciation, the segment note and the covenant are read from what the generator built, so the prose cannot contradict the 10-K; the business write-up quotes reported EBITDA, never the honest figure, which is Step 3(a)'s answer. **Wording has a stream of its own**, seeded from (seed, index, `PROSE_STREAM`), so rewording or adding a variant never moves a price or a resolution; the main stream is still drawn in its original order. A ticker made unique by `universe` is passed into `generate`, not patched on after, because the segment note is keyed on the id.

**The capital structure** (`_stack`) is two to six traded classes, median four, shaped by archetype: a sponsor stack (term loan B, second lien, unsecured, often a HoldCo PIK note), a bond-financed stack (term loan, secured notes, one or two series of unsecured notes, sometimes senior subordinated notes), a post-exchange stack (first lien exchange loan, second lien exchange notes, the non-exchanged stub), or a loan-only club deal for a covenant name. It draws from its own stream, `STACK_STREAM`, so it can change without moving the statements, valuation, document or path; the main stream still makes the old shape's draws in `_legacy_stack_draws` to keep its order. Rules held by tests: two secured classes never share a rank (the waterfall's known limit, `credit/CLAUDE.md`); classes of one rank recover alike and trade off one draw of noise; no junior quotes above a senior; maturities run later down the stack and the printed date is the months to maturity counted from December 2026; a liquidity-wall name's first class falls due within eighteen months. Resolutions use the full balance-sheet cash, as the player's `recovery_at` does. A class's quote is the stage's chance of a restructuring times its recovery at the market's enterprise value, plus the rest times what it promises while performing: its own coupons and principal discounted at SOFR plus `REQUIRED_SPREAD` for its rank (B for first lien, a notch lower per step down the grid below). Pricing off par instead put a floor near 55 under every class of an early-stress name. **Value.** A cyclical is valued at mid-cycle EBITDA and a filed name a little above trailing; every other archetype on next year's EBITDA, from its own forward revenue path and margin drift, because a business losing ground is not worth its trailing year. Valued on the trailing year, every maturity-wall name and most decliners recovered (18 of 48); now 13, seven of them cyclicals.

**Named blockers** (`_blocker_terms`, `BLOCKER_STREAM`) are drawn after the document's plain terms, so no other term, statement or price moves: J.Crew on every document without a trapdoor and on 60% with one, Pluralsight often with J.Crew (p. 124), Envision only over a trapdoor, Chewy only where a guarantor is released on ceasing to be wholly owned, Serta uptier or NYDJ mostly over a sacred subordination right, the omni-blocker only in post-LME documents (p. 127), and carve-outs drawn most often where the route is otherwise open. The guide gives no frequencies; these are assumptions. The first READ note is said from what `available_structures` finds, never from the flags. Adding the blockers moved one path (DRAY, non-pro-rata to an NYDJ-style uptier); twelve names have a transaction that runs through a carve-out, and the ending names it.

**Pro rata sharing by class** (`_sharing_term`, `SHARING_STREAM`, `SHARING_BY_CLASS_SHARE` 0.7) decides whether a document allows the extend-and-exchange (`credit/CLAUDE.md`; `quest-software-lme.txt` pp. 10-11). The source calls sharing by class the usual drafting but gives no frequency, so 0.7 is an assumption. It is drawn on its own stream, before the credit bid term, and adds a READ note either way (Section 2.18 by class, or across the whole facility). The route only opens where the Serta route already is, so no price, path or other term moves (tested); two of the four generated uptiers (INCH, ORC2) now go this way, and their endings tell it in two steps and quote the sacred rights. Halcyon's notes say why the route is shut there.

**The resolution path** starts from whether anyone is impaired: at true enterprise value a company whose value covers its debt refinances (`recovers`). An impaired company draws, on its own stream `PATH_STREAM`, from the archetype's weighted candidates (`Archetype.paths`) that the document permits; it was once the first permitted candidate, which let a prepack win twenty of forty-eight names, and drawing blind left eight names in an LME that paid every class in full. Changing the stream moves only the outcome.

**The 363 sale by credit bid** (`credit_bid`, the eighth path) is a loan-to-own: the company files, sells the business under Section 363 free and clear of liens and claims, and the class where value breaks buys it by bidding its own claim at face (§363(k)). Grounded in Gatto ch. 16, pp. 454-455 (credit bids, the "sub rosa plan" and "melting ice cube" arguments); Moyer p. 343 (bidding credit at face for a loan bought at a discount); `red-lobster.txt` pp. 15-16 (Fortress buys Red Lobster with its whole DIP credit bid); `pari-passu-bird-global.txt` p. 9 (a second lien credit bid as stalking horse, no competing bid); `pari-passu-cyxtera.txt` pp. 8-9 and Houlihan (free and clear, liabilities left in the estate). Rules: it is a candidate only for decliners, post-LME and filed names (`Archetype.paths`); it is drawn only where the document carries the agent's credit bid authority (`DocTerms.credit_bid_authority`, a READ note either way, drawn on `CREDIT_BID_STREAM` in about 80% of documents, a stated assumption with no source for the frequency); and it stands only where the first impaired class is secured and partly paid (`credit_bid_fits`), else the name takes a prepack. Prices are the same waterfall at the stated value with costs and a DIP from the bidding lenders ahead; the bidder's flow is the business, the classes ahead are repaid in cash from the price, and the classes behind get what the price leaves, which in this waterfall is their share of the unencumbered value. EV at 0.92 of true and costs at 4% sit between a prepack and a contested case; nine weeks is Red Lobster's seventeen (filed 19 May, emerged 16 September 2024), halved like the other durations.

**The ending** (`endings.py`) is written from what the generator built, at the authored six's depth: the cause and the transaction, with the clause that permitted it quoted from the document and the forum; the value at resolution against the market's and the true figure, the costs and any DIP ahead, and the turn of leverage where value ran out; every class from its price on the screen to what it received; the group against the outsiders; and a lesson naming the best trade on the numbers, the short, and the step that would have found it. A dividing path (uptier, drop-down, non-pro-rata, double dip) splits the most senior impaired class into a group price and an outsider price 11-15 points apart that conserve the class's recovery, so joining the ad hoc group pays on a generated name as on Halcyon. Contested and post-LME cases carry a DIP, ranked ahead as `recovery_at` ranks it; an out-of-court deal has no plan, so its flows are new priority debt and paper left behind, never plan equity. Consequences come from `ENDING_STREAM`, wording variants from the same stream after them. A post-exchange name's sources and uses show the stack the buyout raised (`_AT_CLOSE`): the exchange loan as the old term loan, the second lien notes and the stub as the old unsecured bonds.

## Reporting, filings and macro rules

- An authored case's segment note comes from `CASE_SEGMENTS` in `reporting.py` (keyed by company name), so it says what the case's business write-up says; other names take their sector's shape.
- Quarters sum exactly to annual lines; Q4 is derived, never filed; run-rate is like for like, not Q4 x 4. Segments reconcile after unallocated cost. Every rendered filing figure ties to the engine (§1.1a-bis).
- Working capital agrees with itself and with the balance sheet; the drawn revolver is on the balance sheet (§1.1c-octies-ter to -quinquies).
- Macro (§1.1c-sexies): adjustments are multiplicative around zero; cycle zero reproduces the author's prices to the cent. Shut markets mark down, bid-ask widens, debt never above par. The module computes no fulcrum, recovery or waterfall.

## Calibration

Figures used in the cases and in the Library. Do not change these without a source.

- **Recovery by seniority, long run:** revolvers 83%, first lien term loans 75%, second lien 52%,
  senior unsecured 49%, subordinated 32% (S&P LossStats, discounted ultimate).
- **Recent first lien:** 55–61%, down from the high 70s. Causes: covenant-lite, loan-only
  structures with thin cushions, LME layering (S&P; Moody's, September 2025).
- **Post-LME bankruptcy hazard:** 40% within one year, 58% within two, 71% within three; mean
  17.5 months from transaction to filing (Roe and Rotaru, Harvard/ECGI, 2026, 89 transactions).
- **Share of defaults resolved out of court:** roughly 55–65% in the current regime.
- **Chapter 11 duration:** prepack about 2 months, prearranged 4, traditional 11 (Fitch).
- **DIP terms:** roll-up 1:1 typical and 2:1 to 3:1 aggressive, SOFR+7–10%, often PIK, all-in
  above 20% for stressed situations.
- **Administrative costs:** 5–8% of enterprise value in a contested case, ahead of every creditor.
- **Spreads by rating, long run:** AAA 65bp, AA 75, A 100, BBB 150, BB 290, B 450, and below
  investment grade's floor B- 600, CCC+ 800, CCC 950, CCC- 1250, CC 1800, C 2600. Approximate
  medians of the ICE BofA US corporate and high yield OAS indices over the modern period; medians
  rather than any point in time, because they are the anchor a cycle moves around.
- **Required yield while performing,** used to price a generated class: first lien and secured notes at the B spread (450bp), second lien CCC+ (800), unsecured CCC (950), subordinated and HoldCo CCC- (1250), over SOFR at 4.35%. One notch per step of subordination follows how the agencies rate junior debt below the issuer; the spreads are the grid above.
- **Cost of carry:** coupons accrue on a 360-day year. Borrow on a short is 50bp a year on
  market value: Asquith, Au, Covert and Pathak, "The market for borrowing corporate bonds",
  *Journal of Financial Economics* 107 (2013), find a mean of 33bp and a median of 18bp across
  ratings, higher for lower-rated bonds; 50bp is a modest allowance for a universe rated B and
  below. Carry as a line in a long/short: Gatto ch. 19, pp. 534 and 558. IRR and MOIC: Gatto
  ch. 3, pp. 109 and 111.
- **In-group / out-group gap in a non-pro-rata exchange:** 11-15 points (Pari Passu estimates).
  Empire Today (Pari Passu Ed. 176): the ad hoc group exchanged at 93 against 82 for the
  out-group, and 2024 LMEs typically gave non-group lenders a 10-15 point worse exchange. Quest
  Software (Pari Passu Ed. 145): 92 against 77. Halcyon resolves at 45 against 32.
- **Early consent / early tender payment:** $30 per $1,000 face (300bp) to holders who answer
  by the early deadline, nothing after it. The deadline is ten business days after launch: Rain
  Carbon's 2023 tender for its 7.25% senior secured notes, offer dated 26 July, early tender
  deadline 9 August, $30.00 early tender payment (company press release, PR Newswire, Aug.
  2023); the same $30 appears in Glencore's 2016 and United Technologies' 2020 tenders. This
  is the bond-tender convention applied to a loan consent; no loan-specific source was found.
- **Late joiners' exchange ratio:** the out-group's discount to par in the cited exchanges is about 0.84-0.88 (Empire Today 82 against 93; Quest 77 against 92). Halcyon's letter opens at $780 per $1,000, below that range because a letter is an opening; the table (`career/table.py`) can reach the range and, with every argument, a little above it.
- **This universe's own distribution,** measured across all 54 and the reason the rating scale is
  the distressed one: median reported net leverage 9.3x, median interest cover 1.1x, minimum
  leverage 5.7x. Nothing here is investment grade and the screen should not pretend otherwise.

## Tests that hold it

`test_situations.py`, `test_procedural.py`, `test_reproducibility.py`, `test_accounting.py`,
`test_reporting.py`, `test_macro.py`, `test_distress.py`, `test_lme_gap.py`, `test_credit_bid.py`, `test_blockers.py`.

- Statement identities to within a billionth; DSO and days payable in survivable bands; workbook debt equal to 10-K debt; instrument balances summing to reported debt.
- Stated recoveries within 20 points of a mechanical waterfall; plan flows tie to recoveries and never exceed the estate; the path permitted by the case's own flags; every write-up 300+ words for all 54, the authored business write-ups quoting each segment's revenue and the corporate cost from the 10-K; all 48 generated names held to the authored six's standard; each generated write-up 300+ words, no sentence shared by more than half the names, the business write-up quoting the 10-K's own segment note, and no write-up carrying the resolution or a covenant the document lacks; the universe not uniformly distressed (six names below 70, six above 85, four stages, four resolution paths, six sectors).
- The stack: median four classes, six or more names with five, eight with a subordinated layer, fifteen with a second lien, six with two pari passu unsecured series; ordered senior first, unique names of at most 30 characters, pari classes recovered alike and the richer promise never quoted lower, the bottom of a deep stack trading well below the top, PIK named as PIK, maturity and months agree; changing `STACK_STREAM` moves no statement, document, comp or path.
- Macro: flat cycle quotes every tranche at the author's price to the cent; screen and fill agree at non-zero cycles; rating discriminates, no investment grade.
- The endings: 180+ words and a 70+ word lesson per name; the name's own resolution value, every class's price and outcome, the quoted clause and the DIP in the text; no sentence in more than a quarter of names; a restructuring impairs someone and a recovery leaves every class near par; the group gap 11-15 points, conserving, and stated, and a dividing path only where a class is partly paid (else a prepack); recoveries at most 30% of names and mostly cyclicals; a DIP in court, no plan equity out of court; the lesson names the best trade as computed from prices and outcome; `ENDING_STREAM` moves no statement, quote or path.
- The paths: at least three uptiers, drop-downs and non-pro-rata exchanges, no path above 40% of names, and 45-75% of defaults among names not yet in a process resolved out of court (the cited 55-65%); changing `PATH_STREAM` moves no statement, quote or document.
- The credit bid (`test_credit_bid.py`): drawn only for the three archetypes it fits and only where the document lets the agent credit bid; every class's final price is the player's `recovery_at` at the stated value, costs and DIP; the bidder is the fulcrum, secured, partly paid and the only class whose flow is the business; classes ahead repaid in cash, classes behind paid only what the price leaves and never more than the buyer; where the bidder does not fit, no credit bid; changing `CREDIT_BID_STREAM` moves only the term and the outcome. Each test mutation-checked.
- Halcyon's gap inside 11-15 points and the split conserves the 39-cent pool; the consent ladder is the cited 300bp convention.
