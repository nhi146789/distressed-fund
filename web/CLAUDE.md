# web/ — the office and the terminal

Go here to change what the player sees: a screen, a command, the office canvas, sound, music,
the palette. Read `docs/history.md` §1.1 onward before a structural change.

Files: `server.py` (stdlib HTTP over the engine), `terminal.py` (screens as blocks),
`index.html` (terminal renderer, top bar, dialogs, sound and music, and the old front-view
office), `iso.js` (the isometric office the game opens on), `desk.js` (the desk close up).

## The office

The game opens on the isometric floor in `iso.js`: the whole Howe & Partners floor (committee room, analyst bank, two PM offices, research, the group room, lounge, reception) drawn in code, low-poly, at up to six canvas pixels per game pixel, with a camera that follows you and `Z` for the whole floor. The front-view room in `index.html` is a fallback at `?classic`. `iso.js` adds no behaviour: every station and person keeps its server.py key, is given a place in the rooms (`SPOT`, `SEAT`), and `nearest`/`nearestPerson` are replaced by tile-distance versions; walking, `E`, dialogs, the terminal, chatter and sound are `index.html`'s own. Every line in `index.html` that serves it mentions ISO. The light follows `skyHour` and `Macro.sky` like the old window, and carries no price, name or answer. `?hour=` and `?sky=` override both for checking.

## How a screen is built

The office is a canvas and the terminal is DOM text; sitting at your desk (`E`) first shows the desk close up (`desk.js`: four screens, a phone, a notepad, each opening one terminal screen; `?nodesk` skips it), then hands over to the terminal. Screens are *blocks* in `terminal.py` (head, rule, text, note, kv, table, bars, tabs, fold, readout, chips, spark, calcurve, linechart (drawn in once, then still), guide, and drawn ones `fulcrum`, `flow`, `lmeview`, `covpath`, `chart` (bars and lines over labels, level lines, bands; `quiet` for long runs, `fit` to scale lines from the data), `stack` (claims sized by face, the mark on each, an EV line, an optional range band and tags), `org` (the group and where assets can go), `days` (the week as half-day cells)), so a screen is a function plus a line in `SCREENS`, with no front-end work. 37 screens exist; `HELP` lists them grouped by process step.

The command line takes a ticker, a function, or both (`CALD CAP`), plus `B 1 5`, `S 1 5`, `COMMIT`, `ADV n`, `XL n`/`GRADE n`, `CALL FULCRUM|EBITDA|EV|LME|VIEW` (`CALL EV 900 1150 80` carries a stated confidence), `SIGN`/`DECLINE`, the table (`SIT`, `WALKAWAY 800`, `COUNTER 860`, `PLAY DOCS|COURT|HOLDOUT`, `ACCEPT`, `WALK`), `EX n`, `ASK n n n`, `LATE`, `RESET` / `RESET CONFIRM`, `PRACTICE` / `PRACTICE EXIT` / `PRACTICE RESTART`. Back is the BACK button, OFF or the backtick, never Escape (it exits full screen on a Mac); `F` toggles full screen, `M` mutes, `N` toggles music, `Z` zooms the office out and in.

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
