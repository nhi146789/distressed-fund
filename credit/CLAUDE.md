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

| Structure | Routes (`credit.lme.routes`) | Vote needed | Blockers that refuse it |
|---|---|---|---|
| Uptier / priming | Extend-and-exchange (sharing binds by class; tried first), separate-agreement priming (subordination not a sacred right) or same-agreement waterfall rewrite (NYDJ), each needing incremental capacity | Majority | Serta uptier (all three), NYDJ (waterfall), omni |
| Drop-down | To an unrestricted sub (trapdoor + basket); to a non-guarantor restricted sub (trapdoor); guarantor release by minority sale (release on ceasing to be wholly owned + basket) | None | J.Crew and Envision; Pluralsight; Chewy; omni |
| Double dip / pari-plus | Uncapped secured intercompany debt | None | A cap, At Home, omni |
| Non-pro-rata exchange | A repurchase exception beyond pro rata tenders | Majority | Serta non-pro-rata exchange, omni |

**Named blockers** (`DocTerms.lme_blockers`, catalogue in `situations/blockers.py`): the nine
in the Banking Law Journal guide (March 2026, pp. 122-127) plus the omni-blocker, each with the
carve-outs the guide lists as "common points of negotiation". A structure is available if any
route is open; a route is open if its plain-terms precondition holds and every named blocker
covering it either has a carve-out that `lets_through` that route, or is not a sacred right
(then the Required Lenders waive it first, p. 122, and a no-vote structure needs that vote).
A carve-out that only narrows a blocker (`lets_through=()`) reopens nothing; a carve-out never
opens a route another blocker still holds. Incora refuses the vote-swing: without it, and with
incremental capacity, `Structure.vote_can_be_swayed` is set and the defence says a blocking
position is weaker than it looks. A deal through a carve-out takes the carve-out's litigation
read if higher. `blockers` (the display lines) is derived from `lme_blockers` in
`DocTerms.__post_init__`; no free-text line may name a blocker. The guide gives no frequencies,
so the generator's shares are this universe's assumption (`BLOCKER_STREAM`).

**The extend-and-exchange** (`_extend_exchange`, route `uptier.extend_exchange`), the
two-step uptier that took over after the Fifth Circuit's Serta ruling of 31 December 2024
(`reference/text/quest-software-lme.txt` [p. 10], [p. 11]: Better Health, Oregon Tool,
Quest). Lenders who accept a maturity extension become a class of their own; that class is
exchanged, pro rata within it, into super-priority debt. The document must say three things:
pro rata sharing binds only lenders of the same class (`DocTerms.sharing_by_class`, default
False, so an authored case opts in), there is incremental capacity for the new debt, and
subordinating the lenders left behind needs only a majority (or a Serta uptier blocker's
carve-out lets priming through). It needs no repurchase exception and no amendment to the
sharing provision, so the NYDJ blocker does not reach it; the Serta uptier blocker
("anything with the same effect") and the omni-blocker (changed maturity) do, and a Serta
carve-out opens it exactly where it opens separate-agreement priming. It is listed first, so
a sponsor that can use it does, and its litigation read is low "for now" (p. 11), raised by a
carve-out as any route's is. Its open set sits inside the Serta route's, so it changes how an
uptier is done, never whether. Halcyon's Section 2.18 shares across the whole facility, which
keeps it the Serta fact pattern.

Litigation risk on the Serta route turns on two facts the player must find: whether the repurchase exception says
"open market purchase" (read narrowly in *Serta*, Fifth Circuit 2024) or "purchase at any time"
(upheld in *Mitel*, N.Y. App. Div. 2024), and which court would hear it.

## Known limit

`waterfall` pays secured claims of one rank in list order, not pari passu. Only TAMA is
affected and its double-dip lesson rests on that ordering; see `docs/roadmap.md`.

## Tests that hold it

`test_waterfall.py`, `test_bondmath.py`, `test_capital_structure.py`, `test_blockers.py`,
`test_extend_exchange.py`.

- Waterfall priority and value conservation; a junior never out-recovers a senior.
- Bond math against hand calculations (accrued $21,562.50 on 90 days of 8.625% on $1mm).
- Blockers (`test_blockers.py`): the nine headings in the guide's text all modelled; every blocker refuses every route it names; every carve-out opens exactly the routes it says and no other; a non-sacred blocker is waivable (and a no-vote structure then needs the vote); Incora; a carve-out never beats a second blocker; display lines derived, none naming a blocker the engine ignores; "strong document" only where nothing is available. Each mutation-checked.
- Extend-and-exchange (`test_extend_exchange.py`): anchored to the newsletter's pp. 10-11; open only where sharing binds by class, priming needs a majority and capacity exists; indifferent to the repurchase words; stopped by the Serta uptier and omni blockers, not NYDJ; each Serta carve-out opens it exactly where it opens the Serta route; low litigation read where the Serta form reads high; Halcyon stays Serta; the generator draws it and its stream moves no price or path. Each mutation-checked.
