# Distressed — specification of record

History, incident write-ups and the reasons behind past fixes are in `docs/history.md`; read the relevant section there before touching that area (headings keep their §1.1x numbers, which this file cites).

A training application for credit and distressed investing. This file is the lean spec: what it is for, what has been decided, what exists, and what has not been built. `README.md` is the user-facing guide to running and playing it.

Last updated: November 2026.

---

## 1. The objective

Vinh is a second-year NYU Stern student concentrating in finance and accounting, interning in
credit at a commercial bank, recruiting toward credit and restructuring. The application exists
so he can **practise the process of credit and distressed investing**, not to run a fund and not
to look like a terminal.

Stated requirements, in his words, consolidated:

| # | Requirement | Status |
|---|---|---|
| 1 | Mimic the seven steps from *The Credit Investor's Handbook* when evaluating a company | Built |
| 2 | A pool of companies at different points in time | Built: 6 deep cases + 100 procedural |
| 3 | Real-life context per company: financials, industry, current situation | Built |
| 4 | Financials not overly complex but substantial, with challenges | Built: 3 years + deliberate traps |
| 5 | Make investment decisions, long and short | Built |
| 6 | Feel like a real trading floor, with live news running | Built: tape advances on a timer |
| 7 | A spreadsheet with a template for analysing the financials | Built: Workbook page, Excel export |
| 8 | A system that evaluates performance | Built: Scorecard |
| 9 | A library of hints and resources | Built: Library page + per-step hints |
| 10 | Mimic how companies resolve through LME or bankruptcy | Built: 5 resolution paths |
| 11 | Beginner-friendly interface | Built: plain-English explanation on every step |
| 12 | Visual quality comparable to professional finance software | Built: component library, 4 themes |
| 13 | A game where I do not feel limited by choice | Built: 54 names, triage under an eight-hour day |
| 14 | Imitate the hedge fund workflow: analyse, decide, manage a book against live events | Built: the Desk day loop |
| 15 | A character I control | Built: rank, three reputation stats, a persistent save |
| 16 | The desk does not open when I am not at my computer | Built: the world runs on the real calendar; nothing resolves without you |
| 17 | Technical modelling practice, because he values it and wants more of it | Built: three drills built in real Excel and graded by the game |
| 18 | Things to practise judgement on | Built: five calls per case, marked twice — coherence at the committee, correctness at resolution |
| 19 | Sound that fits the game | Built: synthesised in the browser, no asset files, mute persists |
| 20 | Depth per company, and financial analysis that reflects what an analyst actually does | Built: quarters, segments, covenant compliance, and filings to extract from |
| 21 | Filings to work from, rather than having the first hand laid out | Built: a 10-K and three 10-Qs per name; the drills hand over an empty sheet |
| 22 | A week with a shape, and a cost to grinding it flat | Built: ten half-days, two late nights, burnout |
| 23 | Know how sure to be, not just whether you were right | Built: every range carries a stated confidence, scored on CAL |
| 24 | A market under the names, so a price has something to be cheap against | Built: a credit cycle, a curve, and a spread grid by rating |
| 25 | An office that reads as an office, with colleagues and a boss | Built: a window wall, a desk bank, nameplates, a corner office; the sky follows the time of day and the credit cycle |
| 26 | Music | Built: generative, synthesised, no asset files, `N` to turn it off |
| 27 | Deadline pressure that survives a week away from the desk | Built: two clocks — the world on the calendar, a decision's countdown in days you work |
| 28 | A first case that teaches the process before the desk tests it | Built: the guided case — Calderon alone on a separate save, the MD coaching each of the seven steps (`PRACTICE`, `GUIDE`); offered at first log-on, with the committee's read of each call given at once |
| 29 | A game with soul: people with personality, and a sim layer around the analyst | Building. Built: the floor — four colleagues and the MD with voices, portraits and rapport (`career/floor.py`); deal toys on your desk; the floor's mood following the credit cycle; Tom taking the other side of your commitments; an intern in season (`career/intern.py`); the management call (`career/mgmt.py`, `MGMT`). Next: the career shown in the room, set-piece moments, the day's rhythm (§9) |

**The design tension to hold.** Reference screens he admires (Bloomberg YAS, institutional
dashboards) are *monitoring and calculation surfaces* for people who already know the process.
This is a *learning surface*: it needs sequence, explanation, a right answer and feedback.
Density is not a goal. Do not copy terminal density for its own sake — it would make the app look
more professional and teach less.


### 1.1 The terminal in brief (full account: `docs/history.md` §1.1 onward)

The office is a canvas and the terminal is DOM text; sitting at your desk hands over from one to the other. Screens are *blocks* in `web/terminal.py` (head, rule, text, note, kv, table, bars, tabs, fold, readout, chips, spark, calcurve, guide, and drawn ones `fulcrum`, `flow`, `lmeview`), so a screen is a function plus a line in `SCREENS`, with no front-end work. 36 screens exist; `HELP` lists them grouped by process step. The command line takes a ticker, a function, or both (`CALD CAP`), plus `B 1 5`, `S 1 5`, `COMMIT`, `ADV n`, `XL n`/`GRADE n`, `CALL FULCRUM|EBITDA|EV|LME|VIEW` (`CALL EV 900 1150 80` carries a stated confidence), `SIGN`/`DECLINE`, `EX n`, `ASK n n n`, `LATE`, `RESET` / `RESET CONFIRM`, `PRACTICE` / `PRACTICE EXIT` / `PRACTICE RESTART`. Back is the BACK button, OFF or the backtick, never Escape (it exits full screen on a Mac); `F` toggles full screen, `M` mutes, `N` toggles music.

Rules that hold across the screens:
- Reset never deletes: `RESET CONFIRM` renames the save with a datestamp and moves the graded workbooks to `models/archive-<stamp>`; renaming back restores the campaign.
- The guided case (`docs/history.md` §1.1c-undecies) is a second campaign on `data/practice.json` with its own lock and workbooks in `data/practice-models/`; it never reads, writes, renames or archives `career.json` or `models/`, and `RESET` inside it restarts only the practice. Calderon alone, hours topped up, every gate intact. The script is data in `career/guided.py`; progress is read from the save; nothing the MD says before `COMMIT` carries the resolution, and the debrief opens only after it. The first log-on offers it as the default start (`login(name, "guided")` goes through `enter_practice`). In practice each `CALL` is answered at once with `judgement.review`'s finding for that call, and a red line stays on the strip while any finding argues; it never blocks a step (`docs/history.md` §1.1c-undecies, 1 Dec 2026).
- Gated screens charge hours; filings are public and free, the processed analysis is gated. Screening (`DES`) shows public figures only and never a fulcrum, LME structure or recovery.
- Every printed price is the mark (`_px(g, s, tranche_id)` / `Book.quote`), never `tranche.bid`. Macro adjustments are multiplicative around zero; cycle zero reproduces the author's prices to the cent.
- Quarters sum exactly to annual lines; Q4 is derived, never filed; run-rate is like for like, not Q4 x 4. Covenant EBITDA solves the circular add-back cap (base / (1 - cap)).
- Two clocks: the world runs on the calendar; a decision's countdown runs on desk days (`roll_day` is the only place `Clock.desk_day` accrues). The whole step-down ladder is printed on the offer the day it arrives. A lapse is a decline.
- Calibration: interval score (Winkler 1972) plus overconfidence on `CAL`; `width_allowed` scales with stated confidence (default 80% = 2.02x).
- Drills: a model with every number right and no formulas fails the gate. `fin`, `debt`, `wf`, `ltm`, `cov`, `val` unlock `filings`, `model`, `capstruct`, `comps` and charge no hours. A drill may decline a name (`Drill.applies`). Cash flow cells are handed over as cash effects (a build is negative).
- Week: ten half-days, forty hours, two late nights; burnout signs you off for a week, never ends the career (`career/week.py`).
- The book carries (`docs/history.md` §1.1c-decies): longs earn the cash coupon by days held, shorts pay it plus 50bp borrow, defaulted or in-court paper pays nothing (only the DIP pays in Chapter 11), PIK accretes to face. Callers pass `Clock.world_day` in; no day means the old book exactly. `DBRF` and `PORT` show carry, IRR and MOIC (Gatto ch. 3). Resolution prices never change.
- The floor (`career/floor.py`, verb `actions.talk`): Marcus, Hana, Tom and Ade, plus Elena, talk about what is on your tape. Hearing them is free; answering costs 15 minutes, once per person per day. Rapport (0 to 3, starts at 1) is access only: at 3 a colleague takes time off one piece of work (`floor.HELPS`), never anything else. Lines are built from public news, the mark and counts of your own work; `tests/test_floor.py` probes every line on all 54 names for the resolution.
- The room (`tests/test_room.py`): the floor's mood is `Macro.weather` mapped to easy, steady, tense or panic (chatter, ringing phones, red on the monitors), never a price. Every resolved case leaves a deal toy on your desk, cracked for a loss (`floor.shelf`). When you commit with a position, Tom takes a side from the mark alone (long below 60, a fixed contrarian streak on a third of names); `World._settle_floor` writes in who was right on resolution day, because `floor.py` never reads an outcome.
- The intern (`career/intern.py`): in January–February and June–August a winter or summer analyst asks one concept question a day (15 minutes, like any talk). The questions are general credit knowledge with figures from §7, never a live name; a right answer is learnt and earns 5 XP, a wrong one is repeated back and Ade corrects it.
- The management call (`career/mgmt.py`, `actions.call_management`, `MGMT`, `ASK 1 3 5`): once per name, after the filings, one hour, three of six questions. The CFO's spin and the filings' figures side by side, every figure tied to the statements; the add-backs' legitimacy weights and the resolution are never read.
- Prose in a system sans, numbers in mono; music and sound synthesised in the browser, no asset files.

### 1.2 The three decisions behind the career layer

Settled deliberately; changing one is a redesign, not a tweak.

- **Time: the world runs on the real calendar; the desk is closed when you are away.** News accrues, prices drift with the credit cycle (§1.1c-sexies), names arrive. Nothing that needs a decision from you is decided without you: invitations, votes and offers park in the inbox and wait. A long absence is capped at 30 days.
- **Character: reputation gates access, never correctness.** Standing, Street and Credibility decide what you can reach (the ad hoc group, counsel's call, committee size). No statistic touches a price, a recovery, a waterfall or a fulcrum. `test_career.py` reads the action layer's source and fails if it mentions them.
- **World: procedural for breadth, authored for depth.** The six authored cases arrive in the first fortnight; 48 generated companies after that, first-class everywhere.
- **The constraint that makes it a game.** A day holds eight hours; covering one name properly (screening, six pieces of work, memo, committee) costs 18.5 hours. Twelve names are on the screen by the end of the first fortnight and fifty by the sixth month. Choosing which to drop is the job.

---

## 2. Non-negotiable principles

1. **Engine before interface.** Capital structures, cash flows, the waterfall and the book must
   reconcile mathematically, with tests proving it, before anything is drawn.
2. **Every stated outcome must be defensible.** A case's recoveries must be reproducible from its
   enterprise value and capital structure. Tests enforce this to within 20 points, and the
   narrative must explain any negotiated difference.
3. **Explainable.** Any number on screen can be traced: why a tranche recovered what it did, why
   a yield is meaningless, which clause permitted a transaction.
4. **Fictional companies, real mechanics.** Every issuer is invented. The document language,
   transaction structures and outcome statistics come from real market practice and are cited.
5. **Reproducible.** One seed drives the procedural universe. Each company has its own random
   stream, so company C017 is identical whether the universe holds 20 firms or 200.
6. **Beginner-first language.** Every step opens with what it means in plain English before any
   jargon. Never assume the term is known.
7. **Access, not correctness.** No *statistic* may make an analysis right or wrong:
   Standing, Street and Credibility open doors and nothing else. What is judged on merit
   is the memo — its coherence before the outcome, its correctness after.
8. **Nothing is *decided* while the player is away.** The world moves: news accrues,
   names arrive, prices drift. A decision the player has not taken waits indefinitely.
   The one thing that completes on the clock is a case they already committed to — that
   is not a decision taken without them, it is the consequence of one they took.

---

## 3. The seven-step process

From Michael Gatto, *The Credit Investor's Handbook* (Wiley, 2024), Part Two. Step titles below
are the book's own chapter titles, verified against the published table of contents. Step 3 is
split into (a), (b) and (c) as it is in the book.

| Step | Title | Deliverable in the app |
|---|---|---|
| 1 | Sources and Uses | Sources and uses table; who is selling and why |
| 2 | Qualitative Analysis | Scorecard across Gatto's eight business risks; management view |
| 3(a) | Financial Statement Analysis — Profitability | Add-back bridge; a defensible EBITDA |
| 3(b) | Financial Statement Analysis — Cash Flow and Liquidity | FCF build, maturity ladder, runway |
| 3(c) | Financial Statement Analysis — Capital Structure | Cumulative leverage through each tranche; balance sheet flow |
| 4 | Forecasting | Base and downside cases with projected ratios |
| 5 | Corporate Valuation | Football field; identified fulcrum security |
| 6 | Structuring and Documentation | Covenant and basket sheet; which LME structures are available |
| 7 | Investment Recommendation and Credit Committee Memo | Thesis, risks, exit trigger, recommendation |

**The book is on disk.** `reference/credit-investors-handbook.pdf`, split by its own
bookmarks into one file per chapter under `reference/gatto/` (git-ignored, copyrighted).
Before writing a step screen, a case, a drill or a teaching note that leans on the
framework, pull the chapter rather than working from the titles above:
`.venv/bin/python tools/gatto.py step 6`, `chapter 16`, `section 12 covenants`, or
`search "credit bid"`. Cite the chapter and page; never copy the prose.
`tests/test_reference.py` holds `analysis/steps.py`'s chapter numbers to the book's.

Gatto's eight business risks, used verbatim in Step 2: secular decline, competitive dynamic,
cyclicality, regulation, customer concentration, product concentration, fad or fashion,
commodity exposure.

---

## 4. Architecture

```
career/       model.py (character, clock, inbox, save), actions.py (the verbs),
              world.py (deal flow, catch-up, roll_day), week.py, judgement.py (the calls,
              marked twice), calibration.py, decisions.py (offers on a desk-day clock),
              guided.py (the guided case: practice save, a CALD-only world, the MD's script),
              floor.py (colleagues: what they say, rapport, the time they save you, the mood,
              the deal toys, Tom's bets), intern.py (concept questions), mgmt.py (the CFO call)
situations/   model.py (dataclasses), cases_a.py, cases_b.py (the six cases),
              procedural.py (generated universe), library.py, reporting.py (quarters,
              segments, run-rate, working capital), filing.py (10-K + three 10-Qs per name),
              macro.py (curve, credit cycle, spread grid, rating)
analysis/     steps.py (seven steps), metrics.py, portfolio.py (the book), scorecard.py,
              lme_view.py (before/after waterfall), covenants.py (covenant EBITDA, headroom, cap)
credit/       instruments.py, recovery.py (waterfall), lme.py (what documents permit),
              bondmath.py (yield, spread, duration, accrued)
drills/       core.py (stub builder, grader, gates), ltm.py, three_statement.py, debt.py,
              covenant.py, waterfall.py, valuation.py
web/          server.py (stdlib HTTP over the engine), terminal.py (screens as blocks),
              index.html (pixel office and terminal)
models/       <TICKER>/<TICKER>_<drill>.xlsx (ticker kept in the filename because the file
              leaves the folder); archive-<stamp>/ holds what a reset set aside.
              Practice workbooks live in data/practice-models/, never here
companies/, core/, economy/   the OLD headless Market Map universe; economy/macro_model.py is
              NOT situations/macro.py, which the game uses. See §9.
tools/        gatto.py     reference/  source texts, git-ignored
_attic/       retired Streamlit interface (project is not under version control)
tests/        1,706 tests
```

Stack: Python 3.9+, pandas, numpy, pyyaml, openpyxl, pytest (Streamlit and Plotly dropped 18 Nov 2026). No database required; SQLite export exists for the procedural universe. `play.command` is the only launcher (activates `.venv`, passes `--reload`). One game per save (`data/career.lock`); saves are atomic and a save that fails to read is never replaced.

**Separation:** nothing in `situations/`, `analysis/`, `credit/` or `career/` may import from `web/`. `web/server.py` adds no behaviour: every decision goes through `career.actions.do`, every number through `analysis` and `credit`. `career/` may import from `situations/` and `credit/` but not the reverse; generated situations reach the rest through `situations.library.register`. The engine must stay usable headlessly.

---

## 5. The case library

Six hand-authored cases, each at a different stage, each teaching a different mechanic.

| id | Company | Stage | Resolution | Core lesson |
|---|---|---|---|---|
| CALD | Calderon Stores | Early stress | Drop-down, then non-pro-rata exchange | Documents override credit analysis |
| PINE | Pinewell Health Partners | Deteriorating | Consensual prepack | Sum-of-the-parts changes the fulcrum |
| MERI | Meridian Freight Systems | In Chapter 11 | Contested, settled at mediation | DIP roll-ups; admin costs compound |
| NRTH | Northwind Chemicals | Cyclical trough | Recovers, no restructuring | Distressed is not defaulted |
| HALC | Halcyon Software Group | Pre-LME | Uptier, then Fifth Circuit litigation | The pool is fixed; the LME only divides it |
| TAMA | Tamarind Energy | Post-LME | Chapter 11 fourteen months later | Double dips; LMEs mostly delay |

**Every case must carry:** industry, business and management write-ups of 300+ words each; three
years of statements built from drivers so they reconcile; a capital structure with bid/ask;
credit agreement terms as the Step 6 flags; 10+ dated news items including at least one
single-source red herring; a hidden resolution with per-tranche prices, plan flows and a lesson.

**Deliberate analytical traps,** at least one per case: perpetual "transformation" costs,
unrealised run-rate savings, capitalised development, off balance sheet receivables factoring,
operating leases needing capitalisation at 8x rent, aggressive total-proved reserve figures.

### 5.1 The generated universe

`situations/procedural.py` builds complete `Situation` objects from a seed: ten sectors, seven stress archetypes, three years of statements from drivers (real interest expense), correlated document weaknesses, eleven dated news items with a red herring, and a resolution. Two tested rules: **the resolution is computed, never asserted** (final prices come from the same waterfall at the stated enterprise value); **the path must be permitted by its own document** (`_permits` delegates to `credit.lme.available_structures`). Market EV differs from true EV by up to 30% either way, which is a generated name's edge; in authored cases the mispricing is a specific findable thing.

**To add a case:** copy the shape of one in `cases_a.py`, register it in `library.py`, run the tests; they flag recoveries that do not reconcile, a plan distributing more than the estate, a junior out-recovering a senior, or a path the documents forbid.

---

## 6. Liability management

Step 6 flags determine which structures are available. This is the heart of modern distressed
investing and the part most teaching tools omit.

| Structure | Enabled by | Vote needed | Defence |
|---|---|---|---|
| Uptier / priming | Subordination not a sacred right + incremental capacity | Majority | Blocking position or co-op |
| Drop-down | Trapdoor + unrestricted subsidiary basket | None | Only a J.Crew blocker in the original document |
| Double dip / pari-plus | Uncapped secured intercompany debt | None | A cap in the original document |
| Non-pro-rata exchange | A repurchase exception beyond pro rata tenders | Majority | Blocking position |

Litigation risk turns on two facts the player must find: whether the repurchase exception says
"open market purchase" (read narrowly in *Serta*, Fifth Circuit 2024) or "purchase at any time"
(upheld in *Mitel*, N.Y. App. Div. 2024), and which court would hear it.

---

## 7. Calibration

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
- **This universe's own distribution,** measured across all 54 and the reason the rating scale is
  the distressed one: median reported net leverage 9.3x, median interest cover 1.1x, minimum
  leverage 5.7x. Nothing here is investment grade and the screen should not pretend otherwise.

---

## 8. Verification standard

1,706 tests; new work is not done until they pass. The full itemised list, with the reason each exists, is in `docs/history.md` §8. In brief they enforce:

- Statement identities to within a billionth; working capital agreeing with itself and with the balance sheet (DSO and days payable held to survivable bands); a drawn revolver on the balance sheet, and workbook debt equal to 10-K debt; instrument balances summing to reported debt.
- Waterfall priority and value conservation; stated recoveries within 20 points of a mechanical waterfall; plan flows tying to recoveries and not exceeding the estate; the resolution path permitted by the case's own flags; all 48 generated names held to the authored six's standard; the universe not uniformly distressed (six names below 70, six above 85, four stages, four resolution paths, six sectors).
- Bond math against hand calculations (accrued $21,562.50 on 90 days of 8.625% on $1mm); reproducibility (same seed, same world; one company unaffected by universe size).
- Book: cash and NAV tie through a trade-and-resolve cycle, limits, save/reload; resolution pays exactly the hidden final prices, never early, never uncommitted. Carry: a longer hold earns more on a long and costs more on a short; accrual is path-independent; defaulted and in-court paper pays nothing; the world clock reaches the book; dated flows sum to the P&L and IRR solves NPV to zero; no day passed is the old book. Seven mutations, seven failures.
- Halcyon's in-group/out-group gap sits inside the 11-15 points real exchanges show, and the split conserves the 39-cent pool; the consent ladder is the cited 300bp-to-the-early-deadline convention.
- Gates live in `career.actions.do`, not only the view; `offers` and `do` never disagree; MAT and Step 1 gated; the screening page is nearly twice the pre-screen page and never leaks fulcrum, LME or recovery.
- Judgement: the committee refuses a missing or self-contradicting memo, gives more size for coherent half-work than careless full work; the live readout never contains the resolution EV or answer-key words on any authored case.
- Calibration is a proper scoring rule (a range too wide to miss scores under 25; tight and right beats wide and right by 40; fewer than three estimates refuses to judge).
- Macro: flat cycle quotes every tranche at the author's price to the cent; the screen and the fill agree at non-zero cycles; every printed price is the mark; shut markets mark down, bid-ask widens, debt never above par; rating discriminates, no investment grade, module computes no fulcrum, recovery or waterfall.
- Reporting and filings: quarters sum to annual, only Q4 unfiled, segments reconcile after unallocated cost, every rendered filing figure ties to the engine; covenant picture ties to its table and the breach marker is the first failing date; the add-back cap is solved, not added.
- Drills: each graded against a correct model then broken one way at a time; the correct model's operating cash flow equals the company's own cash flow statement on all six authored names; the valuation grader catches the net-cash sign error, kept outlier comp, management EBITDA, multiple on a PV-10 deal, wrong midpoint, guessed ranks; fulcrum answer must identify exactly one claim, and "none" is right when nothing is impaired.
- Two clocks: desk days accrue only in `roll_day`; a 30-day absence spends no working day; every rung of the ladder is on the offer; fee floors at zero; signing sets the one flag resolution reads and restricts the name; elections cannot be withdrawn; six mutations, six failures.
- LME picture: "before" equals `WF` on all 54; nothing drawn that the document blocks; value conserved; a holdout never ahead of the group; no trace of the resolution in code or screen.
- Screens: every screen in `SCREENS` renders against the real `Game`, unlocked and locked, on four cases; `DES`/`VAL`/`COV` still carry every string in `tests/fixtures/density_before.json`; `DOCS` carries every source quote.
- The guided case: starting it from the first log-on names the real campaign and otherwise leaves it byte for byte unchanged; a full walk, a drill export, a restart and a `RESET CONFIRM` inside practice leave the real save and `models/` byte for byte unchanged; each call's reply in practice is `review`'s finding exactly, and nothing on the desk; the strip's flag is up exactly while a finding argues; a practice career refuses the real path; every script step is reached in order through `actions.do`; no coaching before commit carries the path, a resolution price, the resolution EV, or a six-word run of the narrative, lesson or debrief, and the same probe must find them after resolution; feedback is `judgement.review` exactly; every screen renders in practice with the MD's strip on top. Twenty-two mutations, twenty-two failures.
- Safety: reset archives and cannot grade the prior campaign's workbook; one game per save; a save that cannot be read is never replaced and saves are atomic; the suite never touches `data/` or `models/` (fingerprinted per session).
- Career rules as rules: absence capped, decisions park, one day cannot cover one name, gates refuse without blocking, the action layer never references a price, recovery, waterfall or fulcrum; the week as rules and the week layer never computes with a price or EBITDA.

Interface changes are verified by rendering every page in a browser and reading it. "It compiles" is not verification.

### Lessons that keep recurring

- One fact written down twice with no comparison test (working capital, cash-flow sign, revolver): make one the derivation of the other and test the tie.
- A test that builds the answer the grader expects proves only self-consistency; anchor it to an independent source (the filing, the engine).
- A test that only checks a value appears somewhere cannot catch a second, wrong copy: assert every printed price is the mark.
- Screens or macro exercised only at cycle zero, or only locked, hide the bug; test at non-zero cycles and render every screen for a player who has done the work.
- The suite touching the player's save or workbooks, or two games on one save, loses a campaign; tests run in a sandbox and `Career.load` must never turn a read failure into a fresh start.
- A passing test count is not coverage; confirm each new test by reintroducing the bug and watching it fail.
- Gate by access, never correctness; a picture on a gated screen must use public inputs only, or it becomes an answer key.

---

## 9. Not built, and why

| Not built | Reason |
|---|---|
| Alternate endings per authored case | Next priority. Each of the six is hardwired to one resolution, so replay is memorised. The 48 generated names cover for this in the meantime: they are not memorised because there are too many. |
| ~~Deadlines that park~~ | **Done, 19 Nov 2026.** One offer, deliberately: the Halcyon consent solicitation, on the two-clock design in §1.1c-octies-bis. The mechanism is general — `career/decisions.py` takes an `Offer` with a tranche, a desk-day deadline and a decay ladder — so the remaining five cases are content rather than engine: PINE a restructuring support agreement, TAMA the exchange offer, MERI a plan vote or a DIP objection, CALD the non-pro-rata exchange, NRTH a refinancing tender where declining is probably right. Each needs terms that are genuinely two-sided; an offer always worth taking is a button with a countdown on it. |
| Pari passu between secured claims of one rank | `waterfall` pays them in list order. Only TAMA is affected and its double-dip lesson currently rests on that ordering, so the waterfall drill cannot be scored in full there. Needs a decision on how a double dip is modelled — a guarantee claim alongside the direct one is the faithful version — and then TAMA's outcome re-reconciled. |
| The rest of the sim layer | Agreed in design, 1 Dec 2026: the player stays an analyst, no fund-building, no 3D. Step 1 (people) is built, and from the suggestions list of the same day: deal toys, the floor's mood with the cycle, the intern, Tom as a rival, the management call. Not yet: sell-side dinners that spend a late night for Street and open the axe sheet; a headhunter call once the record is good; colleagues' own threads on the calendar; a broker chat carrying the red herring. Still to do, in order: (2) the career shown in the room — desk moves toward the window with rank, filings and post-its pile up, late nights and burnout visible on the sprite; (3) set-piece moments — committee as a walk into Elena's office, resolution day, first trade, first loss, a year-end review with a bonus from P&L and memo coherence; (4) the day's rhythm — morning chatter, the 4pm tape, the floor emptying on a late night. Each keeps the rules: access never correctness, nothing decided while away, no line carries an answer. |
| The axe sheet | A Street-gated action revealing who holds each tranche. The data is already in `Tranche.note`; the action is not written. |

| More drills | Five exist. An LBO returns model and a basket-capacity model are the obvious next two; each is one file in `drills/` following the same shape. |
| Grading a workbook saved by anything but Excel | The grader needs Excel's cached values. LibreOffice and Numbers may not write them, in which case every numeric check reads empty and only the formula gate passes. Untested. |
| Deleting `run.command` and `run_office.command` | `play.command` is the only launcher. `run.command` started the Streamlit app, `run_office.command` was a shim to `play.command`; both were removed on 16 Nov 2026. |
| ~~Retiring Streamlit~~ | **Done, 18 Nov 2026.** `dashboard/` and `app.py` moved to `_attic/`, and `streamlit` and `plotly` dropped from requirements. It had stopped describing the game: it iterated the six authored cases and never saw the forty-eight procedural ones, and it knew nothing of the five calls, judgement, calibration, the week, quarters, segments, covenants, the filings, the drills or the macro layer. No test imported it. The reason to act rather than leave it was that both interfaces wrote `data/career.json` with no locking, so running them together could lose a campaign. Not deleted outright because the project is not under version control; `rm -rf _attic/` finishes the job. |
| The Workbook | Retired with the dashboard. It was the one page with no terminal equivalent, and the five Excel drills replaced its purpose — a grid you type into teaches less than a workbook you build and have marked. |
| Deciding what to do with `companies/`, `core/` and `economy/` | **Next housekeeping call.** That cluster is the older Market Map universe, separate from `situations/`. Its only UI was a dashboard page, so it is now headless: 668 lines whose only consumers are each other and two tests. `economy/macro_model.py` is also a name collision waiting to confuse somebody, since `situations/macro.py` is the macro the game actually uses. Either give the Market Map a terminal screen or attic the cluster; leaving it as it is repeats the mistake Streamlit just taught. |
| Cases from real historical situations | Highest value, needs EDGAR and docket research per case. |
| Rival investor agents competing for paper | Deferred; the six cases carry the teaching alone. |
| Multi-case portfolio construction and risk | The book exists; concentration and correlation do not. |
| Intraday trading, order types, settlement | Wrong problem. Six decisions, not order flow. |
| Regional and asset-class risk dashboards | Wrong problem. Six names, no regions. |
| A React interface | Possible later; the engine is cleanly separated so the cost is bounded. |

---

## 10. Working conventions

- British-leaning plain English, no exclamation marks, no emoji in the interface.
- Numbers are monospaced, right-aligned, tabular. Semantic colour (green, amber, red) carries
  meaning only and is never decoration; the accent colour is separate.
- The terminal's own palette is in `web/index.html`: amber accent, green/amber/red carrying
  meaning only. The four named themes in `config/simulation.yaml` were Streamlit's and are
  now read by nothing but a `setdefault` in `core/simulation.py`.
- Monospace for numbers, labels, tables and the command line, because they are columns and
  have to align. A system sans for prose, because sentences do not align with anything and
  a typewriter face costs about a third of the reading speed for nothing.
- Every case, number and claim in the interface is either computed or cited. If neither, cut it.
