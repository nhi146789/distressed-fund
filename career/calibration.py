"""Whether your ranges mean what you say they mean.

The game already asked for a valuation range and a conviction. It marked the range right
or wrong at resolution and then threw the rest away, which measures one case at a time
and never measures the thing an analyst is actually trying to acquire: a sense of how
sure to be. Being right six times out of ten is useful. Knowing in advance which six is
the job.

So every range is filed with a stated confidence, and this module keeps the score across
every case that has resolved. Three numbers matter, in this order:

**Hit rate against what you said.** If your 80% ranges contain the answer 80% of the
time, your 80% means eighty per cent. If they contain it 45% of the time, it does not,
and no amount of being right on individual names fixes that.

**Overconfidence**, which is the mean confidence you claimed less the rate you actually
hit. Positive means you oversell. It is the single most common failure in the job and the
one nobody tells you about, because the feedback arrives years late and attached to
something else.

**The interval score**, which stops the obvious cheat. A range of zero to infinity hits
every time, so hit rate alone rewards saying nothing. The score below charges you for the
width of every range and charges you much more for missing with a narrow one, so the only
way to improve it is to be tight *and* right.

The interval score is Winkler's (1972), as set out in Gneiting and Raftery (2007). For a
central interval at confidence 1 - a, with bounds l and u and an outcome y:

    S = (u - l) + (2/a)(l - y) if y < l, + (2/a)(y - u) if y > u

Lower is better, and it is the standard proper scoring rule for an interval, which is why
it is used here rather than something invented for the occasion. It is reported scaled by
the outcome so that a $4bn name and a $200m name are comparable, and then turned into a
0-100 mark for the screen, because an unbounded negatively-oriented score is unreadable.

Nothing here knows whether a thesis was good. It knows whether the uncertainty attached
to it was honest, which is a separate skill and the one that compounds.
"""
from __future__ import annotations

from dataclasses import dataclass

from career.judgement import CONFIDENCES

# A scaled Winkler score at or below this is full marks, and at or above the second is
# zero. A perfectly tight hit scores 0 and a typical bad miss lands well past 1.0.
GOOD_SCORE = 0.15
BAD_SCORE = 1.50


@dataclass
class Estimate:
    """One range, with what you said about it and what actually happened."""
    case_id: str
    name: str
    low: float
    high: float
    conf: int
    outcome: float
    day: int = 0

    @property
    def hit(self) -> bool:
        return self.low <= self.outcome <= self.high

    @property
    def width(self) -> float:
        return self.high - self.low

    @property
    def width_ratio(self) -> float:
        """How wide the range was against the answer. 0.5 means half the outcome wide."""
        return self.width / self.outcome if self.outcome else float("inf")

    @property
    def winkler(self) -> float:
        """Winkler's interval score, scaled by the outcome. Lower is better, 0 is perfect."""
        a = 1.0 - self.conf / 100.0
        s = self.width
        if self.outcome < self.low:
            s += (2.0 / a) * (self.low - self.outcome)
        elif self.outcome > self.high:
            s += (2.0 / a) * (self.outcome - self.high)
        return s / self.outcome if self.outcome else float("inf")

    @property
    def mark(self) -> int:
        """The scaled Winkler score as 0-100, so it can sit next to everything else."""
        w = self.winkler
        if w <= GOOD_SCORE:
            return 100
        if w >= BAD_SCORE:
            return 0
        return round(100 * (BAD_SCORE - w) / (BAD_SCORE - GOOD_SCORE))


@dataclass
class Bucket:
    """Every range filed at one confidence, and how many of them held."""
    conf: int
    hits: int
    n: int

    @property
    def rate(self) -> float:
        return 100.0 * self.hits / self.n if self.n else 0.0

    @property
    def gap(self) -> float:
        """Stated less actual. Positive is overconfident."""
        return self.conf - self.rate


@dataclass
class Curve:
    """The whole record: what you claimed, what held, and what it was worth."""
    estimates: list[Estimate]

    @property
    def n(self) -> int:
        return len(self.estimates)

    @property
    def hit_rate(self) -> float:
        if not self.estimates:
            return 0.0
        return 100.0 * sum(1 for e in self.estimates if e.hit) / self.n

    @property
    def said(self) -> float:
        """The mean confidence claimed."""
        if not self.estimates:
            return 0.0
        return sum(e.conf for e in self.estimates) / self.n

    @property
    def overconfidence(self) -> float:
        return self.said - self.hit_rate

    @property
    def interval_score(self) -> int:
        """The mean mark. Tight and right is the only way up."""
        if not self.estimates:
            return 0
        return round(sum(e.mark for e in self.estimates) / self.n)

    @property
    def mean_width(self) -> float:
        """Mean range width against the outcome, for the ones that held."""
        held = [e.width_ratio for e in self.estimates if e.hit]
        return sum(held) / len(held) if held else 0.0

    def buckets(self) -> list[Bucket]:
        out = []
        for c in CONFIDENCES:
            group = [e for e in self.estimates if e.conf == c]
            if group:
                out.append(Bucket(c, sum(1 for e in group if e.hit), len(group)))
        return out

    def verdict(self) -> tuple[str, str]:
        """A word for the state of it, and the colour to say it in."""
        if self.n < 3:
            return "not enough yet", "m"
        g = self.overconfidence
        if g > 20:
            return "badly overconfident", "r"
        if g > 8:
            return "overconfident", "a"
        if g < -20:
            return "far too cautious", "a"
        if g < -8:
            return "cautious", "b"
        return "well calibrated", "g"


def estimates(career, world) -> list[Estimate]:
    """Every range that has an answer, newest first.

    Built from what is already saved rather than from a new record, so a campaign that
    predates this module has a calibration curve the moment it resolves its next case.
    """
    from career.judgement import Calls

    out: list[Estimate] = []
    for cid in career.book.closed:
        c = Calls.from_dict(career.calls.get(cid))
        if c.ev_low is None or c.ev_high is None:
            continue
        try:
            s = world.case(cid)
        except (KeyError, AttributeError):
            continue
        truth = getattr(getattr(s, "hidden", None), "ev_at_resolution", None)
        if not truth:
            continue
        out.append(Estimate(case_id=cid, name=s.name, low=c.ev_low, high=c.ev_high,
                            conf=c.ev_conf, outcome=float(truth), day=c.day))
    out.sort(key=lambda e: e.day, reverse=True)
    return out


def curve(career, world) -> Curve:
    return Curve(estimates(career, world))
