# Handoff — area-career (2 Dec 2026)

## Done (uncommitted; Vinh has not asked for a commit)
- The negotiating table on Halcyon's uptier: `career/table.py` (script, moves SIT/WALKAWAY/COUNTER/PLAY/ACCEPT/WALK, `review`, `settle`, `move` entry point).
- Three tiers on an LME: group at par (`join_group` → `decisions.answer(..., founding=True)`), late joiners at an exchange ratio (`Offer.late_ratio` = 0.78 on HALC, `cap_face` 100; or the ratio agreed at the table), lenders left out at the excluded price.
- `analysis/portfolio.py`: `late_joiner_price` (fixed pool; a better ratio comes out of the group) and `Book.late_terms`, read in `Book.resolve`, saved and loaded.
- `career/decisions.py`: `Pending.ratio`, `Pending.table`; the letter states the late terms; a lapse closes an open table.
- Web, the minimum to play it: `scr_table` + `_table_offer` (on DEC) in `web/terminal.py`, `/api/table` in `server.py`, the commands in `index.html`, and an `xlabel` on `linechart`.
- `tests/test_table.py` (85 tests); ten mutations each caught; full suite 1,992 passed, 8 skipped.
- Docs: career/, web/, situations/ CLAUDE.md, the root CLAUDE.md (row 29, test count), docs/roadmap.md (b).

## Decisions and why
- The ratio is negotiated, not the share admitted: with a share, joining always beats staying out, so walking away never makes sense.
- The plain letter's SIGN now pays late-joiner terms (about 35, not 45). Otherwise there is nothing to negotiate. Cited in Empire Today and Quest.
- Seat: Street 18; a fourth round at Street 30; COURT needs Standing 38; HOLDOUT needs Street 22 and is gone after round 2; DOCS needs the agreement read.
- Known weakness: the public LME picture puts the break-even near $132 per $1,000, so the walk-away check at the table is loose; the real lesson (true break-even about $711) comes in `settle` after resolution.

## Next
- Vinh said yes to a visual, game-like scene for the table. Sent to area-web (local_45fc5b9f…) to build: room and portraits, a tug-of-war track, cards in hand, a drag slider, pressure meters, a fixed bluff tell, sounds, a SIGNED stamp. The engine stays as it is.
- Vinh has not yet said whether to keep the two design changes above. Ask him again if he raises it.
- Roadmap (b), next part: tables on Calderon's exchange and on a plan vote; the other holders choosing too.
