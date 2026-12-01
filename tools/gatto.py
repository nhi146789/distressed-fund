"""Gatto, *The Credit Investor's Handbook*, on disk and pulled by chapter, step or section.

The seven-step process is the backbone of this application, and for most of its life the
book itself was not on disk: every session rebuilt the framework from chapter titles in
CLAUDE.md. This turns the PDF in `reference/` into one text file per chapter, split on the
book's own bookmarks rather than guessed headings, and gives one command to pull what a
piece of work needs.

    python tools/gatto.py extract            # once, after dropping the PDF in reference/
    python tools/gatto.py toc                # chapters and sections, with pages
    python tools/gatto.py chapter 12         # a whole chapter, page-marked for citing
    python tools/gatto.py step 3c            # the chapter behind one of the game's steps
    python tools/gatto.py section 12 covenants
    python tools/gatto.py search "springing" [--chapter 12] [--context 300]

Everything it writes goes to `reference/gatto/`, which git ignores: the book is
copyrighted and is read, searched and cited here, never copied into the application.
Page numbers are the PDF's (1-based), which is what `[p. N]` markers in the text mean.
"""
from __future__ import annotations

import argparse
import json
import re
import sys
import unicodedata
from pathlib import Path

ROOT = Path(__file__).resolve().parents[1]
PDF = ROOT / "reference" / "credit-investors-handbook.pdf"
OUT = ROOT / "reference" / "gatto"
INDEX = OUT / "index.json"

# The game's steps, in analysis/CLAUDE.md, against the book's Part Two chapters.
STEPS = {"1": 5, "2": 6, "3a": 7, "3b": 8, "3c": 9, "4": 10, "5": 11, "6": 12, "7": 13}


def _norm(s: str) -> str:
    """Fold the book's typography (non-breaking hyphens, curly quotes) for matching."""
    s = unicodedata.normalize("NFKC", s)
    s = re.sub(r"[‐-―−]", "-", s)
    s = s.replace("‘", "'").replace("’", "'").replace("“", '"').replace("”", '"')
    return re.sub(r"\s+", " ", s).strip().lower()


def _slug(s: str) -> str:
    return re.sub(r"[^a-z0-9]+", "-", _norm(s)).strip("-")[:60]


# ---------------------------------------------------------------------------- extract
def extract() -> dict:
    try:
        import pypdf
    except ImportError:
        sys.exit("Needs pypdf: .venv/bin/pip install pypdf")
    if not PDF.exists():
        sys.exit(f"No book at {PDF}. Drop the PDF there first (see reference/README.md).")
    r = pypdf.PdfReader(str(PDF))
    n = len(r.pages)

    flat = []

    def walk(items, depth=0):
        for it in items:
            if isinstance(it, list):
                walk(it, depth + 1)
                continue
            try:
                p = r.get_destination_page_number(it)
            except Exception:                       # noqa: BLE001 - a broken bookmark is skipped
                continue
            flat.append({"depth": depth, "title": it.title.strip(), "page": p})
    walk(r.outline)

    # Chapters are the bookmarks titled "CHAPTER n:" plus the appendix case study.
    marks = []
    for i, f in enumerate(flat):
        m = re.match(r"CHAPTER\s+(\d+):\s*(.*)", f["title"])
        if m:
            marks.append({"no": int(m.group(1)), "title": m.group(2).strip(), "start": f["page"],
                          "i": i, "depth": f["depth"]})
        elif f["title"].startswith("Appendix: The Quinn"):
            marks.append({"no": 21, "title": f["title"], "start": f["page"], "i": i,
                          "depth": f["depth"]})
    # A chapter runs to the next top-level boundary: the next chapter, part, or back matter.
    bounds = sorted({f["page"] for f in flat if f["depth"] == 0} | {m["start"] for m in marks} | {n})

    OUT.mkdir(parents=True, exist_ok=True)
    chapters = []
    for m in marks:
        end = min(b for b in bounds if b > m["start"])
        pages = []
        for p in range(m["start"], end):
            pages.append(f"[p. {p + 1}]\n" + (r.pages[p].extract_text() or ""))
        text = "\n\n".join(pages)
        # Sections are the bookmarks nested under this chapter, up to the next chapter.
        nxt = next((x["i"] for x in marks if x["i"] > m["i"]), len(flat))
        sections = [{"title": f["title"], "page": f["page"] + 1}
                    for f in flat[m["i"] + 1:nxt] if f["depth"] > m["depth"]]
        if not sections:
            # Some chapters bookmark only their conclusion; fall back to the headings the
            # table of contents lists, which are set in capitals in the text itself.
            sections = []
        fname = f"ch{m['no']:02d}-{_slug(m['title'])}.txt"
        (OUT / fname).write_text(text)
        step = next((k for k, v in STEPS.items() if v == m["no"]), None)
        chapters.append({"no": m["no"], "title": m["title"], "file": fname,
                         "pages": [m["start"] + 1, end], "step": step,
                         "words": len(text.split()), "sections": sections})
    index = {"source": "Michael A. Gatto, The Credit Investor's Handbook (Wiley, 2024)",
             "pdf_pages": n, "chapters": chapters}
    INDEX.write_text(json.dumps(index, indent=1, ensure_ascii=False))
    return index


# ---------------------------------------------------------------------------- read
def load() -> dict:
    if not INDEX.exists():
        sys.exit("Not extracted yet. Run: python tools/gatto.py extract")
    return json.loads(INDEX.read_text())


def chapter(no: int) -> tuple[dict, str]:
    idx = load()
    ch = next((c for c in idx["chapters"] if c["no"] == no), None)
    if ch is None:
        sys.exit(f"No chapter {no}. Chapters: {', '.join(str(c['no']) for c in idx['chapters'])}")
    return ch, (OUT / ch["file"]).read_text()


def section(no: int, query: str) -> tuple[dict, str]:
    """From a heading that matches `query` to the next heading of the chapter.

    The text is located by the heading itself, not by page, since sections start mid-page.
    """
    ch, text = chapter(no)
    heads = [s["title"] for s in ch["sections"]] or []
    q = _norm(query)
    pick = next((h for h in heads if q in _norm(h)), None)
    norm_text = _norm(text)
    if pick is None:
        # No bookmark matches: find the words in the text and return the surrounding page.
        at = norm_text.find(q)
        if at < 0:
            sys.exit(f"No section matching {query!r} in chapter {no}. Try: toc")
        return {"title": query, "approximate": True}, _around(text, query, 3000)
    secs = ch["sections"]
    i = heads.index(pick)
    start = _heading_pos(text, secs[i])
    end = min([e for e in (_heading_pos(text, s) for s in secs[i + 1:]) if e > start]
              or [len(text)])
    return {"title": pick, "page": secs[i]["page"]}, text[start:end]


def _find(text: str, heading: str, after: int = 0) -> int:
    """Position of a heading in the raw text, tolerant of the book's dashes and spacing.

    Words are split on dashes as well as spaces: the book sets headings with em dashes
    ("DOCUMENTATION—COVENANTS"), which folded into one word never matched.
    """
    words = [re.escape(w) for w in re.split(r"[\s\-]+", _norm(heading)) if w]
    if not words:
        return -1
    pat = r"[\s\-]*".join(words)
    # Folded one character for one, so a position in the folded text is the same position
    # in the original. Curly quotes in seven headings ("J. SCREWED") failed to match before.
    m = re.compile(pat, re.I).search(text.translate(_FOLD), after)
    return m.start() if m else -1


_FOLD = {**{c: "-" for c in range(0x2010, 0x2016)}, 0x2212: "-",
         0x2018: "'", 0x2019: "'", 0x201C: '"', 0x201D: '"', 0x00A0: " "}


def _heading_pos(text: str, sec: dict) -> int:
    """Where a section actually starts: searched from the page its bookmark points to.

    Chapters often list their own section titles near the top, so the first occurrence
    of a heading is usually that list, not the section. Starting at the bookmarked page
    skips it; if the heading text cannot be matched, the page itself is the answer.
    """
    m = re.search(rf"\[p\. {sec['page']}\]", text)
    page_at = m.start() if m else 0
    pos = _find(text, sec["title"], page_at)
    return pos if pos >= 0 else page_at


def _around(text: str, query: str, width: int) -> str:
    i = _norm(text).find(_norm(query))
    raw_i = max(0, int(i * len(text) / max(1, len(_norm(text)))) - width // 3)
    return text[raw_i: raw_i + width]


def _page_at(text: str, pos: int) -> str:
    m = list(re.finditer(r"\[p\. (\d+)\]", text[:pos]))
    return m[-1].group(1) if m else "?"


def search(query: str, only: int | None = None, context: int = 240, limit: int = 30):
    idx = load()
    hits = []
    pat = re.compile(re.escape(query).replace(r"\ ", r"\s+"), re.I)
    for ch in idx["chapters"]:
        if only and ch["no"] != only:
            continue
        text = (OUT / ch["file"]).read_text()
        starts = [(_heading_pos(text, s), s["title"]) for s in ch["sections"]]
        for m in pat.finditer(text):
            sec = None
            for p, title in starts:
                if p <= m.start():
                    sec = title
            a, b = max(0, m.start() - context // 2), min(len(text), m.end() + context // 2)
            hits.append((ch["no"], sec, _page_at(text, m.start()),
                         re.sub(r"\s+", " ", text[a:b])))
            if len(hits) >= limit:
                return hits
    return hits


# ---------------------------------------------------------------------------- cli
def main(argv=None):
    ap = argparse.ArgumentParser(description=__doc__, formatter_class=argparse.RawDescriptionHelpFormatter)
    sub = ap.add_subparsers(dest="cmd", required=True)
    sub.add_parser("extract")
    sub.add_parser("toc")
    c = sub.add_parser("chapter"); c.add_argument("no", type=int)
    s = sub.add_parser("step"); s.add_argument("step", choices=list(STEPS))
    se = sub.add_parser("section"); se.add_argument("no", type=int); se.add_argument("query")
    sr = sub.add_parser("search"); sr.add_argument("query")
    sr.add_argument("--chapter", type=int); sr.add_argument("--context", type=int, default=240)
    sr.add_argument("--limit", type=int, default=30)
    a = ap.parse_args(argv)

    if a.cmd == "extract":
        idx = extract()
        for ch in idx["chapters"]:
            print(f"  ch{ch['no']:>2}  pp.{ch['pages'][0]:>3}-{ch['pages'][1]:<3} "
                  f"{ch['words']:>6} words  {len(ch['sections']):>2} sections  {ch['title'][:60]}")
        print(f"{len(idx['chapters'])} chapters written to {OUT.relative_to(ROOT)}/")
    elif a.cmd == "toc":
        for ch in load()["chapters"]:
            step = f"  [step {ch['step']}]" if ch["step"] else ""
            print(f"{ch['no']:>2}. {ch['title']}  (pp. {ch['pages'][0]}-{ch['pages'][1]}){step}")
            for sec in ch["sections"]:
                print(f"      p.{sec['page']:<4} {sec['title']}")
    elif a.cmd == "chapter":
        ch, text = chapter(a.no)
        print(f"# Chapter {ch['no']}: {ch['title']}  (pp. {ch['pages'][0]}-{ch['pages'][1]})\n")
        print(text)
    elif a.cmd == "step":
        ch, text = chapter(STEPS[a.step])
        print(f"# Step {a.step} = Chapter {ch['no']}: {ch['title']}  "
              f"(pp. {ch['pages'][0]}-{ch['pages'][1]})\n")
        print(text)
    elif a.cmd == "section":
        sec, text = section(a.no, a.query)
        print(f"# Chapter {a.no} · {sec['title']}"
              + ("  (no bookmark; nearest text)" if sec.get("approximate") else "") + "\n")
        print(text)
    elif a.cmd == "search":
        hits = search(a.query, a.chapter, a.context, a.limit)
        for no, sec, page, snip in hits:
            print(f"ch{no} · p.{page} · {sec or '-'}\n    …{snip}…\n")
        print(f"{len(hits)} hit(s){' (limit reached)' if len(hits) >= a.limit else ''}")


if __name__ == "__main__":
    main()
