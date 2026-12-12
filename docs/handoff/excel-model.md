# Handoff — Excel model and guided case (12 December 2026)

## Done and committed (pushed to origin/master)
- `1f9d6be` Guided case: the Excel comes before the call. Each step waits on its submitted tabs (`xl:<drill>` in `needs` in `career/guided.py`); Ferrance asks for XL n before CALL EBITDA / EV / FULCRUM. Vinh asked three times.
- `181335e` Design note parts 1-3 built (`docs/design/model-by-step.md`):
  - `drills/model.py`: one workbook per name, `<TICKER>_model.xlsx`, a tab per step; `drills.ALL` reordered to step order (ltm, fin, cov, debt, val, wf = XL 1-6). Green cells link tabs (debt EBITDA and valuation denominator -> Three statement's defensible EBITDA; waterfall EV -> valuation midpoint, replacing a hidden-derived test value). Written once whole, never rewritten (`core.workbook_for`); old per-drill files still graded (`core.drill_file`); `core.export` still writes a single drill for tests.
  - `career/own_model.py`: figures from submitted tabs. `CALL EBITDA` (no figure) and `CALL EV <conf>` take them; FCST runs on the EBITDA call; MEMO shows call beside model; `judgement.review(..., model)` adds "The calls stand on your own model" (weight 2 if off; weight 0 if no model; no first-time Credibility bonus without a model).
  - "Build the model" opens the workbook at the Debt schedule tab.
  - `drills/handoff.py` caches sheet reads by mtime (walk was 10x slower without).
  - `tests/test_model.py` (18 tests, 7 mutations caught). Full suite: 2,845 passed.

## Uncommitted
- `.claude/launch.json` has a `guided-sandbox` entry (port 8798, scratchpad serve.py). Never commit it.

## Not verified / next
- Not opened in real Excel: check the links compute on open (`fullCalcOnLoad`) and comments/fills survive.
- CALL FULCRUM does not yet default from the Waterfall tab (its answer is free text).
- WF screen does not yet say whose EV it runs on.
- Pre-existing: single-drill waterfall export still gives EV = hidden EV x 0.92 (`drills/waterfall.py` build); only the model replaced it.

## Decisions and why
- Whole workbook once, not tab by tab: rewriting a saved xlsx drops Excel's cached values (grader reads them) and fights a copy open in Excel.
- Covenant tab at 3(c), per the approved note; it takes no link (credit-agreement EBITDA is the document's definition).
- A tab counts once submitted, passed or not: it is the player's model; correctness waits for resolution.
- Vinh, 11 Dec: answer Gatto questions from Gatto only unless told otherwise.
