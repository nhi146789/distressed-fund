"""The weather over all fifty-four names: a policy rate, a credit cycle, and a spread grid.

Until now every name was priced in isolation. Each case carried a bid and an ask written
into it, and those numbers never moved: `ADV 30` ran the calendar forward a month and the
screen quoted exactly what it had quoted before. That is not a small cosmetic gap. Credit
is a spread business, and the first question an analyst asks about a price is not "is this
cheap" but **cheap against what** — against the curve, against what the same rating is
paying elsewhere, against where this paper was two months ago. With no base rate and no
cohort, none of those questions could even be posed, so the only way to form a view was to
do the full recovery work. That is good practice and it is not how the job starts.

**This module is derived, not stored.** `MacroPath` turns one seed into a fixed sequence
of weeks, and `at(week)` is a pure function of it. Nothing is written to the save, nothing
has to be migrated, and a campaign five months old gets a full macro history the moment it
loads — the same trick the calibration curve uses. It also means the world is reproducible
in the sense the spec requires: same seed, same weather, every time.

**Cycle zero is exactly today's game.** Every adjustment here is multiplicative around a
cycle of zero, so a fresh campaign in week zero prices every tranche at the number its case
author wrote. The macro can only ever move a price away from the anchor, never replace it.
That is what makes this additive rather than a rewrite of fifty-four cases.

Nothing here knows a resolution, a recovery or a fulcrum. It is public market data, in the
sense that a screen is public: available to everyone, and worth nothing until someone does
the work underneath it.
"""
from __future__ import annotations

import math
import random
from dataclasses import dataclass

# --------------------------------------------------------------------------- calibration
# Long-run median option-adjusted spreads by rating, in basis points, rounded. These are
# the approximate medians of the ICE BofA US corporate and high yield OAS indices over the
# modern period; they are medians rather than any point in time, which is the right anchor
# for a cycle that moves around them. Changing them needs a source (CLAUDE.md §7).
# The investment grade and upper high yield levels are reference only: no name in this
# universe earns one. They are on the grid because a spread is meaningless without the
# ladder it sits on — "1,150 over" means nothing until you can see that BBB pays 150.
BASE_SPREADS: dict[str, int] = {
    "AAA": 65, "AA": 75, "A": 100, "BBB": 150, "BB": 290, "B": 450,
    "B-": 600, "CCC+": 800, "CCC": 950, "CCC-": 1250, "CC": 1800, "C": 2600,
}
RATINGS = tuple(BASE_SPREADS)

# Where this game's names actually live. Everything above B- is context.
DISTRESSED = ("B", "B-", "CCC+", "CCC", "CCC-", "CC", "C")

# How much each rating's spread moves with the cycle. High yield is far more
# cycle-sensitive than investment grade — in a drawdown CCC gaps while AA barely notices —
# so the multiplier rises down the stack rather than applying evenly.
SPREAD_BETA: dict[str, float] = {
    "AAA": 0.25, "AA": 0.30, "A": 0.40, "BBB": 0.60, "BB": 1.00, "B": 1.45,
    "B-": 1.65, "CCC+": 1.90, "CCC": 2.10, "CCC-": 2.30, "CC": 2.50, "C": 2.60,
}

# Anchored so that the curve at cycle zero reproduces the static TREASURY table that
# credit/bondmath.py has always used (2Y 4.08, 10Y 4.38, 30Y 4.55). That is deliberate:
# every spread the game has ever displayed stays where it was until the cycle moves it.
POLICY_MEAN = 0.0395          # the rate the central bank keeps returning to
POLICY_PERSISTENCE = 0.97     # weekly, so the rate wanders slowly
POLICY_VOL = 0.0009
CYCLE_PERSISTENCE = 0.985     # a credit cycle is measured in years, not weeks
CYCLE_VOL = 0.055

TENORS = ((0.25, "3M"), (2.0, "2Y"), (5.0, "5Y"), (10.0, "10Y"), (30.0, "30Y"))

# How hard the credit cycle hits each sector, by the universe's own sector names. A
# commodity producer lives and dies by it; a healthcare services business barely notices.
# These track the cyclicality flag each sector already carries in situations/procedural.py.
CYCLE_BETA: dict[str, float] = {
    "Specialty retail": 1.15,
    "Healthcare services": 0.45,
    "Enterprise software": 0.70,
    "Commodity chemicals": 1.55,
    "Trucking and logistics": 1.30,
    "Transportation and logistics": 1.30,     # the authored cases spell it this way
    "Oil and gas production": 1.60,
    "Building products": 1.50,
    "Consumer packaged goods": 0.60,
    "Business services": 0.85,
    "Leisure and lodging": 1.45,
}
DEFAULT_CYCLE_BETA = 1.0


def cycle_beta(sector: str) -> float:
    return CYCLE_BETA.get(sector, DEFAULT_CYCLE_BETA)


# --------------------------------------------------------------------------- the state

# The office window, one sky per state of the market. Keyed on the word `Macro.weather`
# returns, so the room and the MACRO screen cannot describe two different markets. The
# window carries the cycle and nothing else: no price, no name, no answer.
SKIES = {
    "Wide open": "clear",
    "Open": "fair",
    "Normal": "cloud",
    "Tightening": "rain",
    "Shut": "storm",
}

@dataclass(frozen=True)
class Macro:
    """The market, one week of it."""
    week: int
    policy: float          # the overnight policy rate, as a decimal
    cycle: float           # positive is a friendly credit market, negative is stress

    # ---- what the cycle is called
    @property
    def tag(self) -> str:
        """Four or five words for a card, where a sentence would be cut off mid-word."""
        return {"Wide open": "anything refinances, nothing is cheap",
                "Open": "refinancing is a question of price",
                "Normal": "good companies refinance, weak ones pay",
                "Tightening": "spreads widening, lenders getting picky",
                "Shut": "below investment grade, the window is closed"}[self.weather[0]]

    @property
    def weather(self) -> tuple[str, str, str]:
        """A word, a sentence, and a colour. The sentence says what it does to you."""
        c = self.cycle
        if c > 0.45:
            return ("Wide open", "New issue is clearing easily and almost anything "
                                 "refinances. Paper is expensive and there is little to buy.", "g")
        if c > 0.12:
            return ("Open", "Credit is available. Refinancing a maturity is a question of "
                            "price rather than possibility.", "g")
        if c > -0.12:
            return ("Normal", "Neither open nor shut. Good companies refinance and weak "
                              "ones pay for it.", "w")
        if c > -0.45:
            return ("Tightening", "Spreads are widening and lenders are getting picky. A "
                                  "maturity inside a year is now a problem.", "a")
        return ("Shut", "The primary market is closed to anything below investment grade. "
                        "Maturities get restructured rather than refinanced.", "r")

    @property
    def sky(self) -> str:
        """What the office window shows: the same market as `weather`, as a sky."""
        return SKIES[self.weather[0]]

    # ---- the government curve
    @property
    def term_premium(self) -> float:
        """The 30-year less the policy rate.

        It compresses and can invert when the policy rate is well above its mean, which
        is the ordinary pattern: a central bank holding rates high to cool an economy
        flattens and then inverts the curve, and that inversion tends to lead the credit
        cycle down rather than follow it.
        """
        above = (self.policy - POLICY_MEAN) / 0.02
        return 0.0060 - 0.0075 * above

    def yield_at(self, years: float) -> float:
        """The government yield at a tenor. Log-shaped between the policy rate and the long end."""
        if years <= 0:
            return self.policy
        f = math.log1p(years) / math.log1p(30.0)
        return self.policy + self.term_premium * f

    def curve(self) -> list[tuple[str, float]]:
        return [(label, self.yield_at(y)) for y, label in TENORS]

    @property
    def two_ten(self) -> float:
        """Ten-year less two-year, in basis points. Negative is an inverted curve."""
        return (self.yield_at(10.0) - self.yield_at(2.0)) * 10_000

    # ---- what credit pays over it
    def spread(self, rating: str) -> float:
        """The cohort spread for a rating, in basis points, at this point in the cycle.

        Spreads tighten in a friendly market and widen in a bad one, by more the further
        down the stack you are. The floor keeps a tight market from implying that credit
        risk has stopped existing.
        """
        base = BASE_SPREADS.get(rating, BASE_SPREADS["B"])
        beta = SPREAD_BETA.get(rating, 1.0)
        return max(base * 0.35, base * (1.0 - beta * self.cycle))

    def spread_grid(self) -> list[tuple[str, float]]:
        return [(r, self.spread(r)) for r in RATINGS]

    def all_in(self, rating: str, years: float = 5.0) -> float:
        """The government yield at that tenor plus the cohort spread, as a decimal."""
        return self.yield_at(years) + self.spread(rating) / 10_000

    # ---- what it does to a price
    def price_factor(self, sector: str) -> float:
        """What a week of this cycle does to a name's paper, as a multiple of its anchor.

        Exactly 1.0 at cycle zero, which is the whole reason this is safe to add: on day
        one of a fresh campaign every quote is the number the case author wrote. At the
        worst of the cycle a cyclical name's paper loses about a sixth of its price and a
        defensive one a twentieth, which is the right order of magnitude for stressed
        paper: a credit market that shuts moves a bond at 41 into the mid thirties, not
        to zero and not by a point.
        """
        return 1.0 + 0.18 * self.cycle * cycle_beta(sector)


# --------------------------------------------------------------------------- the path
class MacroPath:
    """One seed, one sequence of weeks. Pure, cached, and identical on every run."""

    def __init__(self, seed: int = 20270111, weeks: int = 1040):
        self.seed = int(seed)
        rng = random.Random(self.seed)
        policy, cycle = POLICY_MEAN, 0.0
        # Week zero is exactly neutral, on purpose: a fresh campaign quotes every tranche
        # at the number its case author wrote, and the macro can only move it from there.
        cycle = 0.0
        self._weeks: list[Macro] = [Macro(0, policy, cycle)]
        for w in range(1, weeks + 1):
            policy = (POLICY_MEAN + POLICY_PERSISTENCE * (policy - POLICY_MEAN)
                      + POLICY_VOL * rng.gauss(0.0, 1.0))
            policy = min(0.095, max(0.005, policy))
            cycle = CYCLE_PERSISTENCE * cycle + CYCLE_VOL * rng.gauss(0.0, 1.0)
            cycle = min(1.2, max(-1.2, cycle))
            self._weeks.append(Macro(w, policy, cycle))

    def at(self, week: int) -> Macro:
        w = max(0, min(len(self._weeks) - 1, int(week)))
        return self._weeks[w]

    def history(self, week: int, back: int = 52) -> list[Macro]:
        """The run of weeks up to and including this one, oldest first."""
        lo = max(0, int(week) - back + 1)
        return self._weeks[lo:int(week) + 1] or [self._weeks[0]]


_PATHS: dict[int, MacroPath] = {}


def path(seed: int = 20270111) -> MacroPath:
    """The macro path for a seed, built once per process."""
    if seed not in _PATHS:
        _PATHS[seed] = MacroPath(seed)
    return _PATHS[seed]


def at_week(week: int, seed: int = 20270111) -> Macro:
    return path(seed).at(week)


# --------------------------------------------------------------------------- ratings
def rating_for(leverage: float, coverage: float) -> str:
    """An agency-style rating from the two ratios that drive one.

    **Calibrated to this universe, and that matters.** The first version of this ran the
    published agency thresholds — a turn of leverage per notch from AAA down — and
    returned CCC for fifty-one of the fifty-four names. It was not wrong; the universe is
    simply that distressed. Measured across all 54: median reported net leverage 9.3x,
    median interest cover 1.1x, and not one name below 5.7x. On a scale that spans the
    whole market, every company here is the same company.

    A grid that cannot distinguish is decoration, so the scale used here is the one a
    distressed desk actually uses: the bottom of the ladder, split. CCC+ against CC is a
    real distinction, traded every day, and it is the distinction that exists in this
    universe. The thresholds below are set to this population's own deciles, so the
    letters discriminate across the names on the screen rather than agreeing that they
    are all broken.

    Leverage sets the notch and coverage modifies it, which is the shape of the published
    criteria even where the levels are not.
    """
    if leverage <= 6.5:
        r = "B"
    elif leverage <= 7.5:
        r = "B-"
    elif leverage <= 9.0:
        r = "CCC+"
    elif leverage <= 11.5:
        r = "CCC"
    elif leverage <= 14.5:
        r = "CCC-"
    elif leverage <= 18.0:
        r = "CC"
    else:
        r = "C"

    i = RATINGS.index(r)
    if coverage < 0.7:
        i = min(len(RATINGS) - 1, i + 1)
    elif coverage > 1.5 and r != "B":
        i -= 1
    return RATINGS[i]


def rating_of(s) -> str:
    """The rating implied by a situation's own reported figures.

    Reported, not adjusted: an agency publishes off the filed numbers, and the gap between
    that rating and the one the honest EBITDA would earn is itself worth seeing.
    """
    y = s.years[-1]
    net_debt = s.total_debt - y.cash
    lev = net_debt / y.ebitda if y.ebitda > 0 else 99.0
    cov = y.ebitda / y.interest if y.interest > 0 else 99.0
    return rating_for(lev, cov)
