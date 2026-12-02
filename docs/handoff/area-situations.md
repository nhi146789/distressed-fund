# Handoff — area-situations (Cases & market)

**Role.** The standing chat for `situations/`: the six authored cases, the 48 generated names, filings and quarters, segments, the macro layer, calibration. Read `situations/CLAUDE.md` first. Run only this area's tests while working (list at the foot of that file), the full suite once at the end. Commit only when Vinh says so; never commit `data/` or `.claude/launch.json`; never push.

**Done and committed — `39cf6e1`** ("Case write-ups at 300 words; segment notes and prose agree"), not pushed. Full suite at the commit: 1,871 passed, 8 skipped.
- `situations/prose.py` (new) builds the generated names' industry, business and management write-ups from sector, archetype and stage banks. All 48 are now 300+ words.
- The authored six's write-ups were expanded to 302–361 words, every figure checked against each case's statements.
- Three contradictions fixed: Calderon adjusted EBITDA $138M→$162M; Pinewell margin 28%→about 35%; Meridian "break-even at the operating line, after depreciation", with its February news item to match. Northwind's industry write-up now says "base product".
- `reporting.py`: `CASE_SEGMENTS` gives Calderon, Pinewell, Halcyon and Meridian their own segment notes, keyed by company name. Trucking, CPG and Leisure now have real sector shapes.
- `procedural.py`:
  - `generate(seed, index, cid=None)`: `universe()` passes a de-duplicated ticker in instead of patching the id afterwards.
  - `_headline` stops a covenant-breach one-liner promising a covenant the document lacks.
- `web/terminal.py`: in `scr_des`, `_para(body, limit=None)`, because the three-paragraph cap hid the longer write-ups.
- Tests: in `test_procedural.py`, a 300-word floor, no sentence in more than half the names, the segment note quoted, and no answer and no false covenant. In `test_situations.py`, a 300-word floor, the segment note quoted, adjusted EBITDA tying to the statements, and no "EBITDA break-even" when EBITDA is positive. Every test was mutation-checked and fails when its bug is reintroduced.
- `tests/fixtures/density_before.json`: five lines edited by hand, all deliberate corrections; nothing regenerated or lost.

**Uncommitted.** Nothing of this chat's. The working tree's other changes belong to other chats: root `CLAUDE.md`, `drills/*`, `tests/test_drills.py`, `tests/test_extraction_drills.py`, `tools/chat_size.py` and `.claude/settings.json`.

**Open threads / next.** None pending. Candidates if Vinh asks:
- give the remaining authored cases (Northwind, Tamarind) their own `CASE_SEGMENTS`;
- more wording variants in `prose.py` if repetition shows in play.

**Decisions Vinh took.**
- "Deepen generated prose".
- "Yes, authored six": the authored write-ups held to the same 300-word floor.
- "Yes, fix them": the three contradictions.
- "Yes, check and commit".

**Gotchas.**
- **The main random stream is sacred.** Each name's numbers come from `SeedSequence([seed, index])`, drawn in a fixed order. Wording uses its own stream, `SeedSequence([seed, index, PROSE_STREAM=0x9E05])`. Add a variant there, never a draw on the main stream; otherwise prices and resolutions move.
- **Write-ups show before COMMIT.** They may not carry the resolution or honest EBITDA (Step 3(a)'s answer). Quote reported EBITDA only, and ask a covenant question only when `docs.maintenance_covenant` exists.
- **The segment note is keyed on `s.id`** (`random.Random(f"seg::{s.id}")`). Anything that changes an id after generation breaks the prose/10-K tie.
- **The density fixture** (`tests/test_density.py`): never regenerate it to pass. Edit only the strings a deliberate content change touched, and justify each one. A case text change can trip it: the Pinewell comp note was reverted for that reason.
- **Mutation checks** run in a scratchpad copy (rsync excluding `.venv`, `data`, `models`, `.git` and `_attic`), never in the live tree.
- **Verify the DES render** with the density test's `EVERYTHING` unlock; otherwise the gated sections don't show.
