# Game evaluations

A running log kept by the "Game valuation" chat. Each entry: what changed since the last one,
the top recommendations with owner and effort, and whether earlier ones were acted on.
Played in the browser against a temp save on a spare port (never 8777, never `data/`).

---

## 1 December 2026 — baseline

**Changed since last evaluation:** first evaluation. Recent commits: isometric office made the
default (`?classic` keeps the front view), music, office sound, the floor of colleagues, the
guided case at first log-on (e5ddae8 back to fc6c278).

**How it was played:** fresh save, 1440x900. Walked from the lift to the desk, talked to Ade,
logged on to the guided case, screened Calderon, read the filings, mapped the capital
structure, opened SU, WF, HELP; left practice, opened SCRN, WEEK, PORT. No console errors.
A headless check rendered ACT for all six authored cases.

### Top three

1. **ACT rows 10 and above cannot be triggered (bug, blocks the game).** ACT has 13–14 rows
   for every authored case, and only the single keys 1–9 do anything (`web/index.html`
   around line 2017). Typing `12` and pressing Enter gives "12 is not a function"; clicking a
   row does nothing. So *Build the model* (10) and *Write the memo* (11) can never be done
   from the browser. Calls to the desk and the lender call can still be reached by walking to
   Dealers, and the model by the Excel drills, but the memo has no other route. Without the
   memo there is no committee and no trade. The guided case dead-ends at step 7 too.
   Fix: let ACT take a typed number plus Enter, make rows clickable, and add a test that
   every READY row on ACT can be reached by some input.
   *Effort: small. Owner: Office & screens (web).*

2. **The first minute in the office has no direction.** A new player arrives at the lift with
   no pointer to the desk, and the log-on (and the guided case) only appears once they find
   it. Walking is slow because the glass walls block you and there is no route-finding; it
   took several tries to reach the desk. You can also talk to colleagues before you have
   logged on. Fix: on day 0, show a marker or a short path to YOUR DESK (or start the
   player at the desk), and have Elena or reception say "your desk is in the bank, by Tom".
   *Effort: small to medium. Owner: Office & screens (web).*

3. **Guided steps advance on opening a screen, not on answering it.** Opening SU moved Elena
   straight to step 2; the step's questions ("why did the company raise this debt", "who is
   selling and why") are posed but never asked of the player. For a learning surface this is
   the important gap: reading is not practising. Fix: before Elena moves on, ask one short
   question per step (a choice or a number taken from the screen just read) and say whether
   it was right. *Effort: medium. Owner: Career & floor (career, `career/guided.py`), with
   web for the prompt.*

### What works well

- Colleagues have voices. Ade's "who's hired advisers, who's stopped answering the phone,
  then I wait for the 8-K" is exactly the texture requirement 29 asks for, and rapport shows.
- The zoomed-out floor (`Z`) with room labels reads well and makes the office legible.
- The log-on screen explains the two starts plainly and recommends the guided case.
- The guided brief is answer-first, folds the detail, and cites Gatto by chapter and page.
- SU and WEEK are clear: plain-English opening, then the table, then the consequence.

### Smaller issues

- Calderon's DES says "As of March 2027" while the calendar says Mon 11 Jan 2027: the
  snapshot is dated after today. *(situations)*
- The top bar's "$33M" has no label, and PORT shows NAV $250M. Say what the $33M is
  (risk limit?). *(web)*
- ACT lists actions by room, not by Gatto step: *Screen the name* is row 7. Ordering by step
  would teach the sequence (and must stay fixed, as `scr_act`'s docstring says). *(web)*
- Drill titles on ACT are cut at 36 characters ("LTM build and run-rate, from the filin").
  *(web)*
- WF shows the market-implied fulcrum at step 2, before any work. It uses public prices, so it
  is within the rules, but it hands over the answer to `CALL FULCRUM`. Worth deciding
  whether it should open after the capital structure is mapped. *(analysis / web)*
- Typing `OFF` on the command line appeared to leave the terminal on SCRN; the OFF button
  worked. Not confirmed. *(web)*
- The office ran at about 32 frames a second in the app's browser pane at 1440x900 (canvas
  1728x1080). Acceptable; watch it as rooms are added. *(web)*

### Earlier recommendations

None: this is the first entry.

### Acted on since

- **1 (ACT rows 10+): fixed, 1 December 2026.** On ACT a digit that could begin a two-digit
  row waits 450 ms for the second (1 then 2 is row 12; 1 alone is row 1), and a row number
  typed and entered on the command line does that row. The note under the table says so.
  Checked in the browser on the guided case: rows 10, 11, 12 and 1 all fired. Held by
  `tests/test_act_reachable.py`, confirmed failing with the old single-digit handler.
- Seen while checking: Elena stayed on "1 of 13 · Screen the name" after the name was
  screened, because DES had not been opened. The guided step waits on opening a screen
  rather than on the work done (the same point as recommendation 3).
