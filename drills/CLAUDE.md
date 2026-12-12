# drills/ — the Excel modelling drills

Go here to add a drill or change how one is built, exported or graded.

Files: `core.py` (stub builder, grader, gates, `MODELS_DIR`, `Drill.applies` / `why_not`),
`coach.py` (where each input lives, the MD's comments on export, one coaching note per check), `model.py` (one workbook per name, a tab per step, linked), `handoff.py` (the figure each tab hands to the next step, read from the player's own workbook only), `ltm.py`, `three_statement.py`, `debt.py`, `covenant.py`, `waterfall.py`, `valuation.py`.
Full account: `docs/history.md` §1.1b. A new drill is one file following the same shape.

## Rules

- The player builds in real Excel; the game exports an empty sheet and grades what comes back.
- A model with every number right and no formulas fails the gate.
- `fin`, `debt`, `wf`, `ltm`, `cov`, `val` unlock `filings`, `model`, `capstruct`, `comps` and charge no hours.
- A drill may decline a name (`Drill.applies`); `XL` and `ACT` honour `Drill.why_not`. The covenant drill declines defaulted names and non-leverage tests.
- Cash flow cells are handed over as cash effects (a build is negative).
- Secured claims that share a rank are paid in the order listed, as `credit.waterfall` pays them; pari passu is checked among unsecured claims of a rank. On Tamarind the grader once demanded pari passu and marked the engine's own answer 85%: no test built a correct waterfall on every name, only on one (`test_selfplay.py` now grades a reference model of every drill on all 54).
- The waterfall drill's fulcrum answer must identify exactly one claim (full name, two or more whole words, or initials); "none"/"equity" is right only when every claim is paid in full.
- One model per name (`drills/model.py`, 12 December 2026, design note parts 1-3): `models/<TICKER>/<TICKER>_model.xlsx`, a tab per drill in step order (`TABS`: LTM build and Three statement at 3(a), Covenant 3(c), Debt schedule 4, Valuation and Waterfall 5), and `drills.ALL` is in the same order, so `XL n` is the tab's place. Green cells are formulas into an earlier tab: the Debt schedule's EBITDA (x1.00, x1.05, x1.09) and the Valuation's denominator are the Three statement's "Your defensible EBITDA"; the Waterfall's value is the Valuation's midpoint (which also replaced a test value taken from the resolution). The covenant tab takes no link: credit agreement EBITDA is the document's definition. Each tab is still graded on its own by its drill; a linked input is read as Excel computed it, so a later tab is marked on its own arithmetic.
- The model is written once, whole, at the first `XL` on a name (`core.workbook_for`), and never rewritten. An old per-drill file (`core.drill_file`, `<TICKER>_<drill>.xlsx`) is still the one `path_for` returns and grades where it exists. `core.export` still writes a single drill on its own, for the tests and the reference models. Practice workbooks in `data/practice-models/`, never `models/`.
- The grader needs Excel's cached values; workbooks saved by LibreOffice or Numbers are untested.

- `XL n` writes the stub once and then only opens it; it never rewrites a workbook that exists. Each save is a `check` (nothing recorded); `XL n SUBMIT` / `GRADE n` records. Coaching never reads `Mark.detail`, which prints the expected value.

## Tests that hold it

`test_drills.py`, `test_extraction_drills.py`, `test_val_drill.py`, `test_coach.py` (`xlsx_fixture.py` builds models), `test_model.py` (the one workbook, its links, never rewritten, calls taken from it).

- Each grader is tested against a correct model, then broken one way at a time.
- Anchor the expected answer to the engine (`y.cfo`, `run_rate`, `schedule`, `credit.waterfall`, `football_field`), not to a model this repo also wrote: the correct model's operating cash flow equals the company's own cash flow statement on all six authored names.
- The valuation grader catches the net-cash sign error, a kept outlier comp, management EBITDA, a multiple on a PV-10 deal, a wrong midpoint and guessed ranks.
