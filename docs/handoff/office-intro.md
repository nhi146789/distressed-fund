# Handoff: office intro, branding and start screen (web/)

Written 10 Dec 2026 when the chat passed 300k tokens. Next message: read this and `web/CLAUDE.md`.

## Done, committed and pushed (master)
- 65a71bb, 8b9300d: roadmap row (d) loan-to-own (post-reorg equity, second defaults), not agreed; it points at the "Empire building" row.
- 175b741: legibility item 4: solid nameplates and case label; key line only for the first 3 working days (`KEYS_DAYS`, `desk_day`), then a `? KEYS` tab; `?` toggles.
- 4c0f471, d8b5e6e, d1c16f2: the intro film (`SCENE.paint`, iso.js) fills the screen (144 units tall, as wide as the window) and is drawn in the office's blocks; Ferrance is `face` drawn large with `bare` and `front` (square on); your hands are forearms; the handshake is two diagonal arms meeting in the middle.
- d6fadac, 9c49681, 95e1872: the fund is **Stern Capital** everywhere (status bar, logon, boot, intro card, welcome mail, reception wall, `SC` monogram, film); "Credit Opportunities" removed. Wordmark: STERN in spaced serif, thin gold rule, CAPITAL small spaced caps (`.wm` on the logon, drawn on the film's glass).
- 975cb89, f72af1e, c1142a1: start screen (`MENU`) with energy: canvas behind (`MENU.paint`: grid, amber price lines, tape rows, scan), letters drop in, light runs through the letters, buttons rise, choice pulses and ticks; subtitle FIND THE FULCRUM · MAKE THE CALL; title `nowrap`, card `min(52em,92vw)`.

## Not done
- Asked for, not started: people sometimes walking around the floor, never crowded. Plan: one or two scenery people at a time stroll short routes (coffee, printer, a colleague's desk), pause, go back to their seat, long quiet gaps; routes checked against `isoBlocked`; never block you or a station; scenery only, no price, name or answer.
- Logon wordmark checked by computed style only (hidden until you sit at the desk); film checked at 4:3 and 16:9, not on a very tall window.
- Offered alternatives for the subtitle: BUY THE BROKEN · KNOW WHO GETS PAID; READ THE DOCUMENT · BEAT THE PRICE.

## Decisions and why
- Vinh wants the blocky voxel look everywhere, square on in the film; professional, real-firm style branding (a plain wordmark, no 3D).
- Check in the sandbox: `md-sandbox` (port 8797, throwaway save); this session cannot edit `.claude/launch.json`.
- The suite's guard fails if `data/` changes during a run: it does when Vinh's own game on 8777 saves. Not a test bug; rerun with the game closed.
