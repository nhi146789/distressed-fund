# career/ — the player, the clock, the week and the floor

Go here to change the character, saves, time, the week, deal flow, the calls and committee,
offers with deadlines, the guided case, colleagues, the intern or the management call.

Files: `model.py` (character, clock, inbox, save, lock), `actions.py` (the verbs; every gate
lives in `do`), `world.py` (deal flow, catch-up, `roll_day`), `week.py`, `judgement.py` (the
calls, marked twice), `calibration.py`, `decisions.py` (offers on a desk-day clock),
`guided.py` (the guided case), `floor.py` (colleagues, rapport, mood, deal toys, Tom's bets),
`intern.py` (concept questions), `mgmt.py` (the CFO call), `table.py` (negotiating an LME).

May import from `situations/` and `credit/`, never from `web/`.

## The decisions behind this layer (settled; changing one is a redesign)

- **Time:** the world runs on the real calendar; the desk is closed when you are away. Invitations, votes and offers park in the inbox and wait. A long absence is capped at 30 days.
- **Character:** Standing, Street and Credibility gate access (the ad hoc group, counsel's call, committee size), never correctness. `test_career.py` reads the action layer's source and fails if it mentions a price, recovery, waterfall or fulcrum.
- **The constraint:** a day holds eight hours; covering one name properly costs 18.5. Choosing which to drop is the job.

## Rules

- Saves: atomic write (temp file, then `os.replace`). `Career.load` returns None only when no file exists; otherwise it retries and raises `UnreadableSave`, never a fresh start. One game per save via `data/career.lock` (`acquire_lock`, `record_port`, `release_lock`, `SaveLocked`); a lock from a dead process is taken over (§1.1c-octies-septies-bis).
- Two clocks (§1.1c-octies-bis): the world runs on the calendar; a decision's countdown runs on desk days, and `roll_day` is the only place `Clock.desk_day` accrues. The whole step-down ladder is printed on the offer the day it arrives. A lapse is a decline. The mechanism is general: `decisions.Offer` takes a tranche, a desk-day deadline and a decay ladder.
- Week (`week.py`): ten half-days, forty hours, two late nights; burnout signs you off for a week, never ends the career. The week layer never computes with a price or EBITDA.
- Calibration: interval score (Winkler 1972) plus overconfidence on `CAL`; `width_allowed` scales with stated confidence (default 80% = 2.02x). A range too wide to miss scores under 25; tight and right beats wide and right by 40; fewer than three estimates refuses to judge.
- Judgement: the committee refuses a missing or self-contradicting memo, gives more size for coherent half-work than careless full work; the live readout never contains the resolution EV or answer-key words.
- The guided case (§1.1c-undecies) is a second campaign on `data/practice.json` with its own lock and workbooks in `data/practice-models/`; it never reads, writes, renames or archives `career.json` or `models/`, and `RESET` inside it restarts only the practice. Calderon alone, hours topped up, every gate intact. The script is data in `guided.py`; progress is read from the save; nothing the MD says before `COMMIT` carries the resolution, and the debrief opens only after it. The first log-on offers it as the default start (`login(name, "guided")` goes through `enter_practice`). In practice each `CALL` is answered at once with `judgement.review`'s finding for that call, and a red line stays on the strip while any finding argues; it never blocks a step. The case is handed over one step at a time: the MD sits in the corner of the screen (`COACH`, `web/CLAUDE.md`), and neither `strip` nor `GUIDE` names a step before the player reaches it. The player is treated as a blank page: a screen, a function key, a HELP line or a piece of work on ACT exists only once a step has brought it in, and the first time a screen opens she explains it a section at a time (`LESSONS`, data in `guided.py`; general, never what this name's section shows).
- The floor (`floor.py`, verb `actions.talk`): Marcus, Hana, Tom and Ade, plus the two MDs (Martin Ferrance in the corner office, Kamensky, co-head, in the other; neither has rapport), talk about what is on your tape. Hearing them is free; answering costs 15 minutes, once per person per day. Rapport (0 to 3, starts at 1) is access only: at 3 a colleague takes time off one piece of work (`floor.HELPS`), never anything else. Lines are built from public news, the mark and counts of your own work.
- The room: the floor's mood is `Macro.weather` mapped to easy, steady, tense or panic, never a price. Every resolved case leaves a deal toy on your desk, cracked for a loss (`floor.shelf`). When you commit with a position, Tom takes a side from the mark alone (long below 60, a fixed contrarian streak on a third of names); `World._settle_floor` writes in who was right on resolution day, because `floor.py` never reads an outcome.
- The intern (`intern.py`): in January–February and June–August an analyst asks one concept question a day (15 minutes). General credit knowledge with figures from `situations/CLAUDE.md` calibration, never a live name; a right answer earns 5 XP, a wrong one is repeated back and Ade corrects it.
- The management call (`mgmt.py`, `actions.call_management`, `MGMT`, `ASK 1 3 5`): once per name, after the filings, one hour, three of six questions. The CFO's spin and the filings' figures side by side, every figure tied to the statements; the add-backs' legitimacy weights and the resolution are never read.
- The table (`table.py`, `SIT`, `WALKAWAY`, `COUNTER`, `PLAY`, `ACCEPT`, `WALK`, screen `TABLE`): three tiers on an LME — the group at par (`join_group`), late joiners at an exchange ratio (the letter's `Offer.late_ratio`, $780 per $1,000 on Halcyon, or what the table agrees), and lenders left out. What is negotiated is the ratio, a document term; `analysis.portfolio.late_joiner_price` turns it into a price at resolution from a fixed pool, so a better ratio comes out of the group and the gap stays inside 11-15 points. The seat needs the paper and Street 18; Street 30 buys a fourth round; arguments need work (the document) and doors (Standing 38 for litigation, Street 22 for the other holdout, who signs after round 2). Counsel follows a script: a fair counter met half way, an absurd one (10 cents over the ceiling) ignored, two end the talks and leave the letter open; "final" before the ceiling is a bluff. One round a working day, an hour each, on the solicitation's desk-day clock; a lapse is a decline. The walk-away line is written before the first round and marked against the player's own public LME picture; `settle` checks it against the outcome only after resolution.

## Tests that hold it

`test_career.py`, `test_week.py`, `test_decisions.py`, `test_calibration.py`, `test_guided.py`, `test_intro.py`,
`test_floor.py` (every line on all 54 names probed for the resolution), `test_room.py`,
`test_mgmt.py`, `test_table.py`, `test_save_safety.py`, `test_save_lock.py`, `test_reset.py`.

- Gates live in `actions.do`, not only the view; `offers` and `do` never disagree.
- Absence capped, decisions park, one day cannot cover one name, gates refuse without blocking.
- Two clocks: a 30-day absence spends no working day; every rung of the ladder is on the offer; fee floors at zero; signing sets the one flag resolution reads and restricts the name; elections cannot be withdrawn.
- Guided case: a full walk, a drill export, a restart and a `RESET CONFIRM` inside practice leave the real save and `models/` byte for byte unchanged; no coaching before commit carries the path, a resolution price, the resolution EV or a six-word run of the narrative, lesson or debrief, and the same probe finds them after resolution.
- The table: the pool conserved and the gap inside 11-15 points for any face and ratio; the three tiers in order at resolution; every sequence of moves stays inside the script's ceiling; the same moves draw the same answers at any Street or Standing; one round a working day; a lapse closes the table; no function but `settle` reads the resolution, and the screen carries none of it until the case closes.
