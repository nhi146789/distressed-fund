# Distressed — specification of record

This root file holds only what every piece of work needs: the objective, the principles, the shared rules, and **where to go**. Each area folder has its own `CLAUDE.md` with that area's rules, tests and figures, loaded only when work touches that folder. History and the reasons behind past fixes are in `docs/history.md` (headings keep their §1.1x numbers, which the area files cite); what is not built is in `docs/roadmap.md`. `README.md` is the user-facing guide.

Last updated: 1 December 2026.

---

## 0. Where to go

| To change… | Go to | Notes there |
|---|---|---|
| A screen, a command, the office, sound, music, colours | `web/` | `web/CLAUDE.md` |
| The character, saves, time, the week, calls and committee, offers, the guided case, colleagues, intern, management call | `career/` | `career/CLAUDE.md` |
| A company, a case, the generated universe, filings, quarters, the macro layer, a calibration figure | `situations/` | `situations/CLAUDE.md` |
| A process step, the book (carry, IRR), metrics, covenants, the LME picture | `analysis/` | `analysis/CLAUDE.md` |
| The waterfall, what a document permits, bond maths | `credit/` | `credit/CLAUDE.md` |
| An Excel drill or its grader | `drills/` | `drills/CLAUDE.md` |
| How tests run, the sandbox, mutation checks | `tests/` | `tests/CLAUDE.md` |
| The Gatto handbook (pull a chapter, section or search) | `tools/gatto.py` | `reference/README.md` |
| What to build next | `docs/roadmap.md` | |
| Why something is the way it is | `docs/history.md` | by § number |

Other folders: `models/` holds the player's graded workbooks; `data/` holds the save (never touched by tests); `companies/`, `core/`, `economy/` are the old headless Market Map universe, not used by the game (`docs/roadmap.md`); `_attic/` is the retired Streamlit interface.

**Working cheaply.** Start each piece of work in a fresh session named after its area, read that area's `CLAUDE.md`, run that area's tests while working, and the full suite once at the end. Pull a § of `docs/history.md` only when touching what it describes.

**Keeping chats cheap.** Every message resends the whole chat, so a long chat costs more per message; a fresh one starts near 80k tokens. A hook (`.claude/settings.json` → `tools/chat_size.py`) tells Claude when a chat passes 300k, and again past 400k. When it does:
1. Finish the current step; never stop mid-edit.
2. Tell Vinh in one line and offer to clear.
3. On yes, write `docs/handoff/<chat-name>.md` (at most 30 lines: what is done and committed, what is uncommitted, what is next, decisions taken and why), then clear the chat. The next message in it starts by reading that file and the area's `CLAUDE.md`.
4. Keep screenshots few and small (`scale` 0.5), read pages as text, and read only the lines needed; images and whole-file reads are what fill a chat fastest.

`python3 tools/chat_size.py` lists every chat in this project by size.

**GitHub.** The project is at `github.com/nhi146789/distressed-fund` (`origin`, branch `master`). Vinh has said (3 December 2026) to keep it up to date without asking: after every commit on `master`, run `git push origin master` and say in the reply that it was pushed. Never push `data/` or `.claude/launch.json`, and never force-push.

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
| 29 | A game with soul: people with personality, and a sim layer around the analyst | Building. Built: the floor — four colleagues and two MDs (Ferrance, Kamensky) with voices, portraits and rapport (`career/floor.py`); deal toys on your desk; the floor's mood following the credit cycle; Tom taking the other side of your commitments; an intern in season (`career/intern.py`); the management call (`career/mgmt.py`, `MGMT`); the negotiating table on Halcyon's uptier (`career/table.py`, `TABLE`). Next: the career shown in the room, set-piece moments, the day's rhythm (`docs/roadmap.md`) |

**The design tension to hold.** Reference screens he admires (Bloomberg YAS, institutional
dashboards) are *monitoring and calculation surfaces* for people who already know the process.
This is a *learning surface*: it needs sequence, explanation, a right answer and feedback.
Density is not a goal. Do not copy terminal density for its own sake — it would make the app look
more professional and teach less.

### 1.1 Decisions behind the career layer

Settled deliberately; changing one is a redesign, not a tweak (detail in `career/CLAUDE.md`).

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

## 3. Shared rules and architecture

Stack: Python 3.9+, pandas, numpy, pyyaml, openpyxl, pytest. No database. `play.command` is the only launcher (activates `.venv`, passes `--reload`). One game per save (`data/career.lock`); saves are atomic and a save that fails to read is never replaced.

**Separation:** nothing in `situations/`, `analysis/`, `credit/` or `career/` may import from `web/`. `web/server.py` adds no behaviour: every decision goes through `career.actions.do`, every number through `analysis` and `credit`. `career/` may import from `situations/` and `credit/` but not the reverse; generated situations reach the rest through `situations.library.register`. The engine must stay usable headlessly.

Rules that cross every area:
- Every printed price is the mark (`Book.quote` / `_px`), never `tranche.bid`.
- No statistic touches a price, a recovery, a waterfall or a fulcrum.
- Nothing shown before `COMMIT` carries a case's resolution.
- The framework comes from the book on disk: pull the chapter (`analysis/CLAUDE.md`), cite chapter and page, never copy the prose.
- A change to a general mechanism (one that applies to every case) applies to the guided case too, in the same piece of work: Calderon on the practice save, its workbooks in `practice-models`, and Ferrance's script in `career/guided.py` where the change shows up there. Test it on the practice save as well (Vinh, 12 December 2026).

---

## 4. Verification standard

2,750 tests; new work is not done until they pass. Each area's `CLAUDE.md` lists what its tests enforce; the full itemised list with the reason each exists is in `docs/history.md` §8. Interface changes are verified by rendering every page in a browser and reading it. "It compiles" is not verification.

### Lessons that keep recurring

- One fact written down twice with no comparison test (working capital, cash-flow sign, revolver): make one the derivation of the other and test the tie.
- A test that builds the answer the grader expects proves only self-consistency; anchor it to an independent source (the filing, the engine).
- A test that only checks a value appears somewhere cannot catch a second, wrong copy: assert every printed price is the mark.
- Screens or macro exercised only at cycle zero, or only locked, hide the bug; test at non-zero cycles and render every screen for a player who has done the work.
- The suite touching the player's save or workbooks, or two games on one save, loses a campaign; tests run in a sandbox and `Career.load` must never turn a read failure into a fresh start.
- A passing test count is not coverage; confirm each new test by reintroducing the bug and watching it fail.
- Gate by access, never correctness; a picture on a gated screen must use public inputs only, or it becomes an answer key.

---

## 5. Working conventions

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
