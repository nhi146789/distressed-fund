# analysis/ — the seven steps, the book and the numbers behind the screens

Go here to change a step of the process, a metric, the book (positions, carry, IRR, MOIC),
the scorecard, the LME before/after picture or covenant compliance.

Files: `steps.py` (seven steps), `metrics.py` (`capital_structure(s, book=)` prices each
tranche at its marked mid), `portfolio.py` (the book), `scorecard.py`, `lme_view.py`
(before/after waterfall, public inputs only), `covenants.py` (covenant EBITDA, headroom, cap),
`benchmark.py` (the CCC index and each trade and the book against it), `paths.py` (the same,
day by day, for the charts on DBRF, PERF and TRAD).

Imports nothing from `career/` or `web/`.

## The seven-step process

From Michael Gatto, *The Credit Investor's Handbook* (Wiley, 2024), Part Two. Step titles are
the book's own chapter titles. Step 3 is split into (a), (b) and (c) as it is in the book.

| Step | Title | Deliverable in the app |
|---|---|---|
| 1 | Sources and Uses | Sources and uses table; who is selling and why |
| 2 | Qualitative Analysis | Scorecard across Gatto's eight business risks; management view |
| 3(a) | Financial Statement Analysis — Profitability | Add-back bridge; a defensible EBITDA |
| 3(b) | Financial Statement Analysis — Cash Flow and Liquidity | FCF build, maturity ladder, runway |
| 3(c) | Financial Statement Analysis — Capital Structure | Cumulative leverage through each tranche; balance sheet flow |
| 4 | Forecasting | Base and downside cases with projected ratios |
| 5 | Corporate Valuation | Football field; identified fulcrum security |
| 6 | Structuring and Documentation | Covenant and basket sheet; which LME structures are available |
| 7 | Investment Recommendation and Credit Committee Memo | Thesis, risks, exit trigger, recommendation |

Gatto's eight business risks, used verbatim in Step 2: secular decline, competitive dynamic,
cyclicality, regulation, customer concentration, product concentration, fad or fashion,
commodity exposure.

**The book is on disk** (see `tools/` and `reference/README.md`). Before writing a step, a
teaching note or anything that leans on the framework, pull the chapter:
`.venv/bin/python tools/gatto.py step 6`, `chapter 16`, `section 12 covenants`, or
`search "credit bid"`. Steps map to chapters 1→5, 2→6, 3a→7, 3b→8, 3c→9, 4→10, 5→11, 6→12,
7→13. Cite the chapter and page; never copy the prose. `tests/test_reference.py` holds
`steps.py`'s chapter numbers to the book's.

## Rules

- The book carries (§1.1c-decies): longs earn the cash coupon by days held, shorts pay it plus 50bp borrow, defaulted or in-court paper pays nothing (only the DIP pays in Chapter 11), PIK accretes to face. Callers pass `Clock.world_day` in; no day means the old book exactly. `DBRF` and `PORT` show carry, IRR and MOIC (Gatto ch. 3). Resolution prices never change.
- Resolution pays exactly the hidden final prices, never early, never uncommitted.
- Covenant EBITDA solves the circular add-back cap (base / (1 - cap)), it is not added.
- The LME picture (§1.1c-octies-nonies) uses public inputs only and never draws what the document blocks.
- The benchmark (`benchmark.py`) is a CCC index built from the macro path only: carry at the CCC all-in yield at five years, price moved by `Macro.price_factor` at the average cycle beta, so it is priced by the same market as the book (duration on the CCC spread would swing it four times as hard). Each case and the book are compared over their own dated flows: Kaplan–Schoar PME and the index's IRR on the same dates (PME+, distributions scaled by 1/PME). `paths.py` draws it day by day: the case's P&L at each day's mark, replayed from `Book.trail` (each dated trade's position afterwards), against the same cash in and out of the index; a case with no full trail is left out, never drawn wrong. A macro week is five world days, as `Clock.week_index`. Gatto ch. 3, p. 120 (alpha); ch. 13, p. 414 (a bond against the index over its hold).

## Tests that hold it

`test_book.py`, `test_carry.py`, `test_benchmark.py`, `test_paths.py`, `test_lme_view.py`, `test_reference.py`, `test_capital_structure.py`.

- Cash and NAV tie through a trade-and-resolve cycle; limits; save/reload.
- Carry: a longer hold earns more on a long and costs more on a short; accrual is path-independent; dated flows sum to the P&L and IRR solves NPV to zero.
- A total loss is IRR -100%, and its index comparison pays the index account out whole on the last date (PME+ has no distribution to scale). Its zero proceeds carry the end date, so they are dropped only after the dates are read; before 8 December 2026 DBRF printed a dash and no benchmark on a total loss, and no test had walked one to resolution (`test_selfplay.py`).
- LME picture: "before" equals `WF` on all 54; value conserved; a holdout never ahead of the group; no trace of the resolution.
- Covenant picture ties to its table and the breach marker is the first failing date.
- Benchmark: a flat week returns carry only; the index rebuilt week by week from the path at a non-zero cycle; PME and the index IRR on hand-worked flows; PME above 1 exactly when the IRR gap is positive; open legs valued at the mark; no hidden field read; DBRF and PERF print the figures.
- Paths: a closed case ends at exactly its P&L, an open one at today's mark; every mark is `Book.quote` at that week; between trades the line holds what was held then; the index line ends behind you exactly when PME is above 1; the trail survives a save; DBRF, PERF and TRAD draw the engine's numbers.
