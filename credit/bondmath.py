"""Bond and loan analytics.

A price on its own tells you very little. "The loan is at 61" becomes useful when it
becomes "61 is a 19.4% yield to maturity, 1,450 basis points over the curve, with
1.8 years of duration". This module does that arithmetic.

One distressed-specific detail matters here and is easy to miss: once an instrument
defaults it trades **flat**, meaning the buyer pays no accrued interest. Before default
the buyer pays principal plus accrued. On a $1mm face bond that is a real difference in
what you wire.
"""
from __future__ import annotations

from dataclasses import dataclass

# A simple flat benchmark curve, in decimals. Real desks use the live Treasury curve;
# this is enough to produce a spread that moves correctly with tenor.
TREASURY = {0.5: 0.0395, 1: 0.0402, 2: 0.0408, 3: 0.0415, 5: 0.0424, 7: 0.0431, 10: 0.0438, 30: 0.0455}


def treasury_yield(years: float, macro=None) -> float:
    """The government yield at a tenor.

    With a `macro` the live curve is used, so a spread on screen is measured against the
    curve the game is actually in rather than a table frozen at the start. Without one
    the static table above applies, which is what every existing caller and every bond
    maths test expects. The two agree to within a few basis points at cycle zero, by
    construction (situations/macro.py anchors to this table).
    """
    if macro is not None:
        return macro.yield_at(years)
    pts = sorted(TREASURY)
    if years <= pts[0]:
        return TREASURY[pts[0]]
    if years >= pts[-1]:
        return TREASURY[pts[-1]]
    for a, b in zip(pts, pts[1:]):
        if a <= years <= b:
            w = (years - a) / (b - a)
            return TREASURY[a] + w * (TREASURY[b] - TREASURY[a])
    return TREASURY[pts[-1]]


def benchmark_label(years: float) -> str:
    pts = [1, 2, 3, 5, 7, 10, 30]
    nearest = min(pts, key=lambda p: abs(p - years))
    return f"{nearest}y Treasury"


@dataclass
class Analytics:
    price: float                # % of par
    coupon: float               # annual, decimal
    years: float                # to the workout date
    ytm: float                  # yield to the workout date, decimal
    current_yield: float
    spread_bp: float            # over the interpolated Treasury
    mod_duration: float
    dv01: float                 # $ per $1mm face per 1bp
    accrued: float              # $ per $1mm face
    principal: float            # $ per $1mm face
    invoice: float              # principal + accrued
    trades_flat: bool
    workout: str                # what the yield is measured to
    benchmark: str

    @property
    def spread_pct(self) -> str:
        return f"{self.spread_bp:,.0f}bp"


def _price_from_yield(y: float, coupon: float, years: float, freq: int = 2) -> float:
    """Price as % of par for a bullet bond paying `coupon` and redeeming at 100."""
    n = max(1, round(years * freq))
    c = coupon * 100 / freq
    r = y / freq
    if abs(r) < 1e-12:
        return c * n + 100.0
    ann = (1 - (1 + r) ** -n) / r
    return c * ann + 100.0 / (1 + r) ** n


def yield_to_workout(price: float, coupon: float, years: float, freq: int = 2) -> float:
    """Solve for the yield that reprices the bond. Bisection: slow, exact, and never diverges."""
    if years <= 0:
        return 0.0
    lo, hi = -0.95, 5.0
    for _ in range(200):
        mid = (lo + hi) / 2
        if _price_from_yield(mid, coupon, years, freq) > price:
            lo = mid
        else:
            hi = mid
    return (lo + hi) / 2


def modified_duration(y: float, coupon: float, years: float, freq: int = 2) -> float:
    """Numerically, from a one basis point shift either way."""
    if years <= 0:
        return 0.0
    h = 0.0001
    p0 = _price_from_yield(y, coupon, years, freq)
    pu = _price_from_yield(y + h, coupon, years, freq)
    pd = _price_from_yield(y - h, coupon, years, freq)
    if p0 <= 0:
        return 0.0
    return (pd - pu) / (2 * h * p0)


def accrued_interest(coupon: float, days: int, face: float = 1_000_000.0,
                     basis: int = 360) -> float:
    """30/360 for loans and most US corporate bonds."""
    return face * coupon * days / basis


def analyse(price: float, coupon: float, months_to_maturity: int, defaulted: bool = False,
            days_accrued: int = 90, face: float = 1_000_000.0, macro=None) -> Analytics:
    """Full analytics for one instrument at one price.

    `defaulted` makes it trade flat, which is what happens to paper in default or in
    a bankruptcy case: no accrued changes hands.
    """
    years = max(0.0, months_to_maturity / 12)
    if defaulted or years <= 0:
        # Nothing to discount to: there is no contractual maturity any more.
        principal = face * price / 100
        return Analytics(price=price, coupon=coupon, years=0.0, ytm=0.0,
                         current_yield=(coupon / (price / 100)) if price > 0 else 0.0,
                         spread_bp=0.0, mod_duration=0.0, dv01=0.0, accrued=0.0,
                         principal=principal, invoice=principal, trades_flat=True,
                         workout="No maturity — claim in a restructuring",
                         benchmark="n/a")
    y = yield_to_workout(price, coupon, years)
    dur = modified_duration(y, coupon, years)
    principal = face * price / 100
    acc = accrued_interest(coupon, days_accrued, face)
    bench = treasury_yield(years, macro)
    return Analytics(
        price=price, coupon=coupon, years=years, ytm=y,
        current_yield=(coupon / (price / 100)) if price > 0 else 0.0,
        spread_bp=(y - bench) * 10_000, mod_duration=dur,
        dv01=dur * principal * 0.0001,
        accrued=acc, principal=principal, invoice=principal + acc, trades_flat=False,
        workout=f"Maturity in {years:.1f} years", benchmark=benchmark_label(years))


def tranche_analytics(t, price: float | None = None, days_accrued: int = 90,
                      macro=None) -> Analytics:
    """Analytics for a Tranche at its mid, or at a price you supply."""
    p = t.mid if price is None else price
    defaulted = t.months_to_maturity <= 0 or "default" in (t.maturity or "").lower()
    return analyse(p, t.cash_coupon, t.months_to_maturity, defaulted=defaulted,
                   days_accrued=days_accrued, macro=macro)


# --------------------------------------------------------------- pricing to recovery
YIELD_MEANINGLESS_ABOVE = 0.30
PRICE_DISTRESSED_BELOW = 72.0


def yield_is_meaningful(a: Analytics) -> bool:
    """Below about 70 cents the market has stopped pricing to maturity.

    A loan at 61 with 13 months left computes to a 68% yield to maturity. That number is
    arithmetically correct and analytically useless: nobody expects to be paid at par in
    13 months. The market is pricing to a recovery, so the right measure is the return
    from here to that recovery, not the yield to a maturity that will not happen.
    """
    return (not a.trades_flat) and a.ytm < YIELD_MEANINGLESS_ABOVE and a.price >= PRICE_DISTRESSED_BELOW


@dataclass
class RecoveryReturn:
    price: float
    recovery: float             # expected recovery, % of par
    months: int                 # to the expected resolution
    total_return: float         # decimal
    annualised: float           # decimal, simple IRR on a single cash flow
    multiple: float             # MOIC


def return_to_recovery(price: float, recovery: float, months: int) -> RecoveryReturn:
    """What you make if this resolves at `recovery` in `months`, bought at `price`."""
    price = max(price, 0.01)
    mult = recovery / price
    total = mult - 1
    yrs = max(months, 1) / 12
    ann = mult ** (1 / yrs) - 1 if mult > 0 else -1.0
    return RecoveryReturn(price, recovery, months, total, ann, mult)


def breakeven_recovery(price: float) -> float:
    """The recovery at which you get your money back. Trivially the price, and worth stating."""
    return price
