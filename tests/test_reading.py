"""The book beside the game: every step says where to read and what to open to practise it.

`analysis.steps.READING` is the one copy of the chapter-and-page citations; the guided case
reads its `gatto` lines from it. The page checks are anchored to the book's own bookmarks
(`tools/gatto.py`) where the book is extracted, and to `CHAPTERS` everywhere else.
"""
from __future__ import annotations

import ast
import re
import sys
from pathlib import Path

import pytest

from analysis import steps as S
from career import guided

ROOT = Path(__file__).resolve().parents[1]
sys.path.insert(0, str(ROOT / "tools"))
import gatto as G  # noqa: E402

DRILL = re.compile(r"XL (\d+)$")


def test_every_step_has_a_reading_and_something_to_try():
    for st in S.STEPS:
        assert st.reading.startswith(f"ch. {st.chapter}, pp. "), (st.key, st.reading)
        assert st.try_this, st.key


def test_every_try_this_is_a_screen_or_a_drill_that_exists():
    from drills import ALL
    from web.terminal import SCREENS
    for st in S.STEPS:
        for code in st.try_this:
            m = DRILL.match(code)
            if m:
                assert 1 <= int(m.group(1)) <= len(ALL), (st.key, code)
            else:
                assert code in SCREENS, (st.key, code)


def test_the_guided_case_and_the_steps_cite_the_same_pages():
    by_key = {g.key: g for g in guided.SCRIPT}
    assert set(by_key) == set(S.READING)
    for key, reading in S.READING.items():
        assert by_key[key].gatto == reading, key
    for st in S.STEPS:
        assert by_key[st.key].gatto == st.reading


def test_the_guided_case_keeps_no_page_numbers_of_its_own():
    """A second, retyped copy is how the two would drift apart."""
    tree = ast.parse((ROOT / "career" / "guided.py").read_text())
    strings = [n.value for n in ast.walk(tree) if isinstance(n, ast.Constant)
               and isinstance(n.value, str)]
    assert not [s for s in strings if re.search(r"\bpp?\. \d", s)]


def _cites(reading: str):
    """(chapter, first, last, [pages cited inside]) for each 'ch. N, pp. a-b (...)' part."""
    for part in reading.split(";"):
        m = re.search(r"ch\. (\d+), pp\. (\d+)-(\d+)", part)
        if m:
            inner = [int(p) for p in re.findall(r"\b(\d{2,3})\b", part[m.end():])]
            yield int(m.group(1)), int(m.group(2)), int(m.group(3)), inner


def test_every_page_cited_falls_inside_its_chapter():
    chapters = {ch: (a, b) for ch, _t, a, b in S.CHAPTERS}
    for key, reading in S.READING.items():
        cites = list(_cites(reading))
        assert cites, key
        for ch, a, b, inner in cites:
            lo, hi = chapters[ch]
            assert lo <= a <= b <= hi, (key, ch)
            assert all(a <= p <= b for p in inner), (key, ch, inner)


def test_the_index_covers_every_cited_chapter_and_names_who_uses_it():
    idx = {r["chapter"]: r for r in S.book_index()}
    for key, reading in S.READING.items():
        for ch in S.cited_chapters(reading):
            assert key in [u["key"] for u in idx[ch]["used_by"]], (key, ch)
    assert all(r["used_by"] for r in idx.values())
    s3a = next(u for u in idx[7]["used_by"] if u["key"] == "s3a")
    assert s3a["try_this"] == S.STEP_BY_KEY["s3a"].try_this


@pytest.mark.skipif(not G.INDEX.exists(), reason="handbook not extracted")
def test_the_chapter_pages_are_the_books_own():
    book = {c["no"]: c for c in G.load()["chapters"]}
    for ch, _title, a, b in S.CHAPTERS:
        assert tuple(book[ch]["pages"]) == (a, b), ch
