# Handoff: area-web (Office & screens)

**Role.** Standing chat for `web/`. Read `web/CLAUDE.md` first. Web tests: `tests/test_pictures.py tests/test_situations.py tests/test_density.py tests/test_save_lock.py tests/test_table.py tests/test_table_scene.py tests/test_news_out.py tests/test_reset.py tests/test_intro.py`; full suite at the end (2,597 passed, 13 skipped, 8 Dec). Vinh's standing rule: push `master` after every commit (root CLAUDE.md); commit only this chat's files, never `data/` or `.claude/launch.json`.

**Done and pushed (3–8 Dec).**
- Pictures over words, all screens (roadmap row closed): PORT last (`port_nav_chart`, `port_size_chart`).
- Start screen `MENU` (RESUME / NEW GAME, `/api/newgame`), `EXIT` under the status bar; a reset keeps the newest 3 archives (`Career.prune`, `drop_model_archive`; only `career-YYYYMMDD-HHMMSS.json` names).
- Opening plays once per campaign; no title card on later launches.
- CAP stack: 18px minimum block, halo figures; CURR reads PIK for pay-in-kind notes.
- Short holds: under `SHORT_HOLD_DAYS` (90, `analysis/portfolio.py`) screens show HPR, spelt out once per screen; `benchmark.compare` needs no IRR for a short hold.
- Browser pass (e289698): end labels cut to the margin (`endLabel`), `LME_MINH` for LME/fulcrum stacks, status-bar date/pips spacing, desk hides `#hint`, FULCRUM "none" text.
- Gatto companion (2a2c872): READ line on every step screen (`STEP_OF`, `read_line`, added in `render`); EDU opens on `gatto_index()` from `analysis.steps.book_index`.

**Uncommitted:** nothing of this chat's. `docs/roadmap.md` has another chat's edits.

**Open, reported to area-roadmap, not fixed:** no on-screen list of the last three games; `?classic` room labels overlap; lesson card may stay up after leaving practice mid-lesson (untested via `PRACTICE EXIT`).

**Sandbox.** `.claude/launch.json` cannot be edited from this chat. `pics-sandbox` (port 8793) runs `/private/tmp/.../00ccfe82-.../scratchpad/serve_pics.py`, recreated 8 Dec: day 130, research on CALD/HALC/NRTH/PINE, NRTH resolved after 21 days (HPR), CALD after 120 (IRR). Scratchpads vanish; recreate from this description. A JS sweep that renders every screen through `renderBlocks` and checks SVG text overlap/clipping found every fault in the browser pass; rerun it after drawing changes.

**Gotchas.** Never test on 8777 (Vinh's game). Never build Game/Career outside pytest or a sandbox patching `save/load/archive/archives/prune` defaults. Do mutations in a throwaway copy. Close browser tabs and stop servers when done (music keeps playing). Green, amber, red carry meaning only.
