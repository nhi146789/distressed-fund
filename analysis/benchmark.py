"""The benchmark: what the market paid over the same dates as your trade.

Until this existed every case reported P&L, IRR and MOIC in absolute terms. A rally
lifts every long in the universe, so "+22% IRR" said as much about the credit cycle as
about the analyst. Gatto defines alpha as the return above an investor's benchmark or
index (ch. 3, p. 120), and his own post-mortem on a bond he recommended judges it the
same way: annualised return over the holding period against the high yield index over
the same period (ch. 13, p. 414). This module supplies that index and that comparison.

**The index.** A total-return index of distressed credit, built from nothing but the
public macro path (`situations.macro`), so it carries no case's resolution and no
statistic touches it. Each day it earns the all-in yield of the index rating at a
five-year tenor as carry (the tenor `Macro.all_in` quotes at). Each time the week turns,
its price moves as the credit cycle moves every name's paper: by the change in
`Macro.price_factor` for a sector of average cyclicality (`DEFAULT_CYCLE_BETA`). A week
in which the cycle, and so the spread, does not move returns carry and nothing else.

Why the price leg is the cycle's mark and not duration times the spread change: Gatto
gives the duration rule (ch. 3, p. 116) and says in the same place that it matters more
for higher-quality paper than for leveraged credit, which trades on price and recovery.
Here it would be wrong in a measurable way: a CCC spread moves about 110bp in a week of
this path, and 3.5 years of duration turns that into a 4% weekly swing, four times what
the same week does to any position in the book. The benchmark has to be priced by the
same market as the book, or the comparison measures the two pricing rules rather than
the analyst. Government-rate moves are left out for the same reason: no mark in the game
moves with the curve.

**Which index.** A single rating bucket, CCC, which is this universe's median rating
(`rating_of` across all 54: B to C, most of them CCC) and the bucket of the published
ICE BofA CCC & Lower US High Yield Index, the same family whose medians anchor
`BASE_SPREADS`. A broad high yield index would be half BB, a market no name here trades
in, and would make every distressed long look brilliant in a rally and dreadful in a
sell-off for reasons that are the bucket, not the analysis.

**The comparison** over a trade's own dated flows:

- Kaplan–Schoar PME (Kaplan and Schoar, "Private Equity Performance: Returns,
  Persistence, and Capital Flows", *Journal of Finance* 60, 2005): every flow carried to
  the last date at the index's return, then money out over money in. Above 1.0 beat the
  index; below lost to it.
- The index over the same dates: PME+ (Rouvinez, "Private Equity Benchmarking with
  PME+", *Venture Capital Journal*, 2003). The same contributions go into the index,
  distributions come out on the same dates scaled so the index account ends at zero; the
  IRR of that is what the market paid for being invested when you were. The scale is
  exactly 1 / PME, so PME above 1 and your IRR above the index's are the same statement.
  For one purchase and one sale it is simply the index's annualised return between them.
"""
from __future__ import annotations

from functools import lru_cache

from analysis.portfolio import _value, annualised, case_irr, holding_return
from situations.library import get_case
from situations.macro import path as macro_path

INDEX_RATING = "CCC"
INDEX_TENOR = 5.0            # years: the tenor `Macro.all_in` quotes at
INDEX_SECTOR = ""            # no sector: `cycle_beta` gives DEFAULT_CYCLE_BETA, the average name
# World days to a macro week. `Clock.week_index` is `world_day // 5` and the book marks
# against that week; analysis cannot import career, so tests/test_benchmark.py ties the two.
DAYS_PER_WEEK = 5
YEAR = 365.0                 # the same year `case_irr` discounts on
LABEL = "ICE BofA-style CCC index, built from the macro path"


def index_yield(m) -> float:
    """The index's all-in yield at one week of the macro: carry, as a decimal a year."""
    return m.all_in(INDEX_RATING, INDEX_TENOR)


def step_return(m0, m1, days: int) -> float:
    """The index's return across one move: `days` of carry at m0, then m0 -> m1's price move.

    Carry is simple interest on the year `case_irr` uses. The price move is the ratio of
    the two weeks' marks. With an unchanged cycle it is carry alone.
    """
    carry = index_yield(m0) * days / YEAR
    move = m1.price_factor(INDEX_SECTOR) / m0.price_factor(INDEX_SECTOR) - 1.0
    return carry + move


@lru_cache(maxsize=8)
def _levels(seed: int) -> tuple[float, ...]:
    """The index level on every world day the macro path covers, 1.0 on day zero."""
    p = macro_path(seed)
    n_days = len(p._weeks) * DAYS_PER_WEEK
    lv, out = 1.0, [1.0]
    for d in range(n_days - 1):
        m0 = p.at(d // DAYS_PER_WEEK)
        m1 = p.at((d + 1) // DAYS_PER_WEEK)
        lv *= 1.0 + step_return(m0, m1, 1)
        out.append(lv)
    return tuple(out)


def level(day: int, seed: int = 20270111) -> float:
    """The index on a world day. Days past the path hold the last level."""
    lv = _levels(int(seed))
    return lv[max(0, min(len(lv) - 1, int(day)))]


# --------------------------------------------------------------------------- comparison
def ks_pme(flows, lvl) -> float | None:
    """Kaplan–Schoar PME: index-adjusted money out over index-adjusted money in.

    `flows` is [(day, amount)], negative in, positive out; `lvl(day)` the index level.
    """
    dated = [(int(d), float(a)) for d, a in flows]
    flows = [(d, a) for d, a in dated if abs(a) > 1e-12]
    if not flows:
        return None
    end = lvl(max(d for d, _ in dated))       # a total loss's last date carries no money
    out = sum(a * end / lvl(d) for d, a in flows if a > 0)
    inn = -sum(a * end / lvl(d) for d, a in flows if a < 0)
    return out / inn if inn > 1e-12 else None


def index_flows(flows, lvl) -> list[tuple[int, float]] | None:
    """PME+: your contributions, with distributions scaled so the index account ends at zero.

    With nothing distributed (a total loss) there is nothing to scale, so the index account
    is paid out whole on the last date instead: the same money, the same days, in the index.
    """
    pme = ks_pme(flows, lvl)
    if pme is None:
        return None
    if pme <= 1e-12:
        dated = [(int(d), float(a)) for d, a in flows]
        end = max(d for d, _ in dated)
        paid = [(d, a) for d, a in dated if a < -1e-12]
        return paid + [(end, -sum(a * lvl(end) / lvl(d) for d, a in paid))]
    lam = 1.0 / pme
    return [(int(d), a * lam if a > 0 else a) for d, a in flows if abs(a) > 1e-12]


def compare(flows, seed: int = 20270111) -> dict | None:
    """Your IRR, the index's IRR over the same dates, the gap, and the PME.

    None when there is nothing to compare: undated flows, or no time elapsed. A hold
    under SHORT_HOLD_DAYS is compared on holding-period returns, so it needs no IRR: a
    loss of half the money in three weeks annualises past -99.99% and has none.
    """
    lvl = lambda d: level(d, seed)                                  # noqa: E731
    flows = [(int(d), float(a)) for d, a in (flows or [])]
    if not flows:
        return None
    days = max(d for d, _ in flows) - min(d for d, _ in flows)
    if days < 1:
        return None
    pme = ks_pme(flows, lvl)
    idx = index_flows(flows, lvl)
    irr = case_irr(flows)
    index_irr = case_irr(idx) if idx else None
    hpr = holding_return(flows)
    index_hpr = holding_return(idx) if idx else None
    if annualised(days):
        if irr is None or index_irr is None:
            return None
    elif hpr is None or index_hpr is None or pme is None:
        return None
    return {"irr": irr, "index_irr": index_irr,
            "gap": (irr - index_irr) if irr is not None and index_irr is not None else None,
            "pme": pme, "days": days, "annualised": annualised(days), "hpr": hpr,
            "index_hpr": index_hpr,
            "hpr_gap": (hpr - index_hpr) if hpr is not None and index_hpr is not None
            else None}


def case_compare(book, case_id: str, seed: int = 20270111) -> dict | None:
    """The comparison for one closed case, from the book's own dated flows."""
    if book.undated.get(case_id):
        return None
    return compare(book.flows.get(case_id), seed)


def leg_value(tranche_id: str, face: float, avg_price: float, mid: float) -> float:
    """What an open leg is worth at a mid, as resolution would value it.

    A long is its paper at the mid; a short is its collateral back with the price move,
    twice the entry less the mid, as `Book.resolve` and `Book.execute` cost it.
    """
    if face > 0:
        return _value(tranche_id, face, mid)
    return _value(tranche_id, -face, 2 * avg_price - mid)


def book_flows(book, day: int) -> list[tuple[int, float]]:
    """Every dated capital flow in the book, plus what is still open, marked, on `day`.

    The open legs are valued as a resolution would value them (a short's collateral back
    with the price move), at the mark — `Book.quote`'s mid — never a case's final price.
    Carry accrued since a position's last accrual is left out; it is days of coupon.
    """
    out: list[tuple[int, float]] = []
    for cid, fl in book.flows.items():
        if book.undated.get(cid):
            continue
        out += [(int(d), float(a)) for d, a in fl]
    for (cid, tid), p in book.positions.items():
        if p.face == 0 or cid in book.closed or book.undated.get(cid):
            continue
        bid, ask = book.quote(get_case(cid), tid)
        mid = (bid + ask) / 2
        out.append((int(day), leg_value(tid, p.face, p.avg_price, mid)))
    return out


def book_compare(book, day: int, seed: int = 20270111) -> dict | None:
    """The whole book against the index since its first dated trade."""
    fl = book_flows(book, day)
    res = compare(fl, seed)
    if res:
        res["since"] = min(d for d, _ in fl)
    return res
