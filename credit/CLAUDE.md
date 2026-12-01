# credit/ — instruments, the waterfall, LMEs and bond maths

Go here to change how claims are paid, what a credit document permits, or yield, spread,
duration and accrued interest.

Files: `instruments.py`, `recovery.py` (the waterfall), `lme.py` (what documents permit:
`available_structures`), `bondmath.py`.

Pure engine: imports nothing from `career/` or `web/`. Every recovery on screen and every
generated resolution comes from this waterfall, so a change here moves all 54 names.

## Liability management

Step 6 flags determine which structures are available. This is the heart of modern distressed
investing and the part most teaching tools omit.

| Structure | Enabled by | Vote needed | Defence |
|---|---|---|---|
| Uptier / priming | Subordination not a sacred right + incremental capacity | Majority | Blocking position or co-op |
| Drop-down | Trapdoor + unrestricted subsidiary basket | None | Only a J.Crew blocker in the original document |
| Double dip / pari-plus | Uncapped secured intercompany debt | None | A cap in the original document |
| Non-pro-rata exchange | A repurchase exception beyond pro rata tenders | Majority | Blocking position |

Litigation risk turns on two facts the player must find: whether the repurchase exception says
"open market purchase" (read narrowly in *Serta*, Fifth Circuit 2024) or "purchase at any time"
(upheld in *Mitel*, N.Y. App. Div. 2024), and which court would hear it.

## Known limit

`waterfall` pays secured claims of one rank in list order, not pari passu. Only TAMA is
affected and its double-dip lesson rests on that ordering; see `docs/roadmap.md`.

## Tests that hold it

`test_waterfall.py`, `test_bondmath.py`, `test_capital_structure.py`.

- Waterfall priority and value conservation; a junior never out-recovers a senior.
- Bond math against hand calculations (accrued $21,562.50 on 90 days of 8.625% on $1mm).
