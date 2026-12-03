# web/ — the office and the terminal

Go here to change what the player sees: a screen, a command, the office canvas, sound, music,
the palette. Read `docs/history.md` §1.1 onward before a structural change.

Files: `server.py` (stdlib HTTP over the engine), `terminal.py` (screens as blocks),
`index.html` (terminal renderer, top bar, dialogs, sound and music, and the old front-view
office), `iso.js` (the isometric office the game opens on), `desk.js` (the desk close up).

## The office

The game opens on the isometric floor in `iso.js`: the whole Howe & Partners floor (committee room, analyst bank, two PM offices, research, the group room, lounge, reception) drawn in code, low-poly, at up to six canvas pixels per game pixel, with a camera that follows you and `Z` for the whole floor. The front-view room in `index.html` is a fallback at `?classic`. `iso.js` adds no behaviour: every station and person keeps its server.py key, is given a place in the rooms (`SPOT`, `SEAT`), and `nearest`/`nearestPerson` are replaced by tile-distance versions; walking, `E`, dialogs, the terminal, chatter and sound are `index.html`'s own. Every line in `index.html` that serves it mentions ISO. The light follows `skyHour` and `Macro.sky` like the old window, and carries no price, name or answer. `?hour=` and `?sky=` override both for checking.

## The intro

Before the office, `INTRO` in `index.html` plays the first morning: a title, the fund, and the MD telling you what the job is. Then `TOUR` in `iso.js`: Elena gets up, meets you off the lift and walks you past every station (her route is checked against `isoBlocked`), saying what each is for; you follow her trail. The first time you sit at the terminal, `TTOUR` in `index.html` outlines each part of it in turn and ends on the name in front of you ("We have Calderon here. Let's see."). Each part plays once per campaign (`intro_seen`, `tour_seen`, `terminal_seen` on the character, set through `career.actions.watch_intro` via `/api/intro`); the terminal tour is marked before the logon, since a guided start opens practice, which never writes the real save. Later launches get a two-second title card once per sitting; the `INTRO` command replays the cards. ENTER, SPACE or a click moves on, `S` skips, `?nointro` leaves the intro and the walk out. The figures (date, hours in a day, `cover_hours`, the tape, station names) come from the state.

In the guided case, `COACH` in `index.html` takes over where the terminal tour ends. Elena's portrait (her `look` from `career/floor.py`, drawn by `face` on a canvas of its own) appears as a card in the bottom-right corner, over the office and the terminal alike. It shows only the step in hand: its brief, the one thing to do next and which part of the step it is. When a part is done she says what comes next; when the whole step is done she says so, then hands over the next step, after a click or by herself after a few seconds. Later steps are never shown: `guided.strip` carries nothing past the current step, and `GUIDE` lists only the steps reached so far. Clicking her face minimises the card (remembered in `localStorage`), and a pulse means she has something new. A new step always brings her back. The `guide` block is fed to `COACH` and no longer drawn on the page. The card reads `S.guide` and adds no behaviour. She stays hidden during `INTRO`, `TOUR`, `TTOUR` and the logon.

The player in practice is treated as a blank page (`LESSON` in `index.html`):
- **Screens not reached yet** show a NOT YET page, and the function keys, HELP and ACT carry only what the steps reached so far have brought in (`guided.introduced`, `screens_so_far`, `work_so_far`).
- **The first time a screen opens**, it shows only its first section. Elena then builds it in front of you: each section appears and is outlined as she explains what it is and how to read it. A lesson on a tab opens that tab. Her last word is the work this step wants.
- **The words and where they sit** come from the server (`guided.LESSONS`, sent as `lessons` on the screen); the page only shows them. ENTER or a click moves on; `S` shows the whole screen.
- **Afterwards** the screen opens whole: `/api/practice` `toured` goes to `guided.note_toured`.
- **The function key** her instruction names glows.

## How a screen is built

The office is a canvas and the terminal is DOM text; sitting at your desk (`E`) first shows the desk close up (`desk.js`: four screens, a phone, a notepad, each opening one terminal screen; `?nodesk` skips it), then hands over to the terminal. Screens are *blocks* in `terminal.py` (head, rule, text, note, kv, table, bars, tabs, fold, readout, chips, spark, calcurve, linechart (drawn in once, then still), guide, and drawn ones `fulcrum`, `flow`, `lmeview`, `covpath`, `chart` (bars and lines over labels, level lines, bands; `quiet` for long runs, `fit` to scale lines from the data), `stack` (claims sized by face, the mark on each, an EV line, an optional range band and tags), `org` (the group and where assets can go), `days` (the week as half-day cells)), so a screen is a function plus a line in `SCREENS`, with no front-end work. 37 screens exist; `HELP` lists them grouped by process step.

The command line takes a ticker, a function, or both (`CALD CAP`), plus `B 1 5`, `S 1 5`, `COMMIT`, `ADV n`, `XL n`/`GRADE n`, `CALL FULCRUM|EBITDA|EV|LME|VIEW` (`CALL EV 900 1150 80` carries a stated confidence), `SIGN`/`DECLINE`, the table (`SIT`, `WALKAWAY 800`, `COUNTER 860`, `PLAY DOCS|COURT|HOLDOUT`, `ACCEPT`, `WALK`), `EX n`, `ASK n n n`, `LATE`, `RESET` / `RESET CONFIRM`, `PRACTICE` / `PRACTICE EXIT` / `PRACTICE RESTART`, `INTRO`. Back is the BACK button, OFF or the backtick, never Escape (it exits full screen on a Mac); `F` toggles full screen, `M` mutes, `N` toggles music, `Z` zooms the office out and in.

Density (`docs/history.md` §1.1c-quinquies-bis): the answer first, teaching in a `fold`, content in `tabs`. Number keys switch tabs when the command line is empty.

## Rules for this layer

- `server.py` adds no behaviour: every decision goes through `career.actions.do`, every number through `analysis` and `credit`. Nothing outside `web/` may import from it.
- Every printed price is the mark (`_px(g, s, tranche_id)` / `Book.quote`), never `tranche.bid`.
- Gated screens charge hours; filings are public and free, the processed analysis is gated. Screening (`DES`) shows public figures only and never a fulcrum, LME structure or recovery.
- A picture on a gated screen uses public inputs only, or it becomes an answer key.
- Reset never deletes: `RESET CONFIRM` renames the save with a datestamp and moves the graded workbooks to `models/archive-<stamp>`; renaming back restores the campaign.
- `Game._boot` takes the save lock (`career.model.acquire_lock`) before loading; a second game refuses to start.
- The office sky follows the time of day and `Macro.sky` (§1.1c-septies-bis); the floor's mood follows `Macro.weather` (see `career/CLAUDE.md`).
- Music and sound are synthesised in the browser, no asset files; mute persists.
- Palette: amber accent, green/amber/red carrying meaning only. Prose in a system sans, numbers in mono (§1.1c-octies).

## Tests that hold it

- Every screen in `SCREENS` renders against the real `Game`, unlocked and locked, on four cases (`tests/test_situations.py`).
- `DES`/`VAL`/`COV` still carry every string in `tests/fixtures/density_before.json`; `DOCS` carries every source quote (`tests/test_density.py`).
- One game per save (`tests/test_save_lock.py`).
- Every picture draws the engine's numbers, only what is public, and every block type has a renderer (`tests/test_pictures.py`).

Interface changes are verified by rendering every page in a browser and reading it. Start the
server on a spare port against a temp save, never 8777 or the real save: `play.command` may be
running with `--reload`.
