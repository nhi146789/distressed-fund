# Handoff: area-situations (3 December 2026)

## Done and committed (all pushed to origin/master)
- 0e9be74, ea21c77: deeper stacks (2–6 classes by archetype, own `STACK_STREAM`); each class priced off what it promises (`REQUIRED_SPREAD` by rank), not off par.
- 71d231f: a post-exchange name's sources and uses show the buyout stack (`_AT_CLOSE`).
- a1e1b7a: path drawn from weighted, permitted candidates on `PATH_STREAM`; only impaired names restructure.
- 756c000: `situations/endings.py`. Every generated name has its own narrative and lesson at the authored six's depth: a DIP in court, a group/outsider split (11–15 pts, conserving) on dividing paths, and the best trade named. Non-cyclicals are valued on forward EBITDA, so recoveries fell from 18 to 13 (7 cyclicals). A dividing path with no partly-paid class falls back to a prepack.
- Universe: recovers 13, prepack 14, dropdown 5, freefall 5, nonprorata 5, uptier 3, double_dip 3. Suite: 2,541 passed, 13 skipped.

## Uncommitted
- Nothing of this chat's. `.claude/launch.json` is untracked and must never be committed.

## Next (Vinh picks)
1. News chains per name and per stack (HoldCo PIK election, skipped coupon and grace period, an exchange offered to one series), with nothing carrying the resolution before COMMIT. The floor leak test (`tests/test_floor.py`) checks news against the endings.
2. One planted trap per generated name, findable in its filing and named in its lesson.
3. Other areas: more generated names (`N_PROCEDURAL` in `web/server.py` plus the arrival schedule in `career/`), and deeper stacks for the authored six (Halcyon first).

## Decisions and gotchas
- The main random stream is sacred. New randomness gets its own stream: `PROSE 0x9E05`, `STACK 0x57AC`, `PATH 0x9A7E`, `ENDING 0xE7D5`.
- The waterfall pays a rank's secured claims in list order, not pari passu, so two secured classes never share a rank.
- Resolutions use the full balance-sheet cash, as the player's `recovery_at` does; the DIP is passed in as `admin_costs`.
- Class names are at most 30 characters (the CAP column). The floor test counts class names as public.
- Already sent to the web chat: the CAP picture crowds thin blocks, and the PIK current yield was overstated (since fixed in c6c324f).
- Mutation checks run in the scratchpad copy (rsync excluding `.venv`, `data`, `models`, `.git` and `_attic`), never in the live tree.
- Sandbox screens: the existing web sandbox on a temp save, curl `/api/advance` and `/api/do`. Do not patch `Knowledge.has`.
