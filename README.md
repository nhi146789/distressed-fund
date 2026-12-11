# Distressed — practise credit and distressed investing

You are an analyst on a distressed credit desk. Fifty-four companies in trouble arrive on your
screen over the first six months, and you have eight hours a day inside a week that only has ten
half-days in it. You analyse the ones you choose using the seven-step process from Michael Gatto's
*The Credit Investor's Handbook*, write down what you think before anyone knows the answer, take it
to the investment committee, and watch the news run forward to the resolution: a liability
management exercise, a prepackaged bankruptcy, a contested Chapter 11, or nothing at all.

Every company is fictional. The mechanics, the credit agreement language and the outcome statistics
are drawn from real market practice and cited.

---

## Run it

Double-click **`play.command`**. That is the whole thing — it activates the environment, starts the
server and opens the browser.

It watches its own source files and restarts when one changes, so after an edit you only need to
refresh the page.

From a terminal instead:

```bash
cd ~/Documents/DistressedFund
source .venv/bin/activate
python web/server.py
```

It opens at http://localhost:8777. Control-C stops it.

---

## The shape of it

**The world runs on the real calendar. Your desk does not.** Days pass whether or not you play.
News accrues, new paper is shown, prices move with the credit cycle, and you come back to an inbox.
But nothing that needs a decision from you is decided without you: a group invitation or an exchange
offer parks and waits, however long you are gone. You can lose time. You cannot lose a decision you
were never offered. A long absence is capped at thirty days, so a fortnight away is not a punishment.

**Your character opens doors; it never makes you right.** Standing gets you into lender groups and
gets counsel to return your call. Street is who tells you where the paper is. Credibility is how
much size the committee will approve. None of them touches a price, a recovery or a valuation —
your analysis is judged on the work, every time.

**The real constraint is the week, not the menu.** Covering one name properly costs about fifteen
hours: screening it, the filings, the capital structure, the industry, your own forecast, the
comparables, the credit agreement, a memo, and the committee. The week holds forty. There will be
thirty more names on the screen that you will not get to, and deciding that is the job.

---

## The office

You walk around a floor forty storeys up. Your own desk has two screens on it; sit down and the
monitor takes over the whole window, and you are in the terminal, which is where the work happens.

The split is deliberate. Walking, people, furniture and the city outside are pixels. Financial
statements, capital structures, bond analytics and a maturity ladder are text, and text belongs
where it can be dense and crisp at any size.

Around you: four colleagues at their own desks, a glazed corner office with the managing director
in it, the screen showing what is being quoted today, the research shelf, the document cabinet, the
committee room, the lender group's room, the dealers' phones, and the way out.

| Key | |
|---|---|
| WASD or arrows | walk |
| `E` | use whatever you are standing at |
| Tab | the list of names, from anywhere |
| `M` | mute everything |
| `N` | music on or off, separately from the rest of the sound |
| `F` | real full screen |
| `` ` `` or Esc | back |

---

## The terminal

Log on with your name the first time. After that it is driven like a terminal: function keys along
the bottom for the common screens, and a command line that takes a ticker, a function, or both.

| | |
|---|---|
| F1–F8 | the common screens |
| `CALD` | load that name, stay where you are |
| `CAP` | that function for the name already loaded |
| `CALD CAP` | both at once |
| 1–9 on `ACT` | do that piece of work |
| `ADV 30` | run the world forward thirty days |
| `LATE` | work a late night: four more hours, two a week |
| `XL 1` / `XL 1 CHECK` / `XL 1 SUBMIT` | open a modelling drill in Excel (each save is checked), check it now, or submit it for the grade |
| `EX 1` | on `VAL`: throw comparable 1 out of the set, or put it back |
| `SIGN` / `DECLINE` | on `DEC`: answer the decision waiting on you |
| `B 1 5` / `S 1 5` | on `TRAD`: buy or sell $5M of line 1 |
| `COMMIT` | close trading and start the resolution clock |
| `RESET` / `RESET CONFIRM` | start again; the old campaign is archived, never deleted |
| `OFF` | stand up from the desk |

### The screens

**Finding a name** — `SCRN` what is being shown · `WEEK` the budget and everything it could be
spent on · `MACRO` the curve and the credit cycle · `NEWS` the tape · `MSG` messages ·
`DEC` a decision waiting on you

**The seven steps** — `STEPS` the index · `DES` the situation · `SU` sources and uses ·
`QA` the eight business risks · `FA` profitability · `CF` cash flow and liquidity ·
`CAP` capital structure · `FCST` forecasting · `VAL` valuation · `DOCS` the credit agreement ·
`MEMO` the recommendation

**The documents** — `FIL` what is on file · `10K` · `10Q3` · `10Q2` · `10Q1`

**Digging in** — `QTR` the quarters and the run-rate · `SEG` segments and a sum of the parts ·
`COV` covenant compliance · `MAT` the maturity ladder · `WF` the recovery waterfall ·
`XL` the modelling drills

**Acting** — `ACT` what you can do on this name · `TRAD` the order ticket · `PORT` the book

**How you are doing** — `PERF` your record · `CAL` calibration · `DBRF` the debrief ·
`EDU` the reference statistics

`HELP` lists all of them, grouped the same way.

Screens are gated on work, not on money: `CAP` is a price and nothing else until you have mapped
the capital structure, and `FA` is closed until you have read the filings. The filings themselves
are never gated, because they are public documents. What is gated is the processed analysis, because
that is the work.

---

## Cheap against what — the macro layer

Credit is a spread business, and a price on its own is not information. 42 is cheap if the cohort is
at par and dear if the cohort is at 30.

`MACRO` is the market everything is quoted against: the policy rate, the government curve from three
months to thirty years, the credit cycle, and what each rating pays over the curve this week. It
moves on its own. Over a campaign the market goes from wide open to shut and back, and **the paper
you hold is marked to it** — by more in a cyclical sector than a defensive one, and the bid-ask
widens as the market shuts, so waiting for a better level in a bad market costs you twice.

Every name carries an agency-style rating computed from its *reported* numbers. That is deliberate:
the gap between the rating the filed figures earn and the one your own adjusted EBITDA would earn is
part of the work. Screening a name now tells you what its rating pays across the market and what
this particular paper pays, which is the half-hour version of the question the two days answers
properly.

A note on the scale. Running the published agency thresholds over this universe returned CCC for
fifty-one of the fifty-four names — which is true, and useless. Measured across all of them the
median reported net leverage is 9.3x and the median interest cover 1.1x; on a scale that spans the
whole market every company here is the same company. So the ladder used is the one a distressed desk
actually uses, with the bottom split: B, B-, CCC+, CCC, CCC-, CC, C. Investment grade is still on
the grid, for scale, because eleven hundred over means nothing until you can see that BBB pays a
hundred and fifty.

---

## Valuation, on your own number

`VAL` draws the football field twice: once on management's adjusted EBITDA, which is what
the market is quoting, and once on the EBITDA **you** called. They are the same multiples
on a different denominator and they are two different valuations — on Calderon, 318 points
apart at the top of the range. The gap is entirely the add-backs you refused to take, which
is the point of Step 3(a) finally arriving somewhere.

The comp set is the other half. Five names turn up; they are not five comparables. One is
twice the size with a better margin and net cash, and the note says so. `EX 1` throws it
out and the field redraws without it. Each comp now shows its market capitalisation, net
debt, EBITDA and the enterprise value they make — because a multiple handed to you is a
fact, and a multiple you build is a calculation that can go wrong in the place it usually
does.

Watch the one with net cash. Enterprise value is market cap **plus** net debt, so where
net debt is negative the EV is *below* the market cap. Getting that sign backwards
inflates the richest name in the set and lifts the whole top of the field.

## The week

`WEEK` is the budget and the board in one place. Five days, ten half-days, forty hours. Two late
nights a week buy four hours each and are the only way past forty — type `LATE`.

Burnout is the price. A full week barely moves it; the late nights are what hurt. Past 70 the next
week is a half-day shorter, and at 100 for two weeks running you are signed off for a week and your
committee notices. A quiet week brings it down.

Nothing about burnout touches whether your analysis is right. It only decides how much of it you get
to do.

Below the meter is everything the week could be spent on: the names you have screened with their
next piece of work and what it costs, then the ones you have not looked at, at half an hour each.

---

## Screening a name

Half an hour, from `ACT`. It produces the one page: what the cheapest paper costs against what its
seniority has historically recovered, how much debt sits in front of it, the nearest maturity, how
long the cash lasts, whether the agreement tests anything, what the rating cohort pays, and the last
of the tape.

All of it is public — a market price, figures from the filing, a published benchmark — assembled so
you can decide whether the name is worth two days. It is not an answer. Whether a discount is the
market being wrong or the market being early is the two days, not the half hour.

---

## The five calls

Before the committee will give you size, the memo has to say what you think:

```
CALL FULCRUM 2          where value breaks — line 2 of the stack, or NONE
CALL EBITDA 118         the number you would defend in the room
CALL EV 900 1150 80     your valuation range, and how sure you are it holds
CALL LME uptier         which structures are live, or NONE
CALL VIEW long 3        direction, and conviction one to five
```

`MEMO` answers back as you write. It shows what your own inputs imply — leverage on the EBITDA you
chose against the one management prints, the tranche a waterfall at *your own* midpoint breaks at
against the fulcrum you named, your midpoint against the market, and whether your conviction is more
than your work supports. A fulcrum that disagrees with your own valuation is worth knowing before
you write the thesis that rests on it.

The calls are marked twice. The committee marks **coherence** — it cannot know the answer, so it
checks whether the memo argues with itself. Size follows that, not hours logged. The resolution
marks **correctness**. You can be entirely coherent and still wrong, which is the ordinary condition
of the job; `PERF` keeps the two apart so you can tell which kind of mistake you made. Watch the
fulcrum rate — everything else follows from it.

---

## Calibration

That third number on `CALL EV` is the one that compounds.

Being right six times in ten is useful. Knowing in advance *which* six is the job, and it is the only
skill here that carries to every name you will ever look at. `CAL` keeps the score across every case
that has resolved:

- **Hit rate**, bucketed by the confidence you claimed. If your 80% ranges contain the answer 80% of
  the time, your 80% means eighty per cent.
- **Overconfidence** — what you said less what held. Positive means you oversell, which is the common
  direction and the one nobody tells you about, because in real life the feedback arrives years late
  and attached to something else.
- **The interval score**, which stops the obvious cheat. A range from zero to infinity hits every
  time, so hit rate alone rewards saying nothing. The score charges you for the width of every range
  and charges you much more for missing with a narrow one, so the only way up is tight *and* right.
  It is Winkler's interval score (1972), the standard proper scoring rule for an interval.

The curve plots what you said against what held, with the diagonal being honest. The shape most
people produce crosses it: roughly honest when they claim little, badly overconfident when they
claim a lot.

---

## Reading the filings

Every company has four documents on file: an annual report and three quarterly reports. `FIL` lists
them; `10K`, `10Q3`, `10Q2` and `10Q1` open them. They are written the way filings are written —
management's discussion in management's voice, statements with subtotals, the non-GAAP reconciliation
with every add-back named, and the uncomfortable facts kept in the footnotes.

**No company files a fourth quarter.** It is the annual figure less the nine months, and working it
out is usually the first thing worth doing, because it is where a bad year hides. A full year can
look survivable while the quarter the company exited on does not.

Three screens do that work once you have earned them:

- **`QTR`** the year quarter by quarter, with the fourth marked as derived, year-on-year comparisons,
  and the run-rate. Not the quarter annualised — these businesses are seasonal and four times one
  quarter is wrong by a third either way — but the headline carried forward at the rate of change in
  the most recent half, which is the number to put against the debt.
- **`SEG`** the reportable segments, each on its own multiple, and a sum of the parts. Run it on
  management's adjusted EBITDA and on the one you would actually defend; the gap is the argument.
- **`COV`** the covenant schedule, opening with the picture: what has been reported, where the
  trajectory puts it, the level stepping down, and a marker on the first test date that fails.

Credit agreement EBITDA is worth a sentence of its own. It is neither the GAAP number nor the one you
would defend: it is whatever the definition permits you to add back, and the permitted run-rate
savings are capped at a share *of the number they form part of*. That makes the definition circular.
Solve it, or turn on iterative calculation.

---

## Modelling drills

`XL` on any name exports a stub workbook to `models/`. You build it in real Excel and type
`GRADE 1` to have it marked.

| Drill | Teaches | Unlocks |
|---|---|---|
| **Three statement and the add-back bridge** | chaining the statements, and a defensible view on each add-back | the filings |
| **Debt schedule with a cash sweep** | roll-forwards, interest on average balances, the sweep, the circularity | your forecast |
| **Recovery waterfall** | admin costs, priority, pari passu, deficiency claims, the fulcrum | the capital structure |
| **LTM build and run-rate** | extraction — nothing is given | the filings |
| **Covenant compliance schedule** | credit agreement EBITDA, the circular cap, step-downs, the cushion | the capital structure |
| **The comp set, and the fulcrum** | EV from its components, choosing the set, and what your own range does to where value breaks | the comparables |

**Three of the six hand over an empty sheet.** The LTM drill gives no figures at all: the stub is
labels and blank cells, and every number has to be read off `FIL`. Giving an analyst a clean table of
inputs tests modelling and skips diligence, and diligence is where the mistakes are made. The grader
marks the extraction itself against the documents, so a model built on a figure that is not in the
filing is wrong before it starts.

The grader reads the workbook twice, once for the numbers Excel cached and once for the formulas
behind them. So it marks whether the model is right *and* whether you built it — and a model with
every number correct and nothing but typed values behind them does not pass, however high it scores.
That is the rule in a real modelling test.

Passing one unlocks the research it stands in for and costs none of the day's hours, because you did
that work the harder way, in the tool the job uses.

---

## The guided case

The first time you log on, the box asks where to start: **the guided case** (the default) or
**the desk**. Either way you can switch later. From the desk, type **`PRACTICE`**. It opens a separate campaign: Calderon
Stores on its own, with Martin Ferrance, the MD, walking you through the seven steps of Gatto's handbook in order.
At each step she tells you which screen to open, what to look for and what a good answer looks
like; her prompt sits at the top of every screen, and **`GUIDE`** has the full brief. You do the
work and make the calls yourself, and the committee and the resolution mark them exactly as they
would on the desk. She will not tell you the answer before you commit. Once the case resolves,
`GUIDE` goes through what each step should have found.

What you do get, in practice only, is the committee's read of each call the moment you type it:
whether your EBITDA sits inside the range a careful analyst could defend, whether your valuation
range is as tight as the confidence you put on it, whether your own midpoint breaks at the
fulcrum you named, whether you have read the document behind your LME view, and whether your
conviction outruns your work. Green means it holds, red means the committee would argue. While
anything is red, a line in Ferrance's prompt says so on every screen. Nothing stops you moving on,
and any call can be made again. On the desk you find out at the committee.

`GUIDE` shows one question to read with at a time; the rest of the step's list, and every
command it uses, sit folded underneath.

No other names arrive and the hours are always enough. **`PRACTICE EXIT`** returns you to your
own campaign exactly as you left it: practice saves to `data/practice.json` and its workbooks to
`data/practice-models/`, and never touches `career.json` or `models/`. **`PRACTICE RESTART`**, or
`RESET CONFIRM` while in practice, runs Calderon again.

## Starting again

Type **`RESET`**. It shows you what the campaign currently holds and does nothing else.
**`RESET CONFIRM`** starts a new one.

Your old campaign is never deleted — it is renamed with a datestamp and left in `data/`. Rename it
back to `career.json` to pick it up exactly where you left it.

Your graded workbooks move with it, into `models/archive-<same datestamp>`. They have to: the grader
reads whatever workbook is at the expected path and cannot tell which campaign built it, so a model
left behind would pass instantly in the new campaign and unlock its research for free. Nothing is
deleted there either — a campaign and the work done for it are archived together, and restored
together.

---

## How a day goes

1. Sit down. Read what came in while you were away, and look at `SCRN`.
2. Open `WEEK` and decide what this week is for. There is more on the screen than you can reach.
3. Pick a name and spend half-days on it: screen it, read the filings, map the capital structure,
   work the industry, build your own model, pull comparables, read the credit agreement.
4. Write the memo with `CALL`, watching the readout argue with you, then take it to the committee.
   They approve a size based on coherence and on how much of the work you actually did.
5. Trade it on `TRAD`, up to the size you were approved for, then `COMMIT`.
6. `ADV 30` to run the clock, or simply come back tomorrow. The world keeps the real calendar either
   way, and nothing resolves without you.

---

## The seven steps

From *The Credit Investor's Handbook* (Wiley, 2024), Part Two. The step titles are the book's own.

1. **Sources and Uses** — why the debt exists, and who is selling it to you today
2. **Qualitative Analysis** — the eight business risks, strategy, management
3. **(a) Profitability** — strip the add-backs and build an EBITDA you can defend
3. **(b) Cash Flow and Liquidity** — free cash flow, the maturity ladder, the runway
3. **(c) Capital Structure** — leverage through each layer, including the debt that is not called debt
4. **Forecasting** — a base case and, more importantly, a downside case
5. **Corporate Valuation** — comparables, precedents, liquidation, and where value breaks
6. **Structuring and Documentation** — what a majority of your fellow lenders can do to you
7. **Investment Recommendation and Credit Committee Memo** — commit, in writing

---

## The names

Six are hand-written and hand-checked. They arrive in the first fortnight, because they are the ones
worth your first weeks, and each teaches one specific mechanic. The other forty-eight are generated
from a seed and arrive steadily after that: ten sectors, seven kinds of trouble, their own credit
agreements and their own resolutions. A generated name is a first-class case everywhere.

Nothing about a generated company is asserted. Its final recoveries come out of the same waterfall
you can run yourself, and its resolution has to be one its own credit agreement permits. What differs
from the authored six is only the depth of the writing.

| Case | Stage | What it teaches |
|---|---|---|
| **Calderon Stores** | Early stress | The J.Crew trapdoor. The credit work says the loan is covered; the documents say otherwise. |
| **Pinewell Health** | Deteriorating | Sum-of-the-parts valuation. A blended multiple gives the wrong fulcrum. |
| **Meridian Freight** | In Chapter 11 | DIP roll-ups, the valuation fight, and administrative costs compounding against juniors. |
| **Northwind Chemicals** | Cyclical trough | Distressed is not defaulted. Trailing EBITDA is the wrong denominator for a cyclical. |
| **Halcyon Software** | Pre-LME | The Serta fact pattern. Also: the pool is 39 cents whichever side of the group you are on. |
| **Tamarind Energy** | Post-LME | Double dips, borrowing base redeterminations, and why most LMEs only delay the bankruptcy. |

---

## Sound

Synthesised in the browser — no audio files ship. Brown-noise room tone under a low hum on the floor,
ducked when you sit down, key clicks, a boot sequence, the committee's verdict, and a rising or
falling figure when a case resolves.

There is also a generative ambient score: one slow pad chord and a sparse bell line over it, the
next note chosen at a random interval, so there is no loop to get tired of. It is closer to weather
than to music, which is the intention — this runs for hours beside real work and you should be able
to stop hearing it. `N` turns it off on its own; `M` mutes everything. Both choices persist.

---

## Run the tests

```bash
source .venv/bin/activate && python -m pytest -q
```

1,496 tests. They prove the statements reconcile, the waterfall respects priority, every stated
outcome is supported by the arithmetic, the document flags gate the right liability management
structures, and the book's cash and NAV tie out through a full trade-and-resolve cycle. Every
generated company is held to exactly the same standard as the six hand-written ones. The career
rules are tested as rules: a decision parks rather than expiring, one day cannot cover one name, and
no statistic anywhere can reach a price or a recovery. The graders are tested against correct models
and then against models broken one way at a time. And the macro layer is held to the property that
makes it safe: at a flat cycle, every one of the fifty-four names quotes exactly the price its author
wrote.

---

## Project layout

```
career/       the character, the clock, the inbox, the verbs, the deal flow,
              the week, the five calls, and calibration
situations/   the six cases plus the generated universe: statements, capital structures,
              credit agreement terms, quarters, segments, filings, news, outcomes,
              and the macro layer everything is quoted against
analysis/     the seven steps, the arithmetic, the book, the scorecard, covenants
credit/       debt instruments, the recovery waterfall, liability management, bond maths
drills/       the six modelling drills, built in real Excel and graded
web/          the server, the screens, the pixel office and the terminal
models/       where exported stubs land and graded workbooks are read from
companies/    the older Market Map universe, with core/ and economy/ — headless now
_attic/       code taken out of the application but not thrown away
tests/        1,496 tests
```

---

## Sources

- Michael Gatto, *The Credit Investor's Handbook* (Wiley, 2024) — the seven-step process
- Roe and Rotaru, *Liability Management's Limited Runway* (Harvard/ECGI, 2026) — post-LME outcomes
- S&P Global LossStats and Moody's *Corporate Defaults and Recoveries* — recovery rates
- ICE BofA US corporate and high yield OAS indices — the long-run spread levels on `MACRO`
- Winkler (1972), via Gneiting and Raftery (2007) — the interval score on `CAL`
- Wachtell Lipton, *Liability Management 2026* — deal counts, co-op structures, blockers
- *Serta Simmons* (5th Cir. 2024) and *Ocean Trails v. MLN Topco* (N.Y. App. Div. 2024)
