# Distressed — history and design rationale

Moved out of `CLAUDE.md` so it does not load on every message. Read the relevant section before touching that area. Section numbers match the references in `CLAUDE.md`. Text is verbatim from the former single-file spec; the last part holds the unabridged originals of sections `CLAUDE.md` now carries in compact form.

---

### 1.1 One surface over a headless engine

The office is a canvas and the terminal is not, and the line between them is the point.
Walking, people and furniture are pixels. Financial statements, capital structures, bond
analytics and a maturity ladder are text, and text belongs in the DOM where it can be
dense, selectable and crisp at any size. Sitting at your desk hands over from one to the
other, which gives the two visual languages a reason to exist rather than being a
compromise.

The terminal is driven the way a terminal is driven: function keys along the bottom for
the common screens, and a command line that takes a ticker, a function, or both
(`CALD CAP`), plus `B 1 5`, `S 1 5` and `COMMIT` on the order ticket. Screens are built as
*blocks* in `web/terminal.py` — head, rule, text, note, kv, table, bars, `tabs` and
`fold`, and three drawn ones, `fulcrum`, `flow` and `lmeview` — so adding one is
a function and a line in `SCREENS`, with no front-end work. That is what makes "the
terminal replaces everything" affordable, and 34 screens now exist:

| | |
|---|---|
| **SCRN** names being shown | **STEPS** the seven-step index |
| **DES** situation and why the paper is available | **SU** Step 1 sources and uses |
| **QA** Step 2 the eight business risks | **FA** Step 3a profitability |
| **CF** Step 3b cash flow and liquidity | **CAP** Step 3c capital structure and analytics |
| **FCST** Step 4 base and downside | **VAL** Step 5 football field and market-implied EV |
| **DOCS** Step 6 the document, and each LME drawn before and after | **MEMO** Step 7 the recommendation |
| **WF** waterfall and breakeven EV | **MAT** maturity ladder |
| **TRAD** order ticket | **PORT** the book |
| **DBRF** debrief on a resolved case | **NEWS** the dated tape |
| **PERF** your record and the answer key | **EDU** reference statistics |
| **ACT** what you can do and what it costs | **MSG** messages |
| **XL** modelling drills, exported and graded | **HELP** the function list |
| **FIL** what the issuer has on file | **10K / 10Q1-3** the documents themselves |
| **QTR** the year quarter by quarter, and the run-rate | **SEG** segments and a sum of the parts |
| **COV** covenant compliance, headroom and the cap | **RESET** start again, archiving the old campaign |
| **CAL** calibration: whether your ranges mean what you say | **MACRO** the curve, the cycle, and what each rating pays |
| **WEEK** the week's budget and everything it could be spent on | |

Commands beyond navigation: `CALL FULCRUM|EBITDA|EV|LME|VIEW` to write the memo (the EV
call takes a stated confidence: `CALL EV 900 1150 80`), `ADV n`
to run the clock, `B`/`S`/`COMMIT` to trade, `XL n`/`GRADE n` for the drills, and
`RESET` / `RESET CONFIRM` to start again, and `LATE` to work a late night.

**Reset is two steps and never deletes.** `RESET` reports what the campaign currently
holds — day, rank, experience, the three stats, names covered, cases marked, open
positions, drills passed — and does nothing. `RESET CONFIRM` renames the save with a
datestamp and opens a fresh campaign, telling you on the sign-on screen where the old one
went. Renaming it back to `career.json` restores it exactly. The record *is* the career
layer, so one mistyped word must not be able to end one; nothing in the game ever removes
an archived save.

**The graded workbooks move with it.** Leaving them in place was the first version and it
was wrong: the grader reads whatever workbook sits at the expected path and has no way of
knowing which campaign built it, so a model completed before the reset passed instantly
afterwards, unlocked the research it stands in for, and cost the new campaign none of its
hours. A reset that leaves them is cosmetic. They are moved into `models/archive-<stamp>`
under the same datestamp as the save, so a campaign and the work done for it can be
restored together.

Escape is not the back key: on a Mac in full screen it exits full screen instead. Back is
the **BACK** button, the **OFF** button, or the backtick. Canvas dialogs have a clickable
CLOSE for the same reason. `F` toggles real full screen.

**Both surfaces size themselves to the display,** because this is played on a laptop and on
an external monitor. The office scales the 480x270 canvas to fill the window — fractionally,
not in whole steps, which cost a third of the screen to a border — and the strip left over on
a 16:10 or ultrawide panel is painted as ceiling and floor rather than black. The terminal
derives every size from one variable set from the window height, so the text grows from 13px
on a small laptop to 22px at 4K; the waterfall and the plan of reorganisation scale with the
window width rather than stopping at 860px, which on a 27-inch monitor left the picture small
in the corner of an empty screen.

### 1.1a-bis Depth: quarters, segments, covenants, and documents to extract from

Three annual periods is what a screen shows. It is not what the job runs on, and the
gap was the largest remaining one in the application: every figure arrived pre-extracted
and pre-aggregated, so the half of credit analysis that happens before the model — reading
the document and deciding what each number means — was the half that was never exercised.

**Quarters.** `situations/reporting.py` derives eight quarters per name from the annual
drivers the cases already state, under one constraint that is tested across all 54: the
four quarters of a period sum *exactly* to that period's annual line. Nothing is invented
alongside the cases, so the quarterly grid can never disagree with the rest of the engine.
Seasonality comes from the sector, and the within-year trend from the direction the
business is travelling, so a year that fell six per cent did not fall evenly.

**The fourth quarter is derived, never given.** No company files one. It is the annual
figure less the nine months, and it is where a bad year hides: a full-year adjusted EBITDA
can look survivable while the quarter the company exited on does not. `QTR` shows it
marked as derived.

**The run-rate is measured like for like, not annualised.** Q4 times four is wrong for any
seasonal business, which is most of them. The measure carries the full-year number forward
at the rate of change in the most recent half. On CALD that is 122.8 against a headline of
162.1 — a 24% gap, and the difference between the leverage the market quotes and the
leverage you would take to a committee.

**Segments and a sum of the parts.** Two or three reportable segments per name with their
own margins and multiples, summing to consolidated EBITDA after an unallocated corporate
cost — because that corporate line is exactly what makes a sum of the parts differ from a
blended multiple. The segments move with whichever EBITDA you run them on, which is the
point: across all 54 names, a sum of the parts at management's adjusted number sits 19%
above the enterprise value that actually arrives, and at an honestly adjusted number it
sits 7% below it. Doing the add-back work properly is rewarded by the tool rather than by
a rule.

**Covenant compliance.** `analysis/covenants.py`. Three things it gets right that teaching
material usually skips: credit agreement EBITDA is a third figure, neither GAAP nor honest,
built by adding back what the definition permits — and the permitted run-rate savings are
capped at a share *of the number they form part of*, so the definition is circular and has
to be solved rather than added up. The level steps down, so headroom erodes in a business
that is merely flat. And covenant-lite does not mean nothing to test: the revolver springs
when availability falls through a threshold, which is precisely when it is hardest to pass,
and the incurrence test never goes away because it decides how much more debt can be put in
front of you. The cap varies with how the document was negotiated — 20% where there are
blockers, 35% where there are none — so reading it is a habit rather than a constant. It
bites on 15 of the 54 names.

**Filings.** `situations/filing.py` renders a 10-K and three 10-Qs per name: management's
discussion in management's voice, statements with subtotals, the non-GAAP reconciliation
with every add-back named, and notes for segments, debt, leases and subsequent events. The
traps sit in the footnotes, which is where they sit in life. `tests/test_reporting.py`
parses the rendered documents and asserts the figures tie to the engine, so a filing can
never drift from the thing it reports on. Filings are *not* gated behind research, because
they are public documents; what is gated is the processed analysis, because that is the
work.

### 1.1a-ter The week, and what a screen is for

Two flaws, found by evaluating the thing rather than reading the spec, and fixed together
because each made the other pointless.

**Screening revealed nothing.** `DES` rendered byte-identical before and after the half
hour: the write-up, leverage, interest cover and liquidity were all free. So the action
the design leans on hardest — half an hour to decide whether a name deserves the fifteen
it costs to cover — was a turnstile, and the dominant strategy was to screen everything
on arrival and decide from a page you could already read. Screening now produces the one
page its own blurb always promised: what the cheapest paper costs against what its
seniority has historically recovered, how much debt sits in front of it, the nearest
maturity, the runway, whether the agreement tests anything, and the last of the tape.
Every figure is public — a market price, numbers out of the filing, a published benchmark
— assembled. It is not an answer, and `test_career.py` asserts it never becomes one: no
fulcrum, no LME structure, no recovery. Before the half hour a name now shows what a
board row shows and nothing more.

**The hour budget did not constrain anything that mattered.** It stopped you doing more
today and did nothing about grinding a month flat, which was the strategy the whole design
exists to prevent. The week is now the frame: five days, ten half-days, forty hours, and
two late nights that buy four hours each and are the only way past forty. Burnout rises
with the hours and much faster with the late nights, falls on a quiet week, costs you a
half-day the following week past seventy, and at a hundred for two weeks running signs you
off for one — with the credibility hit, because the committee notices.

Signed off, not fired. Desk Wars ends the career for this; a campaign here can be six real
months old and ending it over a pace mistake is a punishment out of proportion to the
lesson. A forced week costs a week and teaches the same thing. `career/week.py` holds the
rules, `roll_day` is the single place a week can close, and the access-not-correctness line
holds here too — a test parses the module and fails if the code so much as computes with a
price or an EBITDA. Burnout decides how much work you can do, never whether any of it is
right.

`WEEK` is where the budget and the board meet. `ACT` answers "what can I do on this name";
it cannot answer the question the game is actually about, which is "what should I do at
all this week, out of everything on the screen". That comparison now has a home, and it
ends with the line the design has always rested on: *30 more on the screen. You will not
get to them, and deciding that is the job.*

### 1.1c-quater Calibration, and a memo that answers back

Two additions from a close reading of Desk Wars 2, the other recruiting game in this
space. Neither is a copy: both are things this application already had the inputs for and
was throwing away.

**Calibration.** The game already asked for a valuation range and a conviction from one to
five. It marked the range right or wrong at resolution and discarded everything else,
which measures one case at a time and never measures the thing an analyst is actually
trying to acquire — a sense of how sure to be. Every range now carries a stated confidence
(`CALL EV 900 1150 80`), and `CAL` keeps the score across every case that has resolved:
hit rate against what was claimed, bucketed by confidence; **overconfidence**, which is
mean confidence claimed less the rate actually hit; and an **interval score**.

The interval score is the part that matters, because hit rate alone rewards a range from
zero to infinity. It is Winkler's (1972), as set out in Gneiting and Raftery (2007): the
width of the range, plus a penalty for missing that scales with the confidence claimed,
scaled by the outcome so a $4bn name and a $200m name are comparable. It is the standard
proper scoring rule for an interval, which is why it is used rather than something
invented for the occasion. `test_calibration.py` holds the property that justifies it: a
range wide enough that it cannot be wrong scores under 25 out of 100 at every outcome.

The coherence pass ties the two together from the other end. A band is only loose or tight
relative to the confidence attached to it, so `width_allowed` lets a 95% range be 2.40x
wide and a 50% range only 1.25x. Padding a high-confidence range is not caught there; it
is priced on `CAL`. At the default 80% the allowance is 2.02x, which is what the hard-coded
rule was before, so every campaign that predates this is unaffected.

Nothing new is stored. `estimates()` is built from the calls and the closed book that were
already in the save, so a five-month-old campaign has a curve the moment its next case
resolves.

**The live readout.** The committee pass knew everything it needed from the first call and
waited until all five were in before saying any of it — which meant it only ever spoke
after he had stopped thinking. `MEMO` now runs `review()` from the first call and opens
with a strip of cards showing what his own inputs imply: leverage on the EBITDA he chose
against the one management prints, the tranche a waterfall at his own midpoint breaks at
against the fulcrum he named, his midpoint against the market, the width of his band
against the confidence he claimed it at, and the conviction his work supports. A fulcrum
that disagrees with his own valuation is worth knowing before he writes the thesis that
rests on it.

Every figure on it is a consequence of something he typed or a public number. A test
renders the readout for all six authored cases and fails if the resolution enterprise
value, or any word of the answer key, appears anywhere in it.

### 1.1c-quinquies Four more kinds of block

The terminal could draw a table, a bar row, two bespoke pictures and the covenant path.
That was enough to be correct and not enough to be read quickly, so four general blocks
were added, and each is used by more than one screen:

- **`readout`** — a row of cards, each a label, a figure and the half-sentence that says
  why the figure is the colour it is. A `kv` grid states values; this states a value and
  its consequence. On `MEMO` and on `CAL`, and the one the live readout is built from.
- **`chips`** — short status pills, for states rather than numbers. The five calls on
  `MEMO` light up as they are made.
- **`spark`** — forty pixels of line or bar per row, inline. Eight quarters in a table is
  a row of figures to read in order and hold in your head; the same eight as a line is a
  direction you see without reading. On `QTR` (eight quarters of revenue, EBITDA and
  margin, where the seasonality and the year-on-year decline are both visible at once) and
  on `FA` (three years, where the last row is the add-back gap — a gap that widens every
  year is a company whose exceptional costs are not exceptional). The picture never ships
  without the arithmetic under it.
- **`calcurve`** — stated confidence across, the rate actually hit up, the diagonal being
  honesty. The common shape is a line that crosses it: roughly honest where little is
  claimed, overconfident where a lot is.

`SEG` gained a bar row showing what each part is worth against the corporate drag, and the
margin table on `FA` was printing fractions (a 33% gross margin as `0.3`) and `nan` for the
first year's growth; `_df_rows` now takes a `pct` flag and blanks a missing comparative.
`HELP` was one alphabetical run of thirty-odd keys and is now grouped by what you are
trying to do, which is the process it is supposed to be teaching.

### 1.1c-sexies The macro layer: what a price is cheap against

**The flaw this fixed, and it was a large one.** Fifty-four names each carried a bid and an ask
written into the case, and those numbers never moved. `ADV 30` ran the calendar forward a month
and the screen quoted exactly what it had quoted before — while §1.2 of this file claimed that
"prices drift", which was simply not true and had not been true at any point. Worse, there was no
curve under any of it and no cohort beside it, so the first question an analyst asks about a price
— not *is this cheap* but **cheap against what** — could not even be posed. The only route to a
view was the full recovery work, which is two days. That is good practice and it is not how the
job starts.

`situations/macro.py` is the ladder. A policy rate and a credit cycle, both AR(1) from one seed; a
government curve that compresses and inverts as the policy rate runs above its mean; a spread grid
by rating that widens in a drawdown and widens *more* the further down the stack you are, because
CCC gaps while AA barely notices.

**Three properties make it safe to add to fifty-four hand-priced cases.**

*Derived, never stored.* `MacroPath` turns a seed into a fixed sequence of weeks and `at(week)` is
pure. Nothing goes into the save, nothing is migrated, and a five-month-old campaign has a full
macro history the moment it loads — the same trick `calibration.py` uses. A test asserts the save
file contains none of it.

*Cycle zero is exactly the old game.* Every adjustment is multiplicative around zero and week zero
is exactly neutral, so a fresh campaign quotes every tranche at the number its author wrote, to the
cent. `Book.quote` short-circuits at a flat cycle rather than re-deriving. The curve is anchored so
that at cycle zero it reproduces the static `TREASURY` table `bondmath.py` has always used, which
means every spread the game has ever displayed stays where it was until the cycle moves it. All
1,230 pre-existing tests passed unchanged at every step of this work.

*One chokepoint.* `Book.macro` is set by `World.mark_book`, and everything downstream — the order
ticket, NAV, the screening page, market-implied value — reads prices through `Book.quote`. That one
line is the whole of "prices drift". The level moves with the cycle by sector beta, and the bid-ask
widens as the market shuts, because waiting for a better level in a bad market costs you twice.

**The rating, and why it is not the agency scale.** A rating exists so that a price has a cohort.
The first version ran the published agency thresholds and returned CCC for fifty-one of the
fifty-four names. That is not a bug — measured across all of them the median reported net leverage
is 9.3x, the median interest cover 1.1x, and not one name sits below 5.7x. On a scale spanning the
whole market every company here is the same company, and a grid that cannot discriminate is
decoration of exactly the kind §1 warns against. So the scale is the bottom of the ladder, split the
way a distressed desk splits it — B, B-, CCC+, CCC, CCC-, CC, C — with thresholds set to this
population's own deciles. Investment grade stays on the `MACRO` grid for scale only. The spread
anchors are the approximate long-run medians of the ICE BofA OAS indices (§7).

The rating is computed off *reported* EBITDA, deliberately: an agency publishes off the filed
numbers, and the gap between that rating and the one an honest EBITDA would earn is itself part of
the work. Northwind rates C, which is the correct reading of its trailing figures and precisely the
trap that case exists to teach.

### 1.1c-octies-bis Two clocks, and a decision that arrives at you

**The flaw this fixed.** Everything in the application moved when the player moved. He
picked the name, the work, when the memo was written, when to commit, and he could always
buy another half-day. That is most of the job and it is not all of it: a consent
solicitation, a tender, a plan vote and a co-op agreement arrive on somebody else's
timetable, and deciding on work you have not finished is a different skill from deciding
what to work on. `Message.parked` had carried the comment *"a decision waiting for you;
never expires while parked"* since the career layer was written, `World.catch_up` had been
printing *"0 decisions still waiting for you"* at the end of every roll, and **nothing in
the codebase ever produced one**.

**Three clocks, and keeping them apart is the whole design.**

*The world runs on the real calendar.* Prices move, the tape accrues, names arrive. Already
true; nothing to build.

*A decision's countdown runs on desk days* — days he actually sat down. `roll_day` is the
only place `Clock.desk_day` accrues and an absence never calls it, because `Clock.catch_up`
moves the world day directly. That one omission is load-bearing and is commented as such in
both files. Six desk days is six days of work however many weeks of calendar they span, so
**a fortnight away cannot cost a decision**. The pressure is still real, because six desk
days is less than the 18.5 hours covering a name properly takes: the deadline forces a view
on unfinished work, which is what a tender with ten business days on it actually does.

*The terms decay on the calendar, and the offer never expires.* The early consent payment
is 300bp to the early deadline and nothing after it (§1.1c-decies: it was 200bp → 100bp →
nothing until it was sourced), the group fills, the seat goes. Two weeks away costs basis
points and never the case. The rule that keeps this honest: **the whole step-down ladder is
printed on the offer the day it arrives**, and a test asserts every rung appears in the body.
Terms that rot invisibly are a trap, and a trap teaches you to play more often rather than to
think better.

**What a lapse means.** Run out of desk days unanswered and the election is recorded as a
decline, because that is what failing to tender is. `sweep` is called from `roll_day`, so it
can only ever fire on a day he chose to spend elsewhere. Absence is safe; inattention is not.

**Two bugs found on the way, and both mattered more than the feature.** The `join_group`
action promised "you are restricted — you cannot trade this name" and a seat where the
structure is decided. It delivered neither: `Book.joined_group` is the flag `Book.resolve`
has always read to choose between a case's participated and excluded prices, and **nothing
outside the tests ever set it**, so approaching the group bought the sentence and not the
outcome. And the restriction was never enforced in `Book.execute`. Both are fixed, and the
solicitation route sets the same single flag, so the two doors into the room cannot disagree
or double count — answering one closes the other.

**The case is Halcyon, and it had to be.** Its documents already permit the transaction
(majority amendment, subordination not a sacred right), and its resolution already prices
participation at 45 against exclusion at 32 on a base of 39 (41 against 37 until
§1.1c-decies recalibrated the gap to real exchanges). So signing changes what the
paper pays through machinery that was already written and already tested; the decision layer
computes no price, recovery or fulcrum, and a test parses the module, strips the docstrings
and fails if it names one.

`DEC` is the screen: the ladder with a marker on the rung you are standing on, the fee on
your own face at each rung, what you have already forgone by waiting, and both answers in
full. `SIGN` and `DECLINE` cost no hours — deciding is not research. The status bar carries
the working days left and turns red at two, because a clock the player cannot see is not a
deadline.

### 1.1c-octies-ter Working capital agreeing with itself

**Found by playing, not by reading.** Vinh asked why Pinewell's change in working capital
was $(29)M. It was 29 because a case author typed 29, and the balance sheet in the same
10-K said 36: receivables up 27, payables down 9, inventory flat. Two numbers printed a
few inches apart in one document, disagreeing, with nothing reconciling them.

It was on every name. The balance-sheet movement always exceeded the cash flow line, and
Calderon's gap was 42 on a 66 move — not a reconciling item, two unrelated numbers. All
48 generated companies failed the same way, because `procedural.py` drew receivables,
inventory and payables from their own distributions each year and drew `delta_nwc` from
another, so the year-on-year movement was noise with no relation to the cash flow line.

**Why nothing caught it.** `test_situations.py` asserted `cfo == net_income + da -
delta_nwc`, which ties the cash flow statement to itself. Nothing tied it to the balance
sheet it came out of. §8 claimed "balance sheet identities, to within a billionth" and
the identity being tested was the wrong one — worth remembering, because the gap was
invisible for exactly as long as the test count looked reassuring.

**It was not a trap, and the test for that is findability.** Every deliberate trap here
sits in a footnote a careful reader can reach: the transformation costs, the run-rate
savings, the capitalised development, the leases at 8x rent. This had no disclosure of
any kind, no test holding it in place, no mention in §5, and the same sign on all six
names. A discrepancy a player cannot explain after finding it teaches nothing; it only
makes the statements look unreliable, which is worse than plain.

**The fix.** `delta_nwc` is the driver everything downstream reads — operating cash flow,
free cash flow, the runway, the drills — so the balance sheet is derived from it rather
than drawn beside it. Twelve authored lines were corrected and the generator now derives
each year's receivables and payables from the previous year's balance sheet plus the cash
flow line. The correction is split between the two in proportion to their size, because
plugging it all into one drove that line absurd: a 230-day payable on a software name.
Receivables were left alone wherever the case narrative quotes them — Pinewell's DSO
going 70 to 81 to 91 is the whole point of that case, so its plug went on payables.

**And the trap that was already there is now visible.** Pinewell's write-up says
receivables are the thing to watch, DSO has gone 70 to 91, and *"some of it will never be
collected, and the allowance has not moved."* That is the real signal, and an unexplained
7-point break between the statements was noise sitting on top of it. The first instinct
was to add an allowance to reconcile the gap; the case narrative rules it out, since the
point is precisely that the company has **not** taken the provision it should.

Four mutations, four failures, including the one that matters: tying the identity by
plugging a single line passes the reconciliation test and is caught by a separate test
holding days sales outstanding and days payable to bands a real business survives.

### 1.1c-octies-quater The sign on working capital, and a grader marking a right answer wrong

**Found by playing, again.** Vinh built Pinewell's cash flow as net income plus
depreciation *less* the working capital build and got $(21.2)M, which is what Pinewell's
own 10-K prints. The drill marked it wrong. It scored 85% and failed on one line: *"cash
from operations does not add up."*

His model was right. The grader added the working capital cell, and the stub handed that
cell over as a **positive** build, so the model it wanted produced **+$36.8M** against a
real operating cash flow of $(21.1)M. A $58M error, and the difference between a company
generating cash and one burning it — on a name whose whole thesis is that it does not
cover its interest. The `debt` drill carried the same flip in its free cash flow line.

**Why nothing caught it, which is the part worth keeping.** `tests/test_drills.py` builds
a correct model for each drill and asserts 100%. Its reference model carried the *same*
flipped sign, so the grader and its own test agreed with each other and both disagreed
with the engine, which has asserted `cfo == net_income + da - delta_nwc` since the
statements were written and prints $(21.1)M in the filing. **A test that builds the answer
the grader expects can only ever prove the grader is self-consistent.** The mutation suite
did not help either: breaking the cash flow by 40 was caught, because a wrong answer is
still detectable against a wrong baseline.

**The fix.** A cash flow statement lists cash effects and you sum the column, which is how
the company's own 10-K prints the line: a build is negative. Both stubs now hand the cell
over as `-delta_nwc` and label it *Changes in operating assets and liabilities*, the exact
wording of the filing, so a player extracting from `FIL` sees the identical line and the
arithmetic is a straight sum.

The new test does not ask the grader what it wants. It builds the correct model, reads the
operating cash flow out of it, and asserts that figure equals the one in the company's
cash flow statement — across all six names. That is the only form of this test that can
fail when the grader is wrong.

**What this says about the other five, audited rather than assumed.** Four of the six
graders compute their expected answer by *calling the engine function the player is
reproducing*: `ltm` calls `run_rate` and `quarters`, `cov` calls `schedule`, `wf` calls
`credit.waterfall`, `val` calls `football_field` and `with_components`. Those cannot
drift, because the grader and the game read one source. `fin` is now anchored for the
line that had no anchor.

`debt` is the exception and it is structural: it projects three years forward and the
engine does not forecast, so its reference model **is** the specification and nothing
external can contradict it. That is the same shape as the bug above. What can be closed
is closed — the working capital sign is one decision, anchored in `fin` to what the
filing prints, and a test asserts the two drills agree, so flipping one and not the other
fails. The sweep, the revolver and the interest circularity remain self-specified, which
is worth knowing rather than discovering.

### 1.1c-octies-quinquies The drawn revolver that was not on the balance sheet

**Third of the same family, found the same way.** Vinh asked why the Excel stub showed
Pinewell's debt as $1,555M. It is $1,180M first lien plus $300M second lien plus the
$75M drawn on the revolver, and the stub was right. The company's own 10-K balance sheet
showed **$1,480M** and total liabilities of $1,879M: the draw appeared only in the
liquidity note — *"$75.0 million was drawn under the facility"* — and never as a
liability. On **37 of the 54 names**.

`_balance_sheet` read `s.total_debt`, which is the term tranches, and `abl_drawn` sat
beside it unread. The workbook the drills hand over had always used `total_debt +
abl_drawn`, so the two representations of the same capital structure disagreed by the
size of the draw, and a player reconciling the filing to the model could not close it.

The balance sheet now carries **Revolving credit facility** as its own line where there
is a draw, and total liabilities include it. Two tests: the filing's total liabilities
equal payables plus term debt plus the draw plus leases on every name, and the debt the
workbook shows equals the debt the 10-K shows. Mutation-confirmed both by dropping the
line and by hiding it while leaving the total right.

**The pattern across all three of tonight's bugs is one sentence:** every time the same
fact was written down twice, the two copies were authored independently and no test
compared them. Working capital, the cash flow sign, the revolver. The fix in each case
was to make one the derivation of the other and write the comparison as a test, which is
cheaper than finding the third one by playing.

### 1.1c-octies-sexies Two dead screens, and the test that had never been written

**`QTR` showed nothing at all.** Not a gate, a crash. Two faults in one function: the
line binding `qs` and `rr` sat *inside* the `if` block, after its `return`, so it never
ran; and `working_capital` was imported in `scr_cf` and used in `scr_qtr`. Anyone who
unlocked the filings — which is the only way to reach the screen — got a NameError, and
the terminal rendered an empty pane, which reads like a gate rather than a failure.

**Writing the test for it found a second one.** `fulcrum_ladder(s)` reached `g` as a
free variable to get `g.career.book`, so `WF` — the recovery waterfall, the single most
important picture in the application — threw for every case. It is a scar from the
Phase-20 price work: `market_implied_ev` gained a `book` argument, the call inside this
helper was updated to pass it, and the helper's own signature was not.

**1,512 tests passed with both screens dead,** because not one of them rendered a screen
for a player who had actually done the work. The gated path was covered and the open one
was not, which is the same blind spot as the macro suite exercising only cycle zero.

The test now renders **every screen in `SCREENS`** against the real `Game` — not a
stand-in, because a stand-in is how you end up testing a shape the application does not
have — once for a player with every piece of research unlocked and once for a player with
none, across four cases. It cannot be passed by a screen that throws. Both faults
confirmed by reintroducing them.

### 1.1c-octies-nonies The LME, drawn before and after

Step 6 said a drop-down was *available*. It never showed what one *does*, which is the
whole lesson of Calderon: the term loan is covered on any honest valuation, and then the
best asset leaves the collateral pool and it is not. `DOCS` now draws the waterfall twice
on one scale — the stack as it stands, and the stack once each available transaction has
been done to it — with a tab per structure, the value that walked out drawn beside the
stack, and a before-and-after table per claim. A non-pro-rata deal is drawn as what it
is: one tranche split into the lenders in the group and the lenders left out, two
recoveries on the same paper.

`analysis/lme_view.py` does the arithmetic with **public inputs only**, because a picture
on a gated screen must not become an answer key. The unrestricted basket sizes what can
walk out (capped at 45% of value), the incremental capacity sizes what can be primed
ahead, and the Required Lenders threshold is the least that participates. The value is
the player's own midpoint if they have called a range, otherwise what the market implies.
The double dip is not drawn — an uncapped intercompany basket has no figure to size it —
and the screen says so rather than leaving it out silently. On CALD at the market the
drop-down takes the term loan from 100 to 84; the case resolves the excluded lenders at
58, and nothing on the screen says so.

Tests: the "before" is exactly the waterfall `WF` draws, on all 54 names; nothing is drawn
that the document blocks; value is conserved after the transaction; a holdout never beats
a participant holding the same paper; every available structure is drawn or said not to
be; the module's code (docstrings stripped) never names the resolution; `DOCS` carries
no word of any authored case's answer. Three mutations, three failures.

### 1.1c-octies-septies The test suite was eating the campaign

**Found by asking "where is my progress".** Vinh had worked Pinewell — screened it,
worked the industry, called the desk, pulled comps, passed the LTM and three-statement
drills — and the save held `PINE: ["screened"]`, plus Calderon research he had never
done and four Calderon comps excluded. His three PINE workbooks had moved into
`models/archive-20261120-144307/`.

Two tests did it. About a dozen tests built `web.server.Game()` against the **real**
`data/career.json` and overwrote `knowledge.unlocked` to set up a case; one of them,
`test_a_comp_can_be_thrown_out_and_the_field_narrows`, then called `exclude_comp`, which
saves — so every full run replaced the player's research with exactly
`{"CALD": ["screened", "comps"]}`. And the reset test redirected the save but not
`MODELS_DIR`, so `Game.reset` archived the player's real workbooks.

**Why nothing caught it:** no test had ever asserted that the suite leaves the player's
files alone, and each test passed on its own terms. `tests/conftest.py` now redirects the
save and the models folder for the whole session at import (before `web.server` builds
its Game), and an autouse session fixture fingerprints every file in `data/` and
`models/` and fails the run if one changed. Mutation-checked in a throwaway copy: with
the redirection removed, the guard names the save and every workbook. The campaign was
restored from the log; the pre-restore save is kept as
`data/career-before-restore-20261120.json`.

### 1.1c-octies-septies-bis A failed read that replaced the campaign

**Lost on 21 Nov 2026, during a day of edits.** Vinh's save became a new campaign —
"New analyst", day zero, started that evening — with no reset archive beside it. Two
defects did it together, and the trigger was two copies of the game running at once.

`Career.load` caught every exception and returned None, which is also its answer when no
save exists, and `Game._boot` answers None by starting a campaign and **saving it over the
file it had just failed to read**. `Career.save` used `write_text`, which empties the file
before filling it. Both servers — `play.command` on 8777 and a second one on 8778 started
from a shell under the system Python — restart on every source change and save on boot,
so one could read the file while the other was half way through writing it. A single
torn read was enough, and nothing recorded it because the exception was thrown away.

**Why nothing caught it:** a test asserted the behaviour. `test_a_missing_or_corrupt_save
_is_a_fresh_start_not_a_crash` treated "fresh start" as the safe answer to a corrupt
file, without asking what happens to the file when the fresh start is saved.

Now `save` writes beside the file and swaps it in with `os.replace`, so a reader sees the
old save or the new one and never half of one. `load` returns None only when there is no
file; if the file will not read it tries twice more, then sets a copy aside as
`career-unreadable-<stamp>.json` and raises `UnreadableSave`, and the server refuses to
start rather than write anything. `tests/test_save_safety.py`: a corrupt save raises and
is left byte for byte, the game refuses to boot over it, a read that lands mid-write is
retried, and saving never leaves a half-written file. Mutation-checked separately for the
swallowed exception and the non-atomic write.

The campaign was rebuilt from `career-before-restore-20261120.json` with the PINE research
restored; the empty save that replaced it is kept as `career-empty-overwrite-20261121.json`.
Anything done after the afternoon of 20 Nov other than the workbooks, which were untouched,
is not recoverable.

**One game per save.** Atomic writes stopped the corruption but not the lost update: two
servers on one save still meant the second to act wrote its memory over the first's
progress. `data/career.lock` now records the process and port of the game holding the
save. It is taken at boot before anything is read, so a second game stops with a message
naming the first (*"already running … at http://localhost:8778 … close it first"*) and
changes nothing; and `Career.save` itself refuses while a different live process holds
it, so nothing else can write over a running game either. The auto-reload restarts by exec
in the same process and keeps its lock; a lock whose process has gone is stale and taken
over, so a crash never locks the player out. Both live in `career/model.py` and resolve
the save path at call time, so the test sandbox and disposable copies guard their own.
`tests/test_save_lock.py`, three mutations: drop the check in `save`, treat a dead
process as a holder, or skip taking the lock at boot — each fails a test.

### 1.1c-octies-octies Self-play, November 2026: three more anchor prices and four drill faults

A headless pass rendered every screen for all 54 names, locked and unlocked and at three
non-zero cycles, walked all six authored cases from screening to debrief, and graded each
drill's reference model on all 54 names rather than the one the suite used.

- **Three screens still read the anchor price.** `CAP`'s top table (PX, market value)
  sat directly above an analytics table on the mark — CALD's term loan read 85.2 and
  90.98/92.48 on one screen. The office board (`state().screen.px`) quoted the anchor.
  The screening card's *THIS PAPER PAYS* computed its spread at the anchor, and on a name
  either side of 70 it said "priced to a recovery" about paper trading to maturity
  (NRTH at +0.5: "no spread" against a real 1,061bp). The existing CAP test asserted the
  marked price appeared *somewhere* on the screen, which a second copy cannot fail. The
  new tests assert every printed price is the mark. `capital_structure` takes `book=`.
- **The waterfall drill's fulcrum check could not be won on 13 names and could be won by
  typing "e".** It was a substring test either way round, so any fragment of the right
  name scored; and where the estate covers every claim the answer key was empty and
  `ok = want and …` was false whatever was typed — Northwind, whose lesson is that
  distressed is not defaulted, among them. An answer must now identify exactly one claim
  (full name, two whole words, or initials), and "none"/"equity" is right when nothing is
  impaired.
- **The covenant drill was offered where its template is wrong.** It is a leverage
  schedule. MERI's covenants are not operative (it divided by a 0.00x placeholder) and
  TAMA's test is a current ratio (the sheet said divide net debt by EBITDA; the grader
  marked against 2.04). `Drill.applies` now lets a drill decline a name with a reason;
  `XL`, `ACT` and the server honour it.
- **A refused SIGN un-parked the solicitation.** `answer()` resolved the inbox message
  before checking the holding, so selling the loan and typing SIGN left the offer open
  with nothing parked: the status bar said six days, `MSG` and `ADV` said nothing.
- **The resolution line** printed `$-0.4M` and lower-cased "LME" and "Fifth Circuit".
- **A test reference, not the game:** the valuation drill's reference wrote `min(trading)`
  as the low under a formula of `MIN(trading, precedent)`; on MERI it made low equal high.

**Open, deliberately not fixed:** `credit.recovery.waterfall` pays secured claims of the
same rank one after another in list order, not pro rata. Only TAMA has two (the double-dip
loan and the legacy first lien, both rank 2), and its authored outcome — double-dip 100,
legacy 62 — reconciles only *because* of that ordering. The drill's pari passu check
therefore marks the engine's own answer wrong on TAMA. The fix is a modelling decision
about how a double dip is represented (a second claim, or an explicit priority), not a
one-line change; see §9.

### 1.1c-septies The office, as a floor

The room was a wall, two small windows, a clock, a rug and five people standing on carpet with no
desks. It read as a room with people in it rather than a place anyone works.

The back wall is now glass for its whole width, onto a skyline drawn once into an offscreen canvas
at three depths — far, mid and near, each darker and taller, which is what reads as distance — with
lit windows, masts, and a moon. Four colleagues sit at their own desks, each with a lit monitor
whose rows shuffle, a lamp throwing a warm pool across the slab, a mug and a paper stack, and a
nameplate. The player's desk is the best one on the floor and has two screens. A glazed partition
with a doorway cuts off a corner office where the managing director sits — scenery, since the
committee she chairs is already a door on this floor, but a floor without somebody who outranks
everyone on it reads as a co-working space.

The one drawing rule worth recording: the person is drawn first and the desk slab over their waist,
so they read as sitting behind it. The first version drew the desk offset from the person and the
floor looked like a furniture showroom.

### 1.1c-quinquies-bis Density: the answer first, tabs, and teaching that folds

`DOCS` had grown to twenty-six blocks and about thirteen hundred words in one scroll, and it
re-taught Step 6 in full on every visit. §1 warns against copying terminal density; this
was the opposite failure, density of explanation, and it costs the same thing — the
answer is somewhere in the scroll. A demo built on the real Calderon screen came first
(`demo/docs-density-demo.html`): the same content, 61% shorter in the tab you land on.

Two general blocks, so `DES`, `VAL` and `COV` can follow:

- **`tabs`** — several pages of blocks under one screen. The tab is remembered per screen
  in the browser, and with the command line empty the number keys switch tabs, the rule
  `ACT` already used, so a command like `B 1 5` types exactly as before.
- **`fold`** — teaching that is open the first time its screen is opened and one line
  after that. Whether it has been read is decided once per visit, so the redraw after each
  message does not close it mid-sentence. Remembered in the browser, never in the save.

`DOCS` now opens with four cards — can a majority hurt you, what needs no vote, how weak
the document is, the worst hit the LME picture shows — then the step's explanation in a
fold, then *What can be done · The document · Litigation · The exact wording*. Every card
restates something already further down, so the answer key stays where it was. A
document with no blockers used to print BLOCKERS YOU HAVE over nothing; it now says so.

`tests/test_density.py` checks the move against the **sources**, not the old layout: every
quote, note, blocker, structure and its reason, litigation read, the exposure note and the
step's own text are on the screen for all six authored cases. The layout tests failed on
the old screen before it was rebuilt; the content test passed on both, which is the point.

**Then `DES`, `VAL` and `COV`,** from a second demo (`demo/des-val-cov-density-demo.html`)
that counted every block of each old screen into the new layout before any code changed.
`DES` opens with the cheapest paper, its distance from what its seniority has recovered,
the runway and the nearest maturity — read off the one page's own rows rather than
recomputed, so the cards and the table cannot disagree — then the reading notes in a fold
and *The one page · The situation · Business and industry · The tape*. An unscreened name
is untouched. `VAL` opens with what the market implies, your field, where the market sits
in it and how many comps you kept, folds the step and the two method notes, and tabs
*Football field · Comparables · Asset values*. `COV` opens with what is tested, the
headroom now, the first breach in view and what the cap takes, and tabs *The test ·
Incurrence · How the EBITDA was built*; it has no fold, because its notes describe the
company rather than the method.

The guarantee for these three is stronger than for `DOCS`: `tests/density_snapshot.py`
froze every string the old screens showed — 2,682 of them across thirty states, all six
authored cases, with an EBITDA called and a comp thrown out — into
`tests/fixtures/density_before.json`, and the rebuilt screens must still carry every one.
Dropping the tape tab fails it and names the headlines that went. Regenerate the fixture
only when a screen's content changes on purpose.

### 1.1c-septies-bis The window: the time of day, and the market as weather

The window drew one fixed night for the life of a campaign — the moon was drawn above the
strip of canvas the window actually shows, so it was never seen at all — while the market
under the names went through whole cycles. It now carries two things and nothing else.

**The time of day where the player is sitting:** dawn, day, dusk and night from the
computer's clock, with the city's lit windows sparse by day and thinning after one in the
morning. The wall clock shows the real time.

**The credit cycle as weather.** `Macro.sky` maps the five words `MACRO` already prints
to five skies — Wide open clear, Open fair, Normal cloud, Tightening rain on the glass,
Shut a storm with the odd flash of lightning — through one table, `SKIES`, so the room and
the screen cannot describe two different markets. `state()` carries it as `market`. A
glance outside says what kind of market it is before any screen does, which is the only
reason it is there: colour carries meaning, never decoration. It carries no price, no name
and no answer.

The sky is drawn once into an offscreen canvas and rebuilt only when the phase or the
weather changes; rain is a few dozen rectangles a frame over the glass. Motion respects
`prefers-reduced-motion`. `?sky=storm&hour=22` on the URL overrides both, for checking.
Tests: every market state has one sky and a worse market is never a better sky; the
window and `MACRO` agree, moved the way the game moves time; the sky changes at least four
times over ten years. Mutation-checked by giving a tightening market a fair sky.

### 1.1c-octies Prose in a prose face, and music

**Typography.** Everything was monospaced, including the long explanatory notes, which are the
teaching. Numbers, labels, tables and the command line stay monospaced because they are columns and
have to align; sentences do not align with anything and a typewriter face costs about a third of the
reading speed for nothing. Prose is now a system sans at 1.06x the mono size, 1.6 line height, 74ch
measure. The base size went from `innerHeight/72` to `/64`, table rows from 1px of vertical padding
to 3px, and the muted greys were lifted off the floor of legibility.

**Music.** Generative rather than a track, for the same reason everything else is synthesised: no
asset file ships, and a loop you can recognise is unbearable by the fourth hour. One slow pad chord
through a 48-second filter sweep, and a sparse bell line drawn from a fixed scale so nothing can
clash, the next note at a random interval between four and eleven seconds. It ducks at the desk
rather than stopping. `N` toggles it independently of `M`, because wanting the room tone and the key
clicks without music is a reasonable thing to want.

### 1.1c-nonies Three fixes the evaluation found, and the sixth drill

**The order ticket was lying.** The macro layer marked prices for everything the *book*
did — fills, NAV, P&L, all through `Book.quote` — while every screen went on reading
`tranche.bid` straight off the case. At an ordinary friendly cycle `TRAD` printed
Calderon's senior notes at 41.00/44.00 and the book filled at 43.64/46.64. The screening
card, `SCRN`, `CAP` and four of the seven `market_implied_ev` call sites had the same
fault. Everything now goes through `_px(g, s, tranche_id)`.

The reason this survived 1,253 passing tests is worth recording, because it is a lesson
about the tests and not about the prices: the macro suite asserted that *at cycle zero
nothing moves*, and exercised the screens only there — the one case where the anchor and
the mark agree by construction. Every new test in that file now runs at a cycle that is
not zero, and each was confirmed by reintroducing the bug and watching it fail. A test
count is not coverage.

**`VAL` undid Step 3(a).** `football_field` defaults to `s.ltm.adjusted_ebitda` and the
screen never passed anything else, so a player who had just spent `FA` and the `fin`
drill stripping out costs that recurred for three years opened Step 5 and found the whole
valuation rebuilt on the number they had rejected — on Calderon, 318 points of difference
at the top of the range. `VAL` now draws the field on management's number *and* on the
called EBITDA, side by side, which is what `SEG` had been doing all along.

`EX n` throws a comparable out of the set. The set a case hands you always contains at
least one name that is not a fair comparison and the note says so; saying so and acting
on it were different things. The trading/precedent split was positional too — first three
trading, the rest precedents — which put a trading comp into Calderon's precedent range
and a precedent into the trading range on three other names. It now splits on what the
comp is.

**Two gates were open.** `MAT` handed over the whole maturity ladder — every instrument,
size, date and months-to-maturity — to anyone who typed four letters, while `CAP` charged
1.5 hours for the capital structure and the screening card sold "the nearest maturity" as
one of the six facts you pay half an hour for. `SU` gave away 555 characters of case
narrative before screening. Both are closed, and both closures were confirmed by
mutation.

**Comps now carry their components.** `Comp` held a finished multiple and nothing else,
which is a fact to accept rather than a calculation to get wrong. Each one now carries
market capitalisation, net debt, EBITDA, revenue and growth — **back-solved from the
multiple**, so the arithmetic closes on the number already in the case and not one of the
fifty-four revalues. The shape is keyed to the comp's rank by multiple rather than its
position in the list, because position got two of the six authored cases wrong. The
richest comp in every set has **net cash**, so its enterprise value is below its market
capitalisation — the sign error that inflates the top of a first comps table. Four
transactions across the library are priced on PV-10 or per door and carry no components
at all, deliberately: not every precedent gives you a multiple.

**The sixth drill** is what that data was for. `val` hands over an empty sheet: build each
multiple from its components, decide what stays in the set, run the field on an EBITDA you
would defend, and then — the part that is not an investment banking exercise — run the
waterfall at your own low, midpoint and high and write down where value breaks at each.
A 10% move in enterprise value can move the fulcrum a whole tranche, and a range that
spans three of them has not decided anything, which is also what `CAL` charges for width.
Graded against a correct model and then against six specific breaks: the net-cash sign
error, keeping the comp the notes call out, running on management's EBITDA, putting a
multiple on a transaction that had none, a midpoint that is not the midpoint, and guessed
fulcrum ranks.

### 1.1c-decies Time value in the book, Halcyon's gap, and a fee with a source

An evaluation against Gatto and real Pari Passu case studies found three things the game
taught wrongly. Each was cheap to fix and none adds difficulty.

**1. Returns ignored time and coupons.** `analysis/portfolio.py` opened with "positions,
execution, carry and resolution" and had never accrued a coupon. P&L was exit price less
entry price, so a long held for a year earned what a long held for a day earned, and a short
cost nothing to hold. Gatto lays out the cost of carry on every long/short he discusses
(ch. 19, pp. 534 and 558); the game priced it at zero, which teaches the opposite of the
habit a desk spends years building.

*Why nothing caught it:* the book tests asserted that cash and NAV tie out through a
trade-and-resolve cycle, and they did, because nothing accrued on either side. A tie-out
cannot see a cash flow that was never booked. No test held two positions for different
lengths of time and compared them, which is the one assertion that fails at once.

*Now:* a long earns the cash coupon on face by days held (360-day year, the convention
`bondmath.py` already checks against YAS). A short pays the coupon plus a borrow fee of 50bp
a year on the market value borrowed (Asquith et al. 2013, §7). Paper whose maturity reads
"Defaulted" pays nothing, and in Chapter 11 only the DIP pays, read off the tranche and the
stage rather than a new flag. A coupon marked PIK accretes to face at no cost. The book does
not know the date: `web/server.py` passes `Clock.world_day` into `execute`, `World.catch_up`
calls `Book.accrue`, and `World.resolve_due` passes it into `resolve`. A caller that passes no
day gets the old book exactly, so every older test and save keeps its meaning; a save from
before this has no dated history and reports no IRR rather than one solved from half its
flows. Resolution prices are unchanged.

`DBRF` and `PORT` show carry, IRR and MOIC per closed case, on Gatto's definitions (ch. 3,
pp. 109 and 111): IRR the rate that sets the NPV of the dated flows to zero, MOIC cash
received over cash invested. A short is costed as fully collateralised — the sale proceeds
are capital put up and come back as twice the entry less the cover — so long and short
report on one footing, and the flows always sum to the P&L. `tests/test_carry.py`, 25 tests;
seven mutations (no carry at all, a short earning the coupon, no borrow, in-court paper
paying, defaulted paper paying, no IRR, a trade that resizes without accruing first), each
caught. Two of them survived the first draft of the tests and needed one more test each.

**2. Halcyon's in-group/out-group gap was 4 points.** Participants resolved at 41 and the
excluded at 37, on a case whose whole lesson is that the group decides who gets the pool.
Real non-pro-rata exchanges leave 11 to 15 points between the two (Empire Today 93 against
82, Quest Software 92 against 77; §7). A four-point gap taught that the room barely matters.

*Why nothing caught it:* the tests asserted the direction — participated above excluded —
and never the size, so any gap above zero passed.

*Now:* 45 against 32, a 13-point gap. The figures were chosen so the split conserves the
pool: 54% at 45 plus 46% at 32 is 39.0, the aggregate recovery the narrative derives from
$448M against $1,150M. The narrative's "roughly $200M moved" became $170M to match (46% of
$1,150M at 32), and the lesson's "worth four points … cost two … forty-five per cent either
way" became six, seven, and more than a third inside against more than half outside.
`tests/test_lme_gap.py` holds the range, the conservation and the text; mutated back to
41/37, to 45/37 and to 50/32, each fails.

**3. The consent-fee ladder had no source.** 200bp, then 100bp, then nothing, in breach of
§10's rule that every number is computed or cited; Gatto has no entry for a consent fee.

*Why nothing caught it:* the tests checked that the ladder decays and is printed, which is
the mechanism, never where its numbers came from. A test cannot catch a missing citation;
only reading against a source can.

*Now:* the market convention, two rungs: an early tender or consent payment of $30 per
$1,000 (300bp) to holders who answer by an early deadline ten business days — fourteen
calendar days — after launch, and nothing after it (§7). The decay mechanism, the desk-day
countdown and the printed ladder are untouched. The fee is the small part of the decision
and the docstring now says so: the large part is the 13-point exchange gap from fix 2, which
the case already prices at resolution. `test_the_ladder_is_the_market_convention` pins the
rungs; mutated back to 200bp it fails nine tests, and printing one rung fewer on the offer
fails the existing print test.

### 1.1c-undecies The guided case: one name, the seven steps, and the MD (22 Nov 2026)

*Why.* An evaluation of the game against the job found it rigorous and steep. The main
campaign is the job as it is: fifty-four names, an eight-hour day, nobody saying which step
comes next. That is the right test and a poor first lesson. A beginner meets triage, the
week, the calendar, the committee and Gatto's process all at once, and learns mostly that
there is too much.

*What.* `PRACTICE` on the command line opens a second campaign: Calderon Stores alone, with
Elena Vasquez, the MD in the corner office, coaching it. Each step says which screen to
open, what to type, what to look for and what a good answer looks like, cited to Gatto's
chapter and pages. A strip on top of every screen carries her one-line prompt; `GUIDE`
carries the full brief, the whole case as a checklist, and the committee's read of the
memo so far. When a piece of work finishes a step she says so and names the next one.
After resolution `GUIDE` becomes the debrief: the answer computed from the engine, the
calls marked, and what each step should have found on Calderon. `PRACTICE EXIT` puts the
real campaign back; `PRACTICE RESTART` (or `RESET CONFIRM` inside practice) runs Calderon
again and keeps the finished run, renamed.

*Decisions, and why.*
- **A separate save, not a flag on the real one.** `data/practice.json` with its own
  `practice.lock`; workbooks in `data/practice-models/`, outside `models/`, so a practice
  model can never grade in the real campaign and a reset of either cannot touch the other.
  The paths are derived from `career.model.SAVE_PATH` at call time, so the test sandbox
  redirects them with the real ones. `PracticeCareer.save` refuses the real path outright.
  The server holds the real `Career` in memory while practice runs and puts the same object
  back on exit: nothing is written to `career.json` on the way in or out. The `RESET`
  branch for practice sits before everything in `Game.reset`, because everything after it
  archives the real campaign. (`--reload` reboots into the real campaign; `PRACTICE`
  resumes the practice one where it was.)
- **Gates kept, hours refunded.** `PracticeWorld` schedules Calderon and nothing else, so
  no deal flow arrives and no solicitation can (they need a holding in Halcyon). `top_up`
  refills the day and zeroes the week's hours used, so burnout, computed from hours used,
  never accrues. Nothing else changes: the filings still come before the memo, Standing
  still decides whether counsel returns the call, and an Analyst is still outside the
  group, so a long in the loan is paid the excluded price. That is the lesson, not a bug.
- **The script is data, progress is state.** `career/guided.py` holds `SCRIPT`, thirteen
  steps: screening, Gatto's nine (1, 2, 3(a), 3(b), 3(c), 4, 5, 6, 7), the trade and
  commit, the wait, the debrief. Each declares what must be true of the save to be done:
  `k:` a knowledge key, `call:` a call on the memo, `ic`, `committed`, `resolved`, and
  `seen:` a screen opened unlocked. The guide records only two things of its own: screens
  opened (reading is the work of a reading step and nothing else shows it; a locked screen
  does not count) and that `CALL LME` was made, because `Calls.lme` is the same empty list
  before the call and after `CALL LME NONE`. Doing a step early is fine; it is ticked when
  the guide reaches it.
- **Teach what to look for, never the answer.** The Step 6 coaching asks where the IP
  sits, whether value can move to an unrestricted subsidiary, whether there is a blocker,
  whether subordination is sacred and what the repurchase exception says; it never says
  what Calderon's document answers. The test reads every coaching line a player can see at
  every state of a full walk before `COMMIT` and fails on the path label, any resolution
  price of ten or more, the resolution EV, the admin costs, or any six-word run shared with
  the narrative, the lesson, the case's `teaches` list or the guide's own debrief lines. The
  same probe must find the answer after resolution, or it proves nothing. It earned its
  keep on the first run: a Step 6 question and the Step 6 debrief shared a phrase.
- **No second grader.** Feedback before the outcome is `judgement.review`, the committee's
  own coherence check, shown on `GUIDE`; at the committee it is the committee; after
  resolution it is `judgement.mark` via the existing verdict. The test asserts the guide's
  read is `review`'s output exactly.
- **The debrief is computed where it can be.** Management's EBITDA and the house view come
  from `addback_bridge`, the band from `ebitda_band`, the fulcrum and permitted structures
  from `fulcrum_truth` and `lme_truth`, prices from the hidden resolution. The per-step
  prose says what the work should have found and claims nothing the case data does not
  show; the first draft said "no payment default was coming" of a company with notes due
  in fifteen months and a springing maturity on the loan, and was corrected on reading.

*Verified.* `tests/test_guided.py`, 23 tests. Twelve mutations, each caught in a throwaway
copy: the save no longer refusing the real path; the save defaulting to it; `RESET` falling
through to the real reset; practice drills exporting into `models/`; the debrief shown
before resolution; a screen counting as read unopened; a locked screen counting as read;
hours not topped up; the whole universe arriving; a stand-in grader; the strip not drawn;
the LME call read from `Calls.lme`. A planted resolution EV in a Step 5 line is caught too.
In the browser, on a spare port against a copy: the full walk through the command line,
`PRACTICE EXIT`, `PRACTICE` resuming, `RESET CONFIRM` inside practice, and the copy's real
save byte-identical throughout.

*Revised 1 Dec 2026: offered at the door, and the committee answers each call.* Vinh found
it still too much for a first contact, and reading the code agreed. Three things were
wrong. A new player never reached it: the first log-on went straight to the desk, whose
welcome did not mention `PRACTICE`, so the on-ramp sat behind the thing it ramps onto.
Feedback came twelve steps late: the rule that nothing before `COMMIT` carries the answer
had also kept back the committee's coherence checks, which carry no answer at all. And each
step put its whole list on screen at once.

- **The first log-on offers the guided case, as the default.** The log-on box has two
  choices under the name, the guided case first; arrow keys move between them.
  `Game.login(name, "guided")` names the real campaign, saves it, and then goes through
  `enter_practice` — the same door `PRACTICE` uses, so nothing new touches the real save.
  The desk's welcome now ends with a paragraph pointing to `PRACTICE`.
- **A resumed practice takes the analyst's name.** Found while testing the above: a
  practice run left from before a reset resumed under the old campaign's name.
  `enter_practice` now copies the name across on every entry.
- **Each call is answered at once, in practice only.** The reply carries
  `judgement.review`'s finding for that call, word for word, coloured green, red or grey.
  `view` is answered by the conviction check, because the direction itself is not
  something a committee can mark before the outcome. No second grader, and no answer:
  `review` does not know the resolution, and the leak test reads these sentences at every
  state of the walk all the same (they are in `coaching_text`).
- **A red line on the strip while anything argues, and it does not block.** A failing call
  still ticks its step. Blocking would turn the EBITDA band into a guessing game played
  until it went green. The line drops at commit, when the committee has spoken.
- **The trade-off, chosen.** Showing the EBITDA band before the commit makes that part of
  the mark (15 of 100) free in practice. A practice record never reaches the real one, and
  the lesson is worth more than the score. LME correctness, the resolution EV and the
  fulcrum against the outcome stay hidden until the debrief.
- **`GUIDE` is shorter.** The committee's read sits above the brief once there is a call.
  Its table carries the verdict and a short detail; an objection is written out underneath,
  because terminal cells do not wrap and the full sentence ran off the screen. The step
  shows its first question; the rest of the list and every command fold underneath,
  closed even on first sight (`fold(..., closed=True)`).

*Verified.* Seven new tests in `tests/test_guided.py` (30 in all; 1,658 in the suite). Ten
mutations, each caught in a throwaway copy, with the unmutated copy passing as the control:
feedback on the desk; a stand-in grader; the flag not drawn; the log-on ignoring the
choice; practice entered before the name is saved; a resumed practice keeping the old name;
the committee read below the brief; the rest of the list starting open; the whole list
back on screen; the welcome forgetting `PRACTICE`. In the browser, on a spare port against
a copy with no save: the log-on's two choices and arrow keys, straight into `GUIDE`, an
EBITDA call outside the band (red, and the strip's line) and then inside it (green, the
line gone), the walk to the debrief, `PRACTICE EXIT`, and the copy's real save
byte-identical throughout.

*Two glitches the demo showed, fixed the same day.* A command's reply stayed in `TE.msg`
after it was shown, so the next screen opened painted it again; `termGo` now starts every
screen with no message but the guide's. And tables ran past the window: every column
carried a fixed minimum width and no cell wraps, so MEMO's committee table (136
characters), STEPS, NEWS, EDU, ACT and the GUIDE invitation scrolled sideways at 1,024px or
900px. `col(..., wrap=True)` marks a prose column: it wraps and its width stops being a
minimum. Numbers never wrap. The last cell of a row also loses its trailing 14px gap. ACT's
status now shows the whole reason instead of the first forty characters. Checked by
sweeping every screen, on the desk and in practice, for sideways overflow at both widths:
none.

**Handed over a step at a time (2 Dec 2026).** Vinh wanted the guided case to read as the
intro carried on, not as a list. A strip on top of every screen, with GUIDE showing all
thirteen steps, meant the whole route was laid out from the start. Now the MD sits in the
corner (`COACH`, `web/index.html`) with her floor portrait. She arrives right after the
terminal tour's "Let's see." and says only the step in hand. When a step is done she says
so, then gives you the next one. `guided.strip` gained what the card needs (position, brief,
part of the step, the previous step's closing line, her look), and still nothing past the
current step. GUIDE lists only the steps reached ("n more, one at a time"). Held by three
tests in `test_guided.py`, each confirmed by reintroducing its bug.

**A blank page (3 Dec 2026).** Still not guided enough: the corner card said what to do
next, but every screen, key and piece of work was on the desk from the first minute.
Vinh asked that a new analyst be treated as a blank page. Now a screen exists only once a
step has brought it in (NOT YET otherwise, and it does not count as read). The function
keys, HELP and ACT show only what has been brought in. The first time a screen opens,
Elena builds it in front of you, one section at a time, saying what each section is and
how to read it (`guided.LESSONS`). Her words are general, never what this name's section
shows, and are run through the same no-leak probe as the script. Held by five tests, each
confirmed by reintroducing its bug. The same sitting fixed a race in `INTRO`: pressing on
during a card's fade showed nothing and threw on `hold`.
### 1.1c-ter The covenant over time

A compliance table says the company passed on five dates. It cannot show the quarter the
test catches up with the business, which is the only thing anyone wants from a schedule.
`COV` now opens with the picture: solid for what has been reported, dashed for where the
most recent half's rate of change puts it with the balance sheet held flat, gold for the
level stepping down as the agreement says, and a red marker on the first test date that
fails. On Calderon that is four quarters out. Tests assert the drawing and the table
beneath it cannot disagree — every reported point equals its row's metric and level — and
that the marker is genuinely the first failing date rather than the first one drawn.

### 1.1b Modelling drills, in real Excel

The decision worth recording, because the obvious alternative is wrong. A spreadsheet
grid inside the terminal would keep the flow unbroken and teach model *structure*. It
would not teach what a modelling test actually measures: building a debt schedule quickly
with no mouse, F2, F4 anchoring, turning on iterative calculation when the interest
circularity bites. Shipping a browser grid and calling it Excel practice would mislead
him precisely where it costs most.

So the game exports a stub workbook, he builds it in Excel, and the game marks it.
`openpyxl` reads the file twice — once for the values Excel cached, once for the formulas
behind them — which lets the grader mark two separate things: whether the model is right,
and whether it was built or typed.

**The gate.** A model with every number correct and no formulas behind them does not
pass, whatever it scores. `Check.gate` enforces this and `Result.passed` honours it. That
is the rule in a real test; softening it would teach the opposite of the lesson.

| Drill | Unlocks | Teaches |
|---|---|---|
| `fin` Three statement and the add-back bridge | `filings` | Chaining the statements, and taking a defensible view on each add-back rather than management's |
| `debt` Debt schedule with a cash sweep | `model` | Roll-forwards, interest on average balances, the sweep, the revolver, and the circularity |
| `wf` Recovery waterfall | `capstruct` | Admin costs off the top, priority, pari passu, deficiency claims rejoining the unsecured pool, the fulcrum |
| `ltm` LTM build and run-rate, from the filings | `filings` | Extraction. Nothing is given: the figures come out of the documents, the fourth quarter is derived, and the conclusion is a like-for-like run-rate rather than a quarter annualised |
| `cov` Covenant compliance schedule | `capstruct` | Credit agreement EBITDA including the circular cap, step-downs, and the cushion in EBITDA terms — the one line anyone quotes |
| `val` The comp set, and what your range does to the fulcrum | `comps` | Enterprise value from its components, a comp set chosen rather than inherited, the field run on a defensible EBITDA, and the waterfall at your own low, mid and high |

**Three of the six hand over an empty sheet.** `ltm` gives no figures at all: the stub is
labels and blank cells, and every number has to be read off `FIL`. That is deliberate and
it is the newest decision in the application. Giving an analyst a clean table of inputs
tests modelling and skips diligence, and diligence is where the mistakes are made. The
grader marks the extraction itself against the documents, so a model built on a figure
that is not in the filing is wrong before it starts.

A pass unlocks the research it stands in for and charges none of the day's hours, because
the player did that work the harder way, in the tool the job uses.

**The grader is itself tested against a right answer.** `tests/test_drills.py` builds a
correct model for each drill using a fixture that injects formulas alongside cached values
the way Excel saves them, and asserts 100%. It then breaks each model one way at a time —
interest on opening balances, a gap between years, a sweep through the minimum cash,
a junior paid before a senior, a balance sheet that does not balance, every add-back taken
in full — and asserts the right check catches it. An untested grader is worse than none:
it teaches the wrong lesson with authority.

### 1.1c Judgement: the calls, marked twice

**The flaw this fixed.** For most of its life the game measured attendance. It tracked
whether you had *done* the filings, not what you *concluded* from them, and the committee
sized you on how many research keys were unlocked. Grinding every piece of work on every
name was the dominant strategy. `analysis/scorecard.py` had the right shape all along —
`fulcrum_call`, `ebitda_call`, `lme_calls` — and nothing but the retiring Streamlit page
ever used it.

Five calls now have to be written down before anyone will give you size: where value
breaks, the EBITDA you would defend, your valuation range, which liability management
structures are live, and your direction with a conviction from one to five. They are
marked twice, and keeping the two apart is the point:

**Coherence**, at the committee, before anyone knows the answer. Is the EBITDA inside a
band you could argue for? Does a waterfall at your *own* midpoint produce the fulcrum you
named? Do you have a view on the documents without having opened them? Is the conviction
more than the work supports? Approved size scales with this, not with hours.

**Correctness**, at resolution. Fulcrum against `fulcrum_truth`, EBITDA against
`ebitda_band`, your range against the enterprise value that actually came in, your LME
calls against `lme_truth` on an F1, and your direction against the money.

You can be perfectly coherent and badly wrong — on CALD, 85% coherent and still down,
because the documents let collateral leave the estate. That is the ordinary condition of
the job and the reason the two marks are reported separately. `PERF` tracks the hit rate
on each call across every closed case; the fulcrum rate is the one worth watching.

`career/judgement.py` holds both passes. `career/actions.py` calls `review()` without
naming a price, a recovery or a fulcrum itself, so the access-not-correctness test still
holds: reputation still opens doors only, and it is the *memo* that is judged on merit.

### 1.1c-bis The two pictures

`WF` draws the capital structure as a stack with the value line through it: senior at
the bottom, each rank a band sized by its claims, filled to its recovery, the fulcrum
outlined. Claims of equal rank share one band because that is what pari passu means. A
slider moves enterprise value across 25 real waterfalls computed server-side, so the
fulcrum visibly migrates; the step nearest the market is the market exactly, so the
picture and the table beneath it cannot disagree. `DBRF` draws the plan of reorganisation
as a two-column flow — what each claim was, what it became, cancelled claims in red.
Both are inline SVG; neither needs a charting library.

### 1.1d A clock you can move

`ADV 30` runs the world forward thirty days, resolving anything that comes due. Before
it, the only way to spend a day was to end one, and resolutions landed 140 to 546 days
after you committed — the game could not reach its own ending. Resolution clocks are also
halved against the real durations in §7, which stay on `EDU` as the thing being taught
rather than a timer to wait out.

### 1.1e Sound

Synthesised with the Web Audio API, no asset files: brown-noise room tone under a 54 Hz
hum on the floor, ducked when you sit at the desk, plus a vocabulary of short events —
key clicks, a boot sequence, a logon chord, fills, the committee's verdict, the clock,
and a rising or falling figure when a case resolves. Quiet by design, since this runs for
hours beside real work. `M` mutes from the office, the note button from the terminal, and
the choice persists in `localStorage` inside a try/catch.

### 1.2 The three decisions behind the career layer

Settled deliberately, and the rest of the design follows from them. Changing one of these
is a redesign, not a tweak.

**Time model — the world runs on the real calendar; the desk is closed when you are away.**
Days pass whether or not you play. News accrues, prices drift with the credit cycle (§1.1c-sexies
— for most of this project's life that claim was false, and it is worth remembering that it sat
in this file unchallenged for months), and new names arrive. But
nothing that needs a decision from you is decided without you: a lender group invitation,
a plan vote, an exchange offer all park in the inbox and wait, indefinitely. You can lose
time. You cannot lose a decision you were never offered. A long absence is capped at 30
days so that a fortnight away is not a punishment.

**Character — reputation gates access, never correctness.** Standing, Street and
Credibility decide what you can *reach*: whether the ad hoc group admits you, whether
restructuring counsel returns the call, how much size the committee approves. No statistic
anywhere touches a price, a recovery, a waterfall or a fulcrum. `test_career.py` enforces
this by reading the source of the action layer and failing if it so much as mentions them.
Analysis is judged on its merits, always.

**World — procedural for breadth, authored for depth.** The six hand-written cases arrive
in the first fortnight because they are the ones worth your first weeks; 48 generated
companies arrive after that. A generated name is a first-class case everywhere: the
Trading Floor, the Situation Room and the Workbook all list it, and the seven steps work
on it unchanged.

**The constraint that makes it a game.** A day holds eight hours. Covering one name
properly — screening it, the six pieces of work, a memo and the committee — costs 18.5
hours, so most of half a week. Twelve names are on the screen by the end of the first
fortnight and fifty by the sixth month. You will never cover them all, and choosing which
to drop *is the job*. That is where "not limited by choice" actually comes from: not from
a wide menu, but from a budget too small for it.


---

# Unabridged originals of sections compacted in CLAUDE.md

## 4. Architecture

```
career/       model.py (character, clock, inbox, save), actions.py (the verbs),
              world.py (deal flow, catch-up, roll_day), week.py (half-days, late
              nights, burnout), judgement.py (the calls, marked twice),
              calibration.py (whether the confidence on a range is worth anything),
              decisions.py (decisions that arrive at you, on a clock you did not start)
situations/   model.py (dataclasses), cases_a.py, cases_b.py (the six cases),
              procedural.py (the generated universe), library.py,
              reporting.py (quarters, segments, run-rate, working capital),
              filing.py (the 10-K and three 10-Qs each name has on file),
              macro.py (the curve, the credit cycle, the spread grid, the rating)
analysis/     steps.py (the seven steps), metrics.py (the arithmetic),
              portfolio.py (the book), scorecard.py (performance),
              lme_view.py (what a transaction does to the waterfall, before and after),
              covenants.py (credit agreement EBITDA, headroom, the add-back cap)
credit/       instruments.py, recovery.py (waterfall), lme.py (what the documents permit),
              bondmath.py (yield, spread, duration, accrued)
drills/       core.py (stub builder, grader, gates), ltm.py, three_statement.py,
              debt.py, covenant.py, waterfall.py, valuation.py — drills in real Excel
web/          server.py (stdlib HTTP over the engine), terminal.py (screens as blocks),
              index.html (the pixel office and the terminal)
models/       <TICKER>/<TICKER>_<drill>.xlsx — one folder per company, since six
              drills across fifty-four names is a flat directory nobody can read. The
              ticker stays in the filename too, because the file leaves the folder:
              opened in Excel, attached to something, found again in a downloads pile
              where `fin.xlsx` means nothing. archive-<stamp>/ mirrors the same shape
              and holds what a reset set aside.
companies/    the older procedural universe, headless since the dashboard went: its only
              consumers are core/ and two tests. See §9.
core/         simulation runner, event log, seeded random streams
economy/      macro_model.py — the OLD macro, for the companies/ universe only. Not to be
              confused with situations/macro.py, which is the one the game uses. See §9.
tools/        gatto.py — the handbook pulled by step, chapter, section or search
reference/    source texts, git-ignored: the handbook PDF and its per-chapter text
_attic/       code removed from the application but not thrown away, because this project
              is not under version control. Holds the retired Streamlit interface.
tests/        1,591 tests
```

Stack: Python 3.9+, pandas, numpy, pyyaml, openpyxl, pytest. Streamlit and Plotly were
dropped on 18 Nov 2026 with the interface that needed them. No database is required;
SQLite export exists for the procedural universe. `play.command` is the only launcher: it
activates `.venv` and passes `--reload` so the server restarts itself when a source file
changes.

**Separation to preserve:** nothing in `situations/`, `analysis/`, `credit/` or `career/`
may import from `web/`. The rule paid for itself twice over: it is what made the terminal
cheap to build on top of an engine written for a different interface, and it is what made
removing that first interface a `mv` and a test run rather than a project.
`web/server.py` adds no behaviour at all — every decision goes through `career.actions.do`
and every number through `analysis` and `credit`. The engine must remain usable
headlessly, which is what makes the next interface rewrite cheap too. `career/` may import from `situations/` and `credit/` but not the
reverse; generated situations reach the rest of the app through `situations.library.register`.


### 5.1 The generated universe

`situations/procedural.py` builds complete `Situation` objects from a seed: ten sectors
with their own margin, capex and multiple ranges, seven stress archetypes with their own
revenue trajectory, document weakness and entry leverage, three years of statements built
from drivers (including a real interest expense, derived from the capital structure), a
credit agreement whose weaknesses are correlated as they are in practice, eleven dated news
items with a red herring, and a resolution.

Two rules keep a generated name honest, and both are tested:

- **The resolution is computed, never asserted.** Final prices come out of the same
  waterfall the player can run in the Workbook, at the stated enterprise value. A generated
  case cannot claim a recovery its own value does not support.
- **The path must be permitted by its own document.** `_permits` delegates to
  `credit.lme.available_structures`, the module the player reads in Step 6, so a case can
  never uptier against an agreement that forbids one.

The market enterprise value differs from the true one by up to 30% either way, which is
where a generated name's edge comes from. In the authored cases the mispricing is a
specific findable thing; here it is a distribution, which is the honest way to represent
the other hundred names on a screen.

**To add a case:** copy the shape of an existing one in `cases_a.py`, register it in
`library.py`, and run the tests. They will tell you if the recoveries do not reconcile, if the
plan distributes more than the estate holds, if a junior tranche recovers more than a senior one,
or if the resolution path is not permitted by the documents you wrote.


## 8. Verification standard

1,591 tests. New work is not done until they pass. They enforce:

- Income statement, cash flow and balance sheet identities, to within a billionth.
- Working capital agreeing with itself, which for a long time it did not: on all 54 names
  and on further seeds, the movement in receivables plus inventory less payables equals
  the working capital line the cash flow statement reports, and the balance sheet and the
  cash flow statement printed in the same 10-K do not contradict each other. Guarded by a
  second test that holds days sales outstanding and days payable to bands a real business
  survives, so the identity cannot be satisfied by plugging one line into nonsense.
- Instrument balances summing to reported debt, every month, every company.
- Waterfall priority: no junior claim paid before a senior one is whole; value conserved.
- Stated case recoveries within 20 points of a mechanical waterfall at the stated value.
- Plan flows tying to recoveries and never exceeding distributable value.
- The resolution path being permitted by that case's document flags.
- Bond math against hand calculations, including accrued interest checked against a real
  Bloomberg YAS screen ($21,562.50 on 90 days of 8.625% on $1mm).
- Reproducibility: same seed, same world; one company unaffected by universe size.
- Book cash and NAV tying out through a full trade-and-resolve cycle; limits enforced.
- The book surviving a save and reload, since it now lives in the career file rather than
  in what used to be a Streamlit session.
- Committing closing trading, a committed case resolving on its own clock and not a day
  early, an uncommitted case never resolving on its own, and the resolution paying exactly
  what the hidden final prices say.
- The prerequisite gate living in `career.actions.do` and not only in the view, with a
  test that walks a whole case and asserts `offers` and `do` never disagree.
- Every one of the 48 generated companies held to the same standard as the authored six:
  statements reconcile, the capital structure sums to reported debt, cumulative leverage is
  monotonic, seniority is respected at resolution, recoveries are within 20 points of a
  mechanical waterfall, the plan never distributes more than the estate holds, and the
  resolution path is permitted by that company's own credit agreement.
- The universe is not uniformly distressed: at least six names with paper below 70 and at
  least six above 85, four stages, four resolution paths, six sectors. A screen on which
  everything is broken teaches nothing about triage.
- The committee refusing a memo that does not exist, refusing one that argues with
  itself, and giving more size for a coherent memo on half the work than a careless one
  on all of it.
- Every one of the 54 names: the four quarters of a period summing exactly to that
  period's annual line, quarterly add-backs summing to the annual add-backs, only the
  fourth quarter unfiled, segments reconciling to consolidated EBITDA after unallocated
  corporate cost, a sum of the parts that moves with the EBITDA it is run on, covenant
  schedules with no absurd headroom, and every figure in every rendered filing tying to
  the engine that produced it.
- The add-back cap solved rather than added: base divided by one minus the cap, with the
  allowed run-rate piece landing at exactly the cap share of the result.
- A drawn revolver appearing on the balance sheet of the company that drew it, on every
  name, and the debt in the drills' workbook equalling the debt in that company's 10-K.
- The drills agreeing with the companies they are about: the correct model's operating
  cash flow equals the figure in that company's own cash flow statement, on all six
  authored names, and the working capital cell is handed over as a cash effect rather
  than a build. Written this way deliberately, because the test that previously guarded
  this built the answer the grader expected and so could only prove the grader was
  self-consistent.
- The two extraction graders against a correct model, then broken one way at a time: a
  fourth quarter typed instead of derived fails the gate however good the rest is, the
  quarter annualised instead of carried forward at the rate of change is marked wrong,
  an extracted figure that is not in the filing is marked wrong, ignoring the cap is
  caught, and a flat covenant level across every test date is caught.
- Reset archiving rather than deleting: the old save survives under a datestamped name,
  renaming it back restores the campaign exactly, archives list newest first, archiving
  nothing is not an error, and the unconfirmed first step moves nothing.
- A reset campaign cannot grade the previous campaign's workbook. The regression test
  builds a correct model, resets, and asserts the grader finds nothing and unlocks
  nothing — because a reset that leaves completed models in reach is not a reset.
- The week as rules: a fresh week is ten half-days, it cannot be exceeded without a late
  night, one late night a night and two a week, a full forty-hour week barely moves the
  meter while two late nights move it twenty, a quiet week heals, sprinting reaches the
  ceiling in four to seven weeks and never instantly, a tired week is shortened at every
  level including the ceiling, two weeks at the ceiling signs you off without ending the
  career, the day never offers more than the week has left, a week survives a save, a save
  written before any of this still loads, and the week layer never computes with a price
  or an EBITDA.
- Screening buying something: the page after the half hour is nearly twice the page
  before it, an unscreened name shows none of the one page's figures, and the one page
  never leaks a fulcrum, an LME structure or a recovery on any case.
- The covenant picture tying to its own table on every name that has a financial test,
  and the breach marker being the first test date that actually fails.
- Calibration as a scoring rule rather than a readout: a range that holds but is wide
  enough that it could not have missed scores under 25 at every outcome, tight and right
  beats wide and right by forty marks, missing costs more the more confidence was
  claimed, a near miss beats a wild one, overconfidence is what you said less what held,
  being far too cautious is also a finding, a record under three estimates refuses to
  judge, an old call with no confidence loads at the default, and that default preserves
  the range width the coherence pass allowed before any of this existed.
- The live readout saying what it can from the first call rather than the fifth, flagging
  a fulcrum that disagrees with the player's own midpoint, and — across all six authored
  cases — never containing the resolution enterprise value or any word of the answer key.
- The macro layer's safety property above all: at a flat cycle every tranche of every name
  quotes exactly the price its author wrote, to the cent; a book with no macro at all behaves
  as it did before one existed; and the curve at cycle zero matches the static Treasury table
  every displayed spread was ever measured against. Then that it does something: a shut market
  marks paper down by more than a rounding step and a wide one marks it up, the bid-ask widens
  as the market shuts, a cyclical name moves more than a defensive one, every sector in the
  universe has a calibrated beta rather than falling through to a default, and debt is never
  marked above par. The path is a cycle and not a drift — it reaches both ends, every state of
  the market is reachable over ten years, and the same seed gives the same weather. The rating
  discriminates across this universe rather than agreeing that every name is broken, no name
  lands on the investment-grade part of the scale, more leverage is never a better rating, and
  the macro module computes with no fulcrum, recovery, resolution or waterfall.
- The screen and the fill agreeing: at four different non-zero cycles, every price on the
  order ticket equals the price the book would fill at, the screening card quotes the same
  two-way, `CAP`'s analytics run off the marked price rather than the anchor, and
  market-implied value moves with the market. Each was confirmed by reintroducing the bug.
- Every screen rendering, against the real `Game`, for a player who has unlocked all the
  research and for one who has unlocked none, on four cases. Two screens were dead when
  this was written — `QTR` on a stranded line and a missing import, `WF` on a helper
  reaching a free variable — and 1,512 tests passed anyway, because nothing had ever
  rendered a screen for somebody who had done the work.
- The gates that were open: the maturity ladder shows no instrument before the capital
  structure is mapped, and Step 1 does not narrate a name that has not been screened.
- Valuation on the player's own number: the field follows the called EBITDA, a comp can be
  thrown out and the range narrows, the set cannot be emptied, and an excluded set survives
  a save.
- Comparables carrying their own components, across all 54: every multiple rebuilt from
  market cap plus net debt over EBITDA lands on the number the case already states, adding
  the components moves no multiple, exactly one comp per set has net cash and it is the
  richest, and no set is five copies of one company.
- The valuation grader against a correct model and then broken one way at a time: net cash
  subtracted instead of added (and the feedback names that specific error), the comp the
  notes call out kept in the set, the field run on management's EBITDA, a multiple put on a
  transaction priced on PV-10, a midpoint that is not the midpoint, and guessed fulcrum
  ranks. A model with every number right and no formulas behind it still fails the gate.
- The two clocks, which are the whole of absence-tolerance: a desk day accrues only in
  `roll_day`, an absence moves the world day and not the desk day, the longest absence the
  game allows (thirty days) spends not one working day of a deadline, the countdown does
  run down as he works, and a lapse cannot be caused by being away. Then that the offer
  outlives its fee: every rung of the ladder is on the offer the day it arrives, the fee
  decays on the calendar and floors at zero rather than going negative, and a decision
  with a fee of nothing is still answerable. Then the consequence: signing pays the rung
  in force on the face actually held, sets the one flag resolution reads, makes the
  participant's outcome better than the excluded lender's, and restricts the name;
  declining keeps him liquid; an election cannot be withdrawn; consenting with paper he
  does not own is refused; and walking to the group under his own steam sets the same flag
  and answers the solicitation it duplicates, so the fee is paid once. Each confirmed by
  reintroducing the bug: six mutations, six failures.
- The LME picture on DOCS: its "before" equal to the WF waterfall on all 54 names, nothing
  drawn that the document blocks, value conserved, a holdout never ahead of the group on
  the same paper, and no trace of the resolution in its code or on the screen.
- One game per save: booting takes the lock, a second game refuses and names the first,
  nothing writes the save while another live game holds it, and a dead game's lock is
  taken over rather than locking the player out.
- A save that cannot be read is never replaced: it raises, is left as it was and is
  copied aside; the game will not boot over it; a torn read is retried; and saving is
  atomic, so no reader ever sees half a file.
- DES, VAL and COV carrying every string they showed before the redesign, against a
  fixture frozen from the old code across six cases and thirty states.
- The guided case never touching the real campaign: a full practice walk, a drill export, a
  restart and a reset inside practice leave the real save and `models/` byte for byte as
  they were; coaching before the commit never carries the resolution (§1.1c-undecies).
- The guided case as the first log-on: choosing it names the real campaign and changes
  nothing else; each call in practice is answered with `review`'s own finding, and on the
  desk with nothing; the strip's red line is up exactly while a finding argues.
- The suite never touching the player's own files: every file in `data/` and `models/`
  is fingerprinted at session start and the run fails if one changed.
- Every printed price being the mark, not merely the mark appearing somewhere: CAP's
  table, the office board and the screening card's spread, each at non-zero cycles.
- A fulcrum answer identifying exactly one claim, and "none" being right on an estate
  that covers every claim; a drill declining a name its template does not describe.
- The career rules, as rules rather than as documentation: a long absence is capped, a
  decision parks rather than expiring, one day cannot cover one name, an access gate
  refuses without blocking the work, the committee sends back thin work and cannot be
  farmed by re-presenting the same memo, and the action layer never references a price,
  a recovery, a waterfall or a fulcrum.

Interface changes are verified by rendering every page in a browser and reading it. "It compiles"
is not verification.

---

