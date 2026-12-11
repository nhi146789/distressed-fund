# reference

Source material the application is built against. Not shipped, not committed.

`gitignore` excludes everything here but this file: these are copyrighted texts and
they do not belong in version control.

## What belongs here

- Michael Gatto, *The Credit Investor's Handbook* (Wiley, 2024) — the seven-step
  process in `analysis/CLAUDE.md` comes from Part Two. The PDF lives here as
  `credit-investors-handbook.pdf` (copied from the Restructuring Resources folder in
  Drive), and `gatto/` holds it split into one text file per chapter.
- Anything else a case or a calibration figure is built from.

## Pulling the handbook

`tools/gatto.py` reads the extracted chapters. Run from the project root:

```bash
.venv/bin/python tools/gatto.py toc                      # chapters, sections, pages
.venv/bin/python tools/gatto.py step 6                   # the chapter behind a game step
.venv/bin/python tools/gatto.py chapter 16               # any chapter, page-marked
.venv/bin/python tools/gatto.py section 12 covenants     # one section, heading to heading
.venv/bin/python tools/gatto.py search "credit bid"      # across the book, with section and page
```

Steps map to chapters as the book does: 1→5, 2→6, 3a→7, 3b→8, 3c→9, 4→10, 5→11,
6→12, 7→13. Part Three (distressed) is chapters 14–19; 21 is the Quinn case study.

If `gatto/` is missing — a fresh checkout, or the PDF replaced — rebuild it:

```bash
.venv/bin/pip install pypdf
.venv/bin/python tools/gatto.py extract
```

It splits on the PDF's own bookmarks (264 of them), so every chapter and all 217
sections land where the book puts them. `[p. N]` in the text is the PDF page.

## Vinh's source library

The Drive folder **Restructuring Resources** holds the material Vinh chose to explain what
the game is for. Read it before designing a case, a mechanic or a calibration: it is the
best statement of the idea and the goal. Kept here locally and gitignored, because the
GitHub repository is public and these are other people's copyrighted works (decided by
Vinh, 10 December 2026).

- `sources/` holds the PDFs as downloaded; `text/` holds one text file per PDF, page-marked
  `[p. N]`, so a session can `grep` them instead of opening a PDF.
- To add one: put the PDF in `sources/`, then extract it with pypdf the way
  `tools/gatto.py extract` does, into `text/<short-name>.txt`.

| Source | Good for | File (`sources/` .pdf, `text/` .txt) |
|---|---|---|
| Gatto, *The Credit Investor's Handbook* | the seven-step process; Part Three, distressed | `credit-investors-handbook.pdf`, `gatto/` |
| Moyer, *Distressed Debt Analysis* (453 pp) | valuation, recovery, the plan, trading distressed paper | `moyer-distressed-debt-analysis` |
| *A Toolkit for Corporate Workouts* (128 pp) | out-of-court workouts | `toolkit-corporate-workouts` |
| FSB, *Thematic Review on Out-of-Court Corporate Debt Workouts* (May 2022) | how workouts run across jurisdictions | `p090522` |
| ICSI, *Corporate Restructuring, Valuations and Insolvency* (2014 study text, India) | restructuring and valuation methods; non-US law | `pp-crvi-2014` |
| One Identity, Five Tranches: The Quest Software LME | a real LME, class by class | `quest-software-lme` |
| Xerox: From Tech Obsolescence to LME Engineering | a real LME | `xerox-lme` |
| Red Lobster Restructuring Deep Dive | a real Chapter 11 | `red-lobster` |
| Pari Passu: Thrasio, Empire Today, Cyxtera, Bird Global, Anastasia Beverly Hills | short real-case write-ups | `pari-passu-<name>` |
| Restructuring Resources – Master Link List | links to further reading | `master-link-list` |
| `Six Flags Pitch.pdf` | a credit pitch, as a model of the memo | root of `reference/` |
| Distressed Debt 101 (UBS) | primer: how distressed paper trades by seniority | not here: a Drive shortcut, not in the zip |
| Buying and Selling the Troubled Company (Houlihan Lokey) | 363 sales, distressed M&A | not here: a Drive shortcut |
| A Guide to LME Blockers in the US Loan Market (*Banking Law Journal*) | the document terms that permit or block an LME | not here: a Drive shortcut |
| MF Global Holdings (Houlihan Lokey) | a real liquidation | not here: a Drive shortcut |

## How it is used

Read, searched and cited — never copied. CLAUDE.md, Working conventions: every case, number and
claim in the interface is either computed or cited. The game's prose is its own.
A step title or a named framework is a citation; a paragraph of somebody else's
writing inside the application is not.
