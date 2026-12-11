"""Generated prices respect seniority and par, at the mark, at every cycle.

The self-play QA found twelve of forty-eight names quoting a junior class level with its
senior (LIND: second lien, unsecured and HoldCo PIK all at 95.79), and generated anchors
up to 101 that Book.mark capped at 100 once the cycle moved (BELM's second lien in
Chapter 11 at 100.88 at a flat cycle). Every price checked here is the mark.
"""
from __future__ import annotations

import pytest

from analysis.portfolio import Book
from situations.macro import Macro
from situations.procedural import universe

UNIVERSE = universe(20270111, 48)
CYCLES = (-1.0, -0.5, 0.0, 0.3, 0.6, 1.0)


def _mid(book, s, t):
    bid, ask = book.quote(s, t.id)
    return (bid + ask) / 2


@pytest.mark.parametrize("cycle", CYCLES)
def test_every_junior_class_marks_strictly_below_each_senior(cycle):
    book = Book()
    book.macro = Macro(0, 0.0395, cycle)
    bad = []
    for s in UNIVERSE:
        for j in s.tranches:
            for sr in s.tranches:
                if sr.rank < j.rank and not _mid(book, s, j) < _mid(book, s, sr):
                    bad.append(f"{s.id} {j.name} {_mid(book, s, j):.2f} vs {sr.name} {_mid(book, s, sr):.2f}")
    assert not bad, bad[:10]


@pytest.mark.parametrize("cycle", CYCLES)
def test_no_generated_debt_quotes_above_par(cycle):
    book = Book()
    book.macro = Macro(0, 0.0395, cycle)
    over = [(s.id, t.name, book.quote(s, t.id)) for s in UNIVERSE for t in s.tranches
            if book.quote(s, t.id)[1] > 100.0]
    assert not over, over[:10]


def test_no_class_in_chapter_11_is_above_par_at_a_flat_cycle():
    book = Book()
    ch11 = [s for s in UNIVERSE if s.stage == "In Chapter 11"]
    assert ch11
    over = [(s.id, t.name) for s in ch11 for t in s.tranches if book.quote(s, t.id)[1] > 100.0]
    assert not over, over


def test_the_structural_gap_is_wider_than_the_floor():
    """A HoldCo PIK sits further below the first lien than a second lien does."""
    from situations.procedural import _junior_gap
    assert _junior_gap(2, 6) > _junior_gap(2, 4) > _junior_gap(4, 5) == 0.015


@pytest.mark.parametrize("cycle", CYCLES)
def test_classes_of_one_rank_in_chapter_11_mark_at_one_price(cycle):
    """Moyer p. 246: in Chapter 11, pari passu issues trade at the same level."""
    book = Book()
    book.macro = Macro(0, 0.0395, cycle)
    apart, pairs = [], 0
    for s in UNIVERSE:
        if s.stage != "In Chapter 11":
            continue
        for a in s.tranches:
            for b in s.tranches:
                if a.id < b.id and a.rank == b.rank:
                    pairs += 1
                    if book.quote(s, a.id) != book.quote(s, b.id):
                        apart.append((s.id, a.name, book.quote(s, a.id), b.name, book.quote(s, b.id)))
    assert pairs, "no Chapter 11 name has two classes of one rank to compare"
    assert not apart, apart
