# Handoff: office look (web/iso.js, web/index.html)

Written 9 Dec 2026 when the chat passed 300k tokens. Next message: read this and `web/CLAUDE.md`.

## Done, committed and pushed (master)
- c005599 / 118e82d: the MD (now Martin Ferrance, invented; key `ferrance`) and Kamensky, co-head, second corner office, `career/floor.py`, `web/server.py` `BOSS`/`COHEAD`.
- cd71180 legibility 1: walls down, tall things in front of you ease to a stub (`cutLevel`, `CUT`).
- 172ccc8 legibility 2: shadow and outline on you, gold ring and chevron at what E reaches, scenery people greyed (`extra`).
- ba88941 then 8aaf367 legibility 3: round heads were tried and Vinh found them goofy; back to the original blocky figures built from finer blocks (`body`), colleagues in portrait colours (`dressed`).
- 0112f19: facing comes from held keys (it flickered when taken from movement).
- 84cf875: dialogue, coach and lesson portraits drawn as blocky busts (`face` in index.html, 120px canvases).
- 1108dc3: thin dark outline on every block (`outline`, `EDGE_PX`).
- a2018a6: navy carpet on the open floor (`CARPETS`, `?carpet=` previews orange, teal, sand).

## Not done
- Legibility item 4 (roadmap row "Office legibility pass"): ticker and nameplates on solid panels, a scrolling ticker, key help only early or on `?`. Waiting for Vinh's word.
- Possibly retune the lavender, peach and stone floors to sit with navy; not asked yet.
- Ferrance is half hidden by his own desk lamp in his office (pre-existing).

## Decisions and why
- Vinh prefers the blocky voxel figures; add detail in smaller blocks, never round or cartoon shapes.
- Real people are not depicted: the MD's name is invented; Gatto stays the handbook's author.
- Check in a sandbox server (scratchpad `serve_md.py`, launch entry `md-sandbox`, port 8797), never the real save; name `tabId` on every browser step, the pane shares tabs with Vinh's game.

## Uncommitted
- `.claude/launch.json` (never committed): has `md-sandbox` and `game` (8777, real save) entries.
