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

## How it is used

Read, searched and cited — never copied. CLAUDE.md, Working conventions: every case, number and
claim in the interface is either computed or cited. The game's prose is its own.
A step title or a named framework is a citation; a paragraph of somebody else's
writing inside the application is not.
