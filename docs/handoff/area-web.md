# Handoff: area-web (Office & screens)

**Role.** Standing chat for `web/`. Read `web/CLAUDE.md` first. Web tests: `tests/test_situations.py tests/test_density.py tests/test_save_lock.py tests/test_table.py tests/test_table_scene.py tests/test_pictures.py tests/test_news_out.py`; full suite once at the end (2,043 passed, 8 skipped, 2 Dec). Commit only when Vinh asks, only this chat's files. Committed earlier: `3ccb0c4`, `4ac4b01`, `b149ef6`, `f6f835e`.

**Uncommitted, all verified, tests pass** (2 Dec):
- Desk close-up is the default on `E` (`index.html` loads `desk.js` unless `?nodesk`). Vinh's yes.
- Halcyon negotiating table drawn as a scene (`_table_scene`, `negRoom`/`negTrack`/`negHtml`). `test_table_scene.py` failures were test leakage (save path bound as a default); fixed by patching `__defaults__`.
- Pictures over words, engine + top five (area-roadmap brief): blocks `chart`/`stack`/`org` + `chartSvg`/`stackSvg`/`orgSvg`. COV headroom shading (helpers `headroom_of`/`maintenance_status` in `analysis/covenants.py`), MAT wall, CAP stack, NEWS mark + tape dots, DOCS group diagram. `test_pictures.py`, 32 tests, 8 mutations caught.
- NEWS leak: `World.arrival_of`/`news_out` in `career/world.py`; NEWS table, latest-in-full, chart and inbox posts only show items already out. DES "last on the tape" safe as is.
- Single-source flag hidden before resolution (Vinh's call): column removed from NEWS; DBRF gains "THE TAPE, MARKED". Test flips every flag and requires identical screens before resolution. Guided case only teaches the idea in general (`career/guided.py:191`), names no item. Whether a call leaned on the rumour is not computed (calls carry no link to news).
- `test_news_out.py`: 7 tests, 7 mutations caught.

- CF bridge + runway, FA, QTR, FCST pictures; `chart` gained `base` (floating bars), `axis: 2` + `unit2`. `test_pictures.py` now 62 tests, 13 mutations caught. Full suite 2,073 passed.

- WEEK grid (new `days` block, `week_grid`/`daysSvg`: ten half-days and two late nights filled in order, burnout meter against TIRED/SPENT); DBRF `dbrf_stack` (stack at face with the resolution's prices, value line, your EV range as a band green/red, FULCRUM and YOUR CALL tags; `stack` gained `band` and per-claim `tags`); TABLE's rounds chart lifted out of the closed fold. `test_pictures.py` 74 tests (+6 mutations caught, done in the live tree and restored: use a copy next time). Full suite 2,085 passed, 8 skipped. Verified by drawing the blocks on a file tab (could not add a launch.json entry from a side session).

- Committed `9a4a10b` (pictures) and `acec6ec` (fulcrum "NONE" fix from a side session).
- MACRO redesigned around pictures (uncommitted): the cycle as 52 weekly bars in the weather's colours with the weather thresholds and policy rate; the government curve now against a year ago; the spread ladder now against a year ago with your names counted per rating; the grid and the teaching in folds. `chart` gained `quiet` (no per-point labels), `fit`/`fit2` (scale from the data, lines only; a test forbids it under bars). 8 tests, 8 mutations caught in a copy. Full suite 2,090 passed.

**Next:** PORT after area-analysis finishes its benchmark lines. Possible bug for area-career: NRTH's `fulcrum_id` is "" (nothing breaks) but `judgement.mark` compares a "NONE" call to it, so the right call is marked wrong.

**Sent to area-career, 2 Dec:** breakeven $132/$1,000 looks wrong; "line against outcome" ✗ for 820 vs 711; `tests/test_table.py:376` patches only SAVE_PATH.

**Sandboxes** (`.claude/launch.json`, never commit it): `table-sandbox` 8792, `pics-sandbox` 8793 (scratchpad `serve_pics.py`: day 60, research done on CALD and HALC). Mutation copy and `run.sh` in this chat's scratchpad `mut/`.

**Gotchas**
- Never construct Game/Career outside pytest or a sandbox that patches `Career.save/load.__defaults__` (2 Dec incident; damaged copy `data/career-damaged-20261202-0303.json`).
- Never test on 8777 (Vinh's live game). Never commit `data/` or `.claude/launch.json`. `web/terminal.py` is shared with area-analysis (TRAD/DBRF/PERF) and career (TABLE/DEC) uncommitted work.
- A Bash heredoc containing JS `${...}` templates trips the safety check; edit `index.html` with the Edit tool.
- Green, amber, red carry meaning only.
