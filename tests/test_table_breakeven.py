"""The negotiating table's breakeven, anchored to the waterfall rather than to the LME picture.

`career.table.breakeven` reads the inside and outside recoveries from
`analysis.lme_view.scenarios`. A test that re-reads the same picture would only prove the
picture agrees with itself, so this one rebuilds the uptier from the capital structure and
the credit agreement and runs `credit.recovery.waterfall` directly: same value, same admin
load, same cash, claims written out by hand.

It also pins what the figure means. `money(0.132)` prints "$132 per $1,000", which is
13.2 cents on the dollar: a ratio, always at or below par.
"""
from __future__ import annotations

from datetime import date

import pytest

from career import decisions as dec
from career import table as tb
from career.model import Career
from career.world import World
from credit.recovery import Claim, waterfall
from situations.library import get_case

KEY = next(k for k, sc in tb.SCRIPTS.items() if sc.tranche_id == "HALC_TL")
HALC = get_case("HALC")


def _career() -> Career:
    c = Career()
    c.clock.ensure_started(date(2027, 1, 11))
    c.book.execute("HALC", "HALC_TL", "buy", 25.0)
    c.knowledge.unlock("HALC", "capstruct")
    c.knowledge.unlock("HALC", "docs")
    dec.check_arrivals(c, World())
    return c


def _by_hand(ev: float) -> tuple[float, float]:
    """The document's uptier on Halcyon, written out from public inputs alone."""
    s, d = HALC, HALC.docs
    tl = s.tranche("HALC_TL")
    share = min(max(d.required_lenders, 0.5), 0.9)          # the vote's floor
    claims = [
        Claim("ABL", 1, float(s.abl_drawn), True),
        Claim("New money", 1.2, float(d.incremental_capacity), True),  # the document's ceiling
        Claim("Inside", 1.4, tl.amount * share, True),
        Claim("Outside", tl.rank, tl.amount * (1 - share), True),
        Claim("Trade", 5, float(s.trade_claims), False),
    ]
    wf = waterfall(ev, max(s.ltm.cash, 0.0), claims, admin_costs=0.05 * ev).set_index("claim")
    return float(wf.loc["Inside", "recovery_pct"]), float(wf.loc["Outside", "recovery_pct"])


def test_breakeven_is_outside_over_inside_on_the_waterfall():
    c = _career()
    be, why = tb.breakeven(c, HALC)
    ev = tb._own_picture(c, HALC)[0]
    inside, outside = _by_hand(ev)
    assert be == pytest.approx(min(1.0, outside / inside), abs=0.002)
    assert tb.money(be) in why


@pytest.mark.parametrize("ev", [600.0, 898.0, 1200.0, 1600.0])
def test_breakeven_follows_the_value_and_never_exceeds_par(ev):
    c = _career()
    from career.judgement import Calls
    calls = Calls.from_dict(c.calls.get(HALC.id))
    calls.ev_low, calls.ev_high = ev - 100.0, ev + 100.0
    c.calls[HALC.id] = calls.to_dict()
    be, _ = tb.breakeven(c, HALC)
    inside, outside = _by_hand(ev)
    assert 0.0 <= be <= 1.0
    assert be == pytest.approx(min(1.0, outside / inside), abs=0.002)
