# Handoff: area-web (Office & screens)

**Role.** Standing chat for `web/`: screens, commands, the isometric office (`iso.js`), the desk close-up (`desk.js`), sound, music, colours. Read `web/CLAUDE.md` first. Run the web tests while working (`tests/test_situations.py tests/test_density.py tests/test_save_lock.py`), then the full suite once (1873 passed, 8 skipped at last run). Commit only when Vinh asks, and only this chat's files.

**Done and committed (master)**
- `3ccb0c4`: office sound (rain, thunder, phones, voices, typing, board and box sounds).
- `4ac4b01`: music (chord progressions chosen by mood, bass, bells snapped to a scale, a panic pulse).
- `b149ef6`: the comfy talking murmur (`SND.talk`/`phrase`/`syllable`: formant voices panned by desk, quieter at the terminal, thinner when the market is tense). Also took in other sessions' work: rain and lightning on the iso floor, two-digit ACT rows plus `test_act_reachable.py`, and `docs/evaluations.md`.
- `f6f835e`, three pieces:
  - **Desk close-up demo, behind `?desk`.**
    - Pressing E at your desk shows four screens: SCRN, DES, PORT, MSG. Keys 1–4 or a click open each one.
    - The phone `P` opens DEC, or MSG if no decision is waiting. The notepad `W` opens WEEK. `E` opens the full terminal. The backtick stands you up.
    - Leaving the terminal returns you to the desk.
    - `termOpen(fn, id)` and `TE.want` keep the requested screen through the boot.
  - **Colleagues' CRTs animate** (`crtLife`). This is decoration only; the glow colour still follows the floor's mood.
  - **Every screen faces its owner** (`desk()`: `screensFace = seat === 'n'`). The bank sits with its back to you, so you see their screens. The PMs face you, so you see the backs of theirs.

**Uncommitted, not this chat's:** `drills/debt.py`, `drills/ltm.py`, `tests/test_drills.py`, `tests/test_extraction_drills.py` (area-drills). Never commit `data/` (the save) or `.claude/launch.json` (local only).

**Open threads / next**
- **The `?desk` demo awaits Vinh's verdict:** whether it becomes the default sit-down (drop the `?desk` gate in `index.html`; the hook lines are marked `DESK demo`). Not yet done:
  - deal toys only appear once cases are closed;
  - the screens are a fixed four;
  - it was only checked at roughly 1280×720 and 800×600.
- **Possible further steps:** rank growing the desk (one screen at Analyst, more later), set-piece moments, the day's rhythm (`docs/roadmap.md`).

**Decisions Vinh made, and why**
- **Outer desk screens turn *in*:** their outer edge is drawn taller. He rejected the first version, which looked "carved out".
- **Screens must face their user:** realism over seeing every screen. He rejected the cheat where screens faced the camera with people behind them.
- **The redesign of the desk view was asked for ("kinda ugly").** It matches the iso palette: dusty pink wall, window sky by the hour, wood desk, props.
- **Sound and music stay synthesised.** Audio is a "comfy" murmur, never words.

**Gotchas**
- **Testing:**
  - Never test on 8777: that is Vinh's live game via `play.command`, with `--reload`.
  - Use the `web-sandbox` server in `.claude/launch.json` (port 8791, temp save via scratchpad `serve.py`; the scratchpad may be wiped, so recreate it to redirect `career.model.SAVE_PATH` and `drills.core.MODELS_DIR` to a temp dir, as `tests/conftest.py` does).
  - Log in with `POST /api/login {"name":"Test","start":"desk"}`.
- **One game per save (`data/career.lock`).** A second launch refuses while one runs. A stale lock from a dead process is taken over automatically. "Can't run the game" turned out to be an old copy still holding port 8777: kill it, then relaunch.
- **`iso.js` keeps `F` and `G` private.** In the console use `X_MIN + gx*ISO_TILE[0]` and `FLOOR_TOP + 6 + gy*ISO_TILE[1]`.
- **The browser screenshot cannot resolve CRT detail.** Crop the canvas with `toDataURL`, decode it in bash, then Read it.
- **Palette:** green, amber and red carry meaning only. Decorative animation uses amber/pale or the mood glow, never green or red for "prices".
