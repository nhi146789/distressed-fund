# Handoff: Steps & book chat (10 December 2026)

## Done and committed (all pushed to master)
- `bee0921` Gatto companion data: `Step.reading`, `Step.try_this`, `READING`, `TRY_THIS`, `CHAPTERS`, `book_index()` in `analysis/steps.py`; `career/guided.py` reads its `gatto` lines from `READING`. Tests: `tests/test_reading.py`. Office & screens chat was told the names, so it can render them.
- `c6a3592`, `77d4243` + section 6: design note `docs/design/model-by-step.md` (one model built step by step; MD coaching; Excel link). Vinh approved it.
- `e2d73b3` First build slice, drill 1 (LTM) only:
  - `drills/coach.py`: `SOURCES` (filing section + screen per input row), `annotate()` (Excel comments on export), `coach()` (one failed check, gate first, tiers 1-3, never reads `Mark.detail`).
  - `web/server.py` `drill()`: `export` writes once, then only opens the file (`_open_in_excel`, skipped under pytest or `DISTRESSED_NO_OPEN`); `check` (nothing recorded); `stat` (mtime); grade = SUBMIT.
  - `web/index.html`: `XL n`, `XL n CHECK`, `XL n SUBMIT`, and `xlWatch` (polls `stat` every 2 s, checks on each save). These page changes landed inside the web chat's commit `d8b5e6e`.
  - Tests: `tests/test_coach.py` (8 tests, every one mutation-checked).
- `99be02d` The drill Read me tab says "XL n SUBMIT", no longer "GRADE".
- Earlier: `tests/test_table_breakeven.py`. Halcyon's breakeven was $132 per $1,000 (13.2 cents on the dollar), not a price above par.

## Demo
Ran on a sandbox copy (script in this chat's scratchpad; its launch.json entry is removed). XL 1 opened Excel; every save showed Ferrance's note on the terminal, more specific on the next save. Both the demo game and the demo workbook are closed.

## Uncommitted
Nothing of this chat's. `.claude/launch.json` is local and never committed.

## Next (in order)
1. `SOURCES` / `CHECK_ROW` for the other five drills (`fin`, `debt`, `cov`, `wf`, `val`); `test_every_check_has_a_source` then covers them.
2. Screen addresses (`#<id>/<SCREEN>`) and hyperlinks in the sheet (design note section 6). Area: web.
3. First slice of the design: FCST and VAL use `calls.ebitda` (`forecast(s, a, ebitda=...)`, `web/terminal.py` ~l.1563) and print which figure they used.
4. The guided case: add the XL tab to each step's `opens`, with done = tab graded.

## Decisions and why
- A check never records and costs no hours; only SUBMIT grades. A grade is a decision, and decisions wait for the player.
- XL never rewrites an existing workbook, because re-exporting used to overwrite the player's work.
- The game never writes into the workbook after export, so a save in Excel cannot clash with it.
- The MD's name is Ferrance (`MD` in `drills/coach.py`, `MD_NAME` in `server.py`).
