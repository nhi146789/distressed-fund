"""The handbook on disk agrees with the game that is built from it.

Skipped wherever the book is not extracted (it is copyrighted and never committed), so
these run on the machine that has it and nowhere else. The one that matters most is the
first: `analysis/steps.py` records which chapter each of the seven steps comes from, and
the book's own bookmarks now say the same thing — one fact written twice, compared.
"""
from __future__ import annotations

import re
import sys
from pathlib import Path

import pytest

sys.path.insert(0, str(Path(__file__).resolve().parents[1] / "tools"))
import gatto as G  # noqa: E402

pytestmark = pytest.mark.skipif(not G.INDEX.exists(),
                                reason="handbook not extracted: python tools/gatto.py extract")


def test_every_step_in_the_game_points_at_the_chapter_the_book_gives_it():
    from analysis.steps import STEPS
    idx = G.load()
    for st in STEPS:
        ch = next(c for c in idx["chapters"] if c["no"] == st.chapter)
        assert f"Step {st.number}" in ch["title"], (st.number, st.chapter, ch["title"])
        assert G.STEPS[st.number.replace("(", "").replace(")", "")] == st.chapter


def test_no_page_of_any_chapter_was_dropped():
    for ch in G.load()["chapters"]:
        text = (G.OUT / ch["file"]).read_text()
        missing = [p for p in range(*ch["pages"]) if f"[p. {p}]" not in text]
        assert not missing, f"chapter {ch['no']} is missing pages {missing}"


def test_every_section_is_found_by_its_own_heading():
    """Not by page: a section starts mid-page, and the chapter lists its own headings first."""
    for ch in G.load()["chapters"]:
        text = (G.OUT / ch["file"]).read_text()
        for s in ch["sections"]:
            at = re.search(rf"\[p\. {s['page']}\]", text)
            assert G._find(text, s["title"], at.start() if at else 0) >= 0, (ch["no"], s["title"])


def test_a_section_runs_from_its_heading_to_the_next_one():
    sec, text = G.section(12, "covenants")
    assert sec["title"].endswith("COVENANTS") and sec["page"] == 349
    assert text.lstrip().upper().startswith("STRUCTURE AND DOCUMENTATION")
    assert "AMENDMENTS" not in text.upper().split("\n", 3)[0]
    assert len(text.split()) > 800


def test_search_names_the_section_a_hit_is_in_not_the_chapter_s_list_of_them():
    hits = G.search("363(k)", only=16)
    assert hits and all(sec == "CREDIT BIDS AND 363 ASSET SALE PROCESS" for _, sec, _, _ in hits)
