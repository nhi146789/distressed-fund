# One model, built step by step — design note

Status: parts 5 and 6 approved and built 10 December 2026; part 4 built 11 December; parts 1-3 approved ("just build it fully") and built 12 December 2026. One change from the proposal in part 1: the workbook is written whole, once, not a tab at a time, because writing a tab into a saved workbook means rewriting the player's file (openpyxl drops Excel's cached values, which the grader reads, and a copy open in Excel saves over the new tab). Held by `tests/test_model.py`.

## The problem

Gatto builds one JCPenney model through Part Two: the worked example at the end of each chapter starts from the one before it.
- 3(a): the adjusted income exhibit, with gross profit and SG&A adjusted line by line (ch. 7, pp. 217–218, Figs 7.28–7.30).
- 3(b): cash flow and liquidity on that adjusted income (ch. 8, p. 233).
- 3(c): leverage through each tranche on the same EBITDA (ch. 9, p. 277).
- 4: the same model carried forward (ch. 10, p. 312).
- 5: valuation off the forecast (ch. 11, p. 333).

The game breaks that chain on every name, not only in the guided case:
- `CALL EBITDA` at 3(a) is a number the player types. Nothing they built stands behind it.
- "Build the model" (`career/actions.py`, action `model`, 3 hours) only unlocks FCST.
- `scr_fcst` (`web/terminal.py:1563`) runs fixed cases (−1% revenue base; −7% revenue and −2 points of margin downside) on management's adjusted EBITDA. `analysis.metrics.forecast` already takes `ebitda=`, and the screen never passes it. `scr_val` had the same bug once.
- The six drills (`ltm`, `fin`, `debt`, `cov`, `wf`, `val`) cover most of the pieces, but each is a separate file (`{id}_{key}.xlsx`) tied to no step.

## Proposal

**1. One workbook per name, one tab per step.** `models/<id>/<id>_model.xlsx` grows as the player works. The tabs are today's drills, reordered:

| Step | Tab (drill) | Built from | Feeds |
|---|---|---|---|
| 3(a) | `LTM` (ltm) + `Adjusted` (fin's add-back bridge) | 10-K and 10-Qs | Adjusted EBITDA → `CALL EBITDA` |
| 3(b) | `Cash flow` (fin's statements) | Adjusted | FCF, liquidity runway |
| 3(c) | `Cap` + `Covenants` (cov) | Adjusted EBITDA, CAP | Leverage by tranche, headroom |
| 4 | `Forecast` (debt: cash sweep) | Adjusted, Cash flow | Base and downside EBITDA, debt at exit |
| 5 | `Valuation` (val) | Forecast EBITDA × comps | EV range → `CALL EV` |
| 5 | `Waterfall` (wf) | Valuation, Cap | Fulcrum → `CALL FULCRUM` |

`XL <step>` writes only the next tab and leaves the tabs already filled untouched. The tab's input cells link to the cells built on earlier tabs, as Gatto's exhibits do. The grader still grades each tab on its own. The old per-drill files are still read, so no save loses work.

**2. Calls read from the model and are checked against it, never marked by it.**
- With the Adjusted tab graded, `CALL EBITDA` defaults to the player's own figure. They can overwrite it, and the memo shows both.
- FCST, VAL and WF run on the player's call where there is one, and on management's figure where there is none, saying which they used. This is the first slice.
- The committee's coherence mark (already in `career/judgement.py`) adds one check: does the call match the player's own model? A call that differs from their model needs a sentence in the memo explaining why. That is coherence and is public. Correctness is still marked only at resolution.

**3. The `model` action and its hours.** "Build the model" stays at 3 hours, but it now opens the Forecast tab in the workbook, as well as the FCST screen. Doing the 3(a)–3(c) tabs in Excel counts as time already spent on `filings`/`capstruct`. No hours are added, so the 18.5-hour coverage figure does not move. A player who skips Excel can still call numbers by hand. Their committee then reads "no model behind this call". That costs Credibility only, and the number itself is never marked wrong for it.

**4. The guided case.** On Calderon, each of the seven steps ends the way Gatto's chapter does: the MD's `done` line points to the tab just built and the number it hands on ("Your 3(a) tab says $X. That is the EBITDA you carry into 3(c)."). The reading line (`analysis.steps.READING`) gains the exhibit pages above. Built 11 December 2026: `guided.done_line` reads the player's own submitted tab through `drills/handoff.py` (`HANDOFF` in `career/guided.py` says which tab and cell each step hands on); with no submitted tab he says so and prints no figure. `READING` cites the JCPenney example in chapters 6 to 12. Held by `tests/test_guided_handoff.py`.

**5. The MD coaches the Excel, and says where to look.** Approved 10 December 2026.

Every input cell on a tab gets a *source*. A source names three things: the document, the section in it, and the terminal screen that shows the same figure. Each source comes from the section titles the filings already use (`situations/filing.py`), so a pointer is always to a section that exists:

| Input | 10-K / 10-Q section | Screen |
|---|---|---|
| Revenue, gross profit, SG&A | Item 8 (statement of operations); 10-Q Item 2 for the quarters | FIL, QTR |
| Add-backs | Reconciliation of net income to adjusted EBITDA; Item 7 for why each is "one-off" | FIL, FA |
| Segment revenue and margin | Note 2. Segment information | SEG |
| Cash, capex, working capital | Item 8 statements of cash flows; Liquidity and capital resources | CF |
| Tranches, rates, maturities | Note 4. Long-term debt | CAP, MAT |
| Lease liability, rent | Note 5. Leases (debt-like, ch. 9, p. 266) | CAP |
| Covenant definitions, baskets | The credit agreement | DOCS, COV |
| Events after year-end | Note 9. Subsequent events; the dated tape | FIL, NEWS |
| Prices | Never a filing: the mark | DES, CAP |

The coaching comes in three layers:
- **In the workbook (guided case, and any name with coaching on):** an Excel comment on each input cell, in the MD's voice, naming the section and screen ("Note 4. The coupon is there, not in the MD&A."). She points to where the number is and never gives the number.
- **When a tab is graded:** she takes the heaviest failed check first, using the `teaches` line the grader already has, and names the cell and its source. Her help gets more specific each time: first a nudge, then where to look, then the method. She never gives the value.
- **`XL <n> CHECK`:** grades a half-built file without recording a score, so she can coach before you finish.

The coaching only speeds up getting to the right page. Using it does not change a grade, and it cannot unlock anything that would carry the resolution.

**6. Moving between Excel and the game.** Approved 10 December 2026.
- **`XL <n>` opens the workbook in Excel** (macOS `open`). If the file is already open, Excel just comes to the front.
- **Every save is a check.** The game watches the file's modified time. When you save, it runs `XL <n> CHECK`, which records nothing and costs no hours, and her note appears on the terminal. The game only reads the file and never writes to it while you work, so your save never overwrites anything.
- **`XL <n> SUBMIT` is the grade.** It records the score, and the tab then feeds the calls. `GRADE` stays as another name for it.
- **Links in the sheet.** A "Back to the desk" link at the top of the sheet, and each source pointer is a link to its screen (`localhost:8777/#<id>/<SCREEN>`). The screens need addresses of their own for this.

## Rules it must keep

- Access, never correctness: a model's grade can unlock a default or a check, never a price, recovery, waterfall or fulcrum. `test_career.py`'s source check covers the new code.
- Nothing before `COMMIT` carries the resolution: every tab is built from filings, quotes and the player's own inputs. The tests strip docstrings and fail if the model or grader code names `hidden`.
- Every printed price is the mark: the Cap and Valuation tabs take prices from `Book.quote`, never `tranche.bid`.
- No module imports `web/`: the tab chain lives in `drills/`, and the screens only read from it.

## Tests that would hold it

1. FCST with `CALL EBITDA` set: year-1 EBITDA in the base case equals the call × (1 − 1%) growth, with the margin taken from the call. The test anchors to `forecast()` run independently, and its mutation is dropping the `ebitda=` argument.
2. FCST with no call: it uses management's figure and says so on screen.
3. Chain tie: the EBITDA on the Forecast tab equals the graded Adjusted tab's output cell, and the leverage on the Cap tab equals that EBITDA over each tranche's cumulative debt.
4. Writing tab n leaves tabs 1…n−1 byte-identical, and an old per-drill file still grades.
5. A call that differs from the player's model is flagged at committee, and the statistic check stays clean.
6. No `hidden` in the model code, and every printed price is the mark: the existing sweeps, extended to the new tabs.

7. Every input cell's source names a section that the generated 10-K or 10-Q actually contains, on an authored and a generated name, and a screen in `SCREENS`. No coaching string contains a figure from the filing.

Each test is confirmed by reintroducing its bug in a throwaway copy.

## First slice

FCST and VAL start from the player's EBITDA call (`forecast(s, a, ebitda=calls.ebitda)`), and the screen shows the source of the figure. That is tests 1–2 and about 20 lines in `web/terminal.py`. It should go to Office & screens, because `web/` is that chat's area.

## Open questions, with suggested answers

- **One file or six?** Suggested: one, since that is the point. Keep reading the old files for saves that already have them.
- **Should the default `CALL EBITDA` come from the graded tab, or from what the player typed in it?** Suggested: what they typed, even if it was graded wrong. It is their model, and correctness waits for resolution.
- **Should the fixed downside (−7%, −2 points) stay?** Suggested: keep it as the default, and let the Forecast tab override it. Gatto has the analyst set the downside (ch. 10, pp. 305–310).
- **Generated names too?** Suggested: yes, because the drills already build from any `Situation`.
- **What does skipping Excel cost?** Suggested: only the "no model behind this call" line at committee. No hours and no lock.
