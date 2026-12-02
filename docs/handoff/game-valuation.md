# Handoff: Game valuation chat (2 December 2026)

**Role.** The standing Game valuation chat. When Vinh asks (only then; see memory `evaluate-only-when-asked`), play the game as a player/reviewer after major changes and recommend updates, naming the owning area chat (web, career, situations, analysis, credit, drills, roadmap). Don't build fixes unless asked. Log every evaluation in `docs/evaluations.md` (changed since last, top three with owner and effort, what works, smaller issues, earlier recommendations, acted on since).

**How to evaluate.** Never port 8777 (play.command may be running with --reload). Never touch `data/` or `models/`. Use `.claude/launch.json` → "eval-sandbox" (port 8795). It points to a scratchpad `serve_eval.py` that serves the game against a temp save. If the scratchpad has been cleared, rewrite it: start `web.server` on 8795 with the save path in a temp dir. Play at 1440x900: lift, desk, log on, guided case (Calderon), then DES/SU/WF/HELP/ACT, leave practice, SCRN/WEEK/PORT. Read pages as text and keep screenshots at scale 0.5. Tests: `.venv/bin/python -m pytest -q` (sandboxed; last run 1700 passed, 8 skipped).

**Done and committed in `b149ef6` (by the Office & screens chat):**
- ACT rows 10+ fix. In `web/index.html`, `actDigit` and `actDo`: a 450 ms wait for a second digit, and a typed number plus Enter on the command line. Changed files: the ACT note in `web/terminal.py` and the new `tests/test_act_reachable.py`. The test was mutation-checked against the old `[1-9]` regex.
- New `docs/evaluations.md` with the 1 December baseline.

**Open recommendations from the baseline (none acted on except ACT):**
1. Day 0 has no direction to the desk; walking is slow and has no route-finding (web).
2. Guided steps advance on opening a screen, not on answering a question (career, `career/guided.py`, plus web).

Smaller:
- Calderon DES "As of March 2027" vs calendar 11 Jan 2027 (situations).
- The top bar shows "$33M" with no label (web).
- ACT is ordered by room, not by Gatto step (web).
- Drill titles are cut at 36 characters (web).
- WF shows the market-implied fulcrum before any work (analysis/web).
- `OFF` typed on the command line may not close the terminal (web, unconfirmed).
- The office runs at about 32 fps (web).

**ChatGPT "simulation engine" spec comparison (answered, nothing built):**
- About two-thirds is already built. Restructuring is the strongest part: 7 paths, DIP, waterfall-tested recoveries, LME permitted by the documents.
- Main gap: prices don't react to news, earnings or ratings over time. `Book.quote` is the author's anchor × macro cycle/sector factor + spread widening + size impact. `NewsItem.impact` is only a label.
- A safe version would move prices on public events only (a quarter, a downgrade, a missed coupon), by fixed amounts, and never read the resolution or the true EV. Owners: situations + analysis.
- Smaller gaps: 3 years of statements, not 3–5; no rating outlooks or changes; no preferred equity; no concentration limits; forbearance/default not played as live events (credit/career); no public/private flag on news; the PM defence is a scored readout, not a dialogue.
- The spec's push for volume conflicts with the "learning surface" principle.

**Also delivered:** an inline diagram of a typical company's path through the game (shown in the chat only, no file).

**Gotchas.**
- Click the command-line input before typing in the browser; focus drifts.
- ACT needs digits typed with the input empty.
- Elena's guided step waits for DES to be opened, not for the work.
- With no JS engine in tests, front-end checks are source-regex tests on `index.html`.
