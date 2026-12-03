# Handoff: area-analysis (Steps & book chat), 2 Dec 2026

## Done (all uncommitted; full suite 1,907 passed, 8 skipped)
- Benchmark (roadmap row marked done): `analysis/benchmark.py`. A CCC index built from the macro path only: carry at the CCC all-in yield at 5Y, price moved by `Macro.price_factor` at the average cycle beta. Compared over each trade's dated flows: Kaplan-Schoar PME, and the index IRR over the same dates (PME+, distributions scaled by 1/PME). `case_compare`, `book_compare`, `leg_value`.
- Charts: `analysis/paths.py` (`case_path`, `book_path`, `mark_history`, `duel`). The P&L at each day's mark, replayed from the new `Book.trail` (each dated trade's position afterwards, saved), against the same cash in and out of the index.
- Screens (`web/terminal.py`): DBRF gets "AGAINST THE INDEX" (kv) and a day-by-day chart with readout cards (ahead/behind, lead changes, worst moment, widest lead). PERF gets the same for the book. TRAD gets "THE TAPE", six months of marks with your average entry as a level line. New block `linechart`, rendered by `lineChartSvg` in `web/index.html`: draws in once (LC_SEEN), pulsing live end, reduced-motion respected.
- Tests: `tests/test_benchmark.py` (18), `tests/test_paths.py` (16), every one mutation-checked (24 of 24 caught).
- Docs: `analysis/CLAUDE.md` (files, rules, tests) and `web/CLAUDE.md` (block list) updated.

## Decisions and why
- Price leg = cycle mark, not duration x CCC spread change: the duration version swung about 4% a week, four times the book's own marks, so it would have measured the two pricing rules, not the analyst. Gatto ch. 3, p. 116 says duration matters more for higher-quality paper. Rates are left out because no mark in the game moves with the curve.
- CCC bucket: the universe's median rating (B to C) and the ICE BofA CCC & Lower family that already anchors BASE_SPREADS. No published duration for that index was found.
- A macro week is 5 world days (`Clock.week_index`); a test ties the two.
- A case without a full trail (traded before it existed) is not drawn; PERF says how many were left out.

## Open
- Nothing committed. Commit when Vinh asks: analysis/benchmark.py, analysis/paths.py, analysis/portfolio.py (trail), web/terminal.py, web/index.html, the two test files, both CLAUDE.md files, docs/roadmap.md.
- The negotiation set-piece was briefed to the Career & floor chat (local_733b548d), which will propose a design to Vinh first.
- Noticed, not fixed: DBRF prints a blank FULCRUM for NRTH.
- Sandbox server script for checking screens: scratchpad serve_bench.py (seeds a save at day 500 with NRTH closed and CALD open). It will be lost when the chat clears; it is easy to recreate from the tests.
