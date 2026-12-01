"""The size of the in-group / out-group gap in a non-pro-rata transaction.

Halcyon resolved its participants at 41 and its excluded lenders at 37: four points,
on a case whose lesson is that the group decides who gets the pool. Real non-pro-rata
exchanges separate the two by far more (Pari Passu estimates, cited in situations/CLAUDE.md, Calibration):
Empire Today's ad hoc group exchanged at 93 against 82 for the out-group, with 2024 LMEs
typically giving non-group lenders a 10-15 point worse exchange; Quest Software, 92
against 77. A four-point gap taught that joining the group barely matters, which is the
opposite of what the market prices.
"""
import pytest

from situations.library import get_case

GROUP_SHARE = 0.54          # the 8-K and the narrative: 54% consented, 46% left out


def test_halcyon_gap_is_in_the_observed_range():
    h = get_case("HALC").hidden
    gap = h.participated_bonus["HALC_TL"] - h.excluded_penalty["HALC_TL"]
    assert 11 <= gap <= 15, f"a {gap}-point gap is not what non-pro-rata exchanges pay"


def test_halcyon_split_conserves_the_pool():
    """The exchange divides the pool, it does not enlarge it: the group's share at the
    participated price plus the rest at the excluded price is the aggregate recovery."""
    h = get_case("HALC").hidden
    blended = (GROUP_SHARE * h.participated_bonus["HALC_TL"]
               + (1 - GROUP_SHARE) * h.excluded_penalty["HALC_TL"])
    assert blended == pytest.approx(h.final_prices["HALC_TL"], abs=0.5)


def test_halcyon_text_quotes_its_own_figures():
    h = get_case("HALC").hidden
    p, e = h.participated_bonus["HALC_TL"], h.excluded_penalty["HALC_TL"]
    assert f"Participants finished at {p:.0f}" in h.narrative
    assert f"Excluded finished at {e:.0f}" in h.narrative
    assert "four points" not in h.lesson
