"""Quarterly reporting and segments, derived from a case's annual drivers.

Why this module exists. The case library gives three annual periods, which is what a
screen shows and what a teaching example usually stops at. It is not what an analyst
works from. Real diligence happens in quarters: you read the 10-K and the three 10-Qs,
you *derive* the fourth quarter because nobody files one, and the thing you are looking
for is the trajectory inside the year — whether a company that reports a flat year
actually exited it at a materially lower run-rate. A full-year adjusted EBITDA can look
defensible while the fourth quarter annualises thirty per cent below it. That gap is
where distressed opportunities and distressed mistakes both live.

Nothing here is new data invented alongside the cases. Every quarter is derived from the
annual figures the case already states, under one hard constraint: **the four quarters of
a period sum exactly to that period's annual line.** So the quarterly grid can never
disagree with the rest of the engine, and a player who sums the quarters gets the number
on the screen, to the cent. Tests enforce this for all 54 names.

Two periods are built: the eight quarters covering `years[-2]` and `years[-1]`. That is
what a current 10-K plus comparatives actually gives you.

Segments work the same way. Two or three reportable segments per case, each with its own
revenue, margin, trajectory and valuation multiple, summing to the consolidated figure
after an unallocated corporate cost line — because that corporate line is what makes a
sum-of-the-parts differ from the blended multiple, and the difference is the whole point
of running one.
"""
from __future__ import annotations

import random
from dataclasses import dataclass, field

from situations.model import Situation, YearFigures

MONTHS = ["Jan", "Feb", "Mar", "Apr", "May", "Jun",
          "Jul", "Aug", "Sep", "Oct", "Nov", "Dec"]


# --------------------------------------------------------------------------- quarters
@dataclass
class Quarter:
    """One reported quarter. Balance sheet figures are as at the quarter end."""
    label: str                  # "Q3 FY26"
    period_end: str             # "Sep-26"
    fy: int                     # 0 = most recent full period, -1 = the one before
    q: int                      # 1..4
    filed: bool                 # False for Q4: no 10-Q is filed for the fourth quarter

    revenue: float
    cogs: float
    sga: float
    da: float
    interest: float
    ebitda: float               # reported, before add-backs
    addbacks: list[tuple[str, float, float]]
    capex: float
    delta_nwc: float

    cash: float
    receivables: float
    inventory: float
    payables: float

    @property
    def gross_profit(self) -> float:
        return self.revenue - self.cogs

    @property
    def ebit(self) -> float:
        return self.ebitda - self.da

    @property
    def adjusted_ebitda(self) -> float:
        return self.ebitda + sum(a[1] for a in self.addbacks)

    @property
    def honest_ebitda(self) -> float:
        return self.ebitda + sum(a[1] * a[2] for a in self.addbacks)

    @property
    def margin(self) -> float:
        return self.ebitda / self.revenue if self.revenue else 0.0

    @property
    def nwc(self) -> float:
        return self.receivables + self.inventory - self.payables


# Seasonality: how a year's revenue falls across its quarters, by sector. These are
# shapes, not forecasts — a retailer's fourth quarter, a chemical plant's turnaround,
# a software company's year-end renewal cycle. They sum to 1.0 by construction.
SEASON = {
    "Specialty retail":        (0.215, 0.225, 0.230, 0.330),
    "Consumer products":       (0.235, 0.255, 0.250, 0.260),
    "Healthcare services":     (0.248, 0.252, 0.245, 0.255),
    "Commodity chemicals":     (0.265, 0.270, 0.230, 0.235),
    "Oil and gas production":  (0.250, 0.258, 0.252, 0.240),
    "Building products":       (0.215, 0.285, 0.285, 0.215),
    "Business services":       (0.240, 0.245, 0.250, 0.265),
    "Enterprise software":     (0.230, 0.240, 0.245, 0.285),
    "Transport and logistics": (0.235, 0.250, 0.255, 0.260),
    "Media":                   (0.230, 0.245, 0.245, 0.280),
    "Restaurants":             (0.240, 0.260, 0.255, 0.245),
    "Industrial manufacturing": (0.235, 0.255, 0.250, 0.260),
}
DEFAULT_SEASON = (0.245, 0.252, 0.250, 0.253)


def _season(sector: str) -> tuple[float, float, float, float]:
    return SEASON.get(sector, DEFAULT_SEASON)


def _fye_month(s: Situation) -> int:
    """Fiscal year end, taken from the as-of date: the last row is the year just closed."""
    last = s.years[-1].label
    for i, m in enumerate(MONTHS):
        if m.lower() in last.lower():
            return i + 1
    for i, m in enumerate(MONTHS):
        if m.lower() in (s.as_of or "").lower():
            return i + 1
    return 12


def _end_label(fye_month: int, year: int, q: int) -> str:
    m = ((fye_month - 1) + 3 * (q - 4)) % 12 + 1
    yr = year if m <= fye_month else year - 1
    return f"{MONTHS[m-1]}-{yr % 100:02d}"


def _fy_number(s: Situation) -> int:
    """The calendar year the most recent reported period ends in."""
    last = s.years[-1].label
    digits = "".join(c for c in last if c.isdigit())
    if len(digits) >= 2:
        return 2000 + int(digits[-2:])
    return 2027


def _split(total: float, weights: tuple[float, ...]) -> list[float]:
    """Split a total across weights so the parts sum to the total exactly."""
    parts = [total * w for w in weights[:-1]]
    parts.append(total - sum(parts))
    return parts


def _quarter_weights(base: tuple[float, float, float, float], tilt: float
                     ) -> tuple[float, float, float, float]:
    """Bend the seasonal shape by a trend running through the year.

    `tilt` is the share of the year's growth that happens within it rather than between
    years. Negative tilt moves revenue out of the later quarters, which is what a
    deteriorating business looks like quarter by quarter.
    """
    adj = [b * (1 + tilt * (i - 1.5) / 1.5) for i, b in enumerate(base)]
    tot = sum(adj)
    return tuple(a / tot for a in adj)  # type: ignore[return-value]


def quarters(s: Situation) -> list[Quarter]:
    """Eight quarters: `years[-2]` then `years[-1]`, each summing to its annual line."""
    rng = random.Random(f"q::{s.id}")
    sector_season = _season(s.sector)
    fye = _fye_month(s)
    fy_end_year = _fy_number(s)
    out: list[Quarter] = []

    prior_year, this_year = s.years[-2], s.years[-1]
    # The within-year tilt follows the direction the business is travelling. A company
    # whose revenue fell 6% between the two periods did not fall evenly: the second half
    # is worse than the first, and the exit rate is worse than the average.
    growth = (this_year.revenue / prior_year.revenue - 1) if prior_year.revenue else 0.0
    base_tilt = max(-0.30, min(0.30, growth * 2.2))

    for idx, (yf, year_end) in enumerate(((prior_year, fy_end_year - 1),
                                          (this_year, fy_end_year))):
        tilt = base_tilt * (0.6 if idx == 0 else 1.0)
        w = _quarter_weights(sector_season, tilt)
        revs = _split(yf.revenue, w)

        # Costs do not flex with revenue one-for-one. Cost of sales largely does;
        # overhead largely does not, so the margin falls faster than the revenue in a
        # weak quarter and that is the operating leverage the player should see.
        wq = [r / yf.revenue if yf.revenue else 0.25 for r in revs]
        cogs_w = tuple(0.93 * x + 0.07 * 0.25 for x in wq)
        sga_w = tuple(0.58 * x + 0.42 * 0.25 for x in wq)
        cogs = _split(yf.cogs, _norm(cogs_w))
        sga = _split(yf.sga, _norm(sga_w))
        da = _split(yf.da, (0.25, 0.25, 0.25, 0.25))
        interest = _split(yf.interest, (0.249, 0.250, 0.250, 0.251))
        capex = _split(yf.capex, _norm(tuple(0.5 * x + 0.5 * 0.25 for x in wq)))
        dnwc = _split(yf.delta_nwc, (0.34, 0.26, 0.22, 0.18))

        # Add-backs are not spread evenly either. The legitimate ones land in the quarter
        # the event happened; the flattering ones grow as results get worse, because that
        # is when the incentive to add things back is strongest.
        ab_by_q: list[list[tuple[str, float, float]]] = [[], [], [], []]
        for name, amt, legit in yf.addbacks:
            if legit >= 0.7:                       # a real, dated event: one quarter
                hit = rng.randrange(4)
                ab_by_q[hit].append((name, round(amt, 1), legit))
            elif legit >= 0.4:                     # spread, slightly back-weighted
                for qi, part in enumerate(_split(amt, (0.20, 0.24, 0.27, 0.29))):
                    ab_by_q[qi].append((name, round(part, 1), legit))
            else:                                  # grows as the year deteriorates
                for qi, part in enumerate(_split(amt, (0.13, 0.20, 0.29, 0.38))):
                    ab_by_q[qi].append((name, round(part, 1), legit))

        prev_bs = s.years[-3] if idx == 0 and len(s.years) >= 3 else (
            prior_year if idx == 1 else s.years[0])
        for q in range(1, 5):
            f = q / 4
            # Working capital moves through the year and lands on the reported balance.
            seas = (1.06, 1.04, 1.10, 1.0)[q - 1]
            rec = _between(prev_bs.receivables, yf.receivables, f) * (seas if q < 4 else 1)
            inv = _between(prev_bs.inventory, yf.inventory, f) * (seas if q < 4 else 1)
            pay = _between(prev_bs.payables, yf.payables, f)
            csh = _between(prev_bs.cash, yf.cash, f) * ((0.92, 0.88, 0.85, 1.0)[q - 1])
            out.append(Quarter(
                label=f"Q{q} FY{year_end % 100:02d}",
                period_end=_end_label(fye, year_end, q),
                fy=idx - 1, q=q, filed=(q != 4),
                revenue=revs[q-1], cogs=cogs[q-1], sga=sga[q-1], da=da[q-1],
                interest=interest[q-1],
                ebitda=revs[q-1] - cogs[q-1] - sga[q-1],
                addbacks=ab_by_q[q-1], capex=capex[q-1], delta_nwc=dnwc[q-1],
                cash=round(csh, 1), receivables=round(rec, 1),
                inventory=round(inv, 1), payables=round(pay, 1)))
    return out


def _norm(w: tuple[float, ...]) -> tuple[float, ...]:
    t = sum(w)
    return tuple(x / t for x in w)


def _between(a: float, b: float, f: float) -> float:
    return a + (b - a) * f


# --------------------------------------------------------------------------- run-rate
@dataclass
class RunRate:
    """What the latest quarters say about forward earnings power.

    Deliberately *not* "annualise the last quarter times four". Most of these businesses
    are seasonal, and annualising a retailer's Christmas quarter or a chemical plant's
    turnaround quarter produces a number that is wrong by a third in either direction.
    The defensible read is the year-on-year one: the same quarter against the same
    quarter a year earlier, and the second half against the second half. If the rate of
    change in the most recent half persists, that is the run-rate — and that is the
    number to put against the debt, rather than the full-year figure management leads on.
    """
    q4_ebitda: float
    q4_adjusted: float
    q4_ebitda_ly: float         # the same quarter a year earlier
    q4_adjusted_ly: float
    q4_yoy: float               # % change in reported EBITDA, like for like
    h2_ebitda: float
    h2_ebitda_ly: float
    h2_yoy: float
    fy_ebitda: float
    fy_adjusted: float
    implied_run_rate: float     # full-year adjusted carried forward at the H2 rate of change
    gap_pct: float              # how far that sits below the headline full-year number
    margin_now: float           # latest quarter EBITDA margin
    margin_ly: float


def run_rate(s: Situation, qs: list[Quarter] | None = None) -> RunRate:
    qs = qs or quarters(s)
    cur = [q for q in qs if q.fy == 0]
    pri = [q for q in qs if q.fy == -1]
    q4, q4l = cur[-1], pri[-1]
    h2 = sum(q.ebitda for q in cur[2:])
    h2l = sum(q.ebitda for q in pri[2:])
    fy = s.years[-1]
    h2_yoy = (h2 / h2l - 1) if h2l else 0.0
    implied = fy.adjusted_ebitda * (1 + h2_yoy)
    return RunRate(
        q4_ebitda=q4.ebitda, q4_adjusted=q4.adjusted_ebitda,
        q4_ebitda_ly=q4l.ebitda, q4_adjusted_ly=q4l.adjusted_ebitda,
        q4_yoy=(q4.ebitda / q4l.ebitda - 1) * 100 if q4l.ebitda else 0.0,
        h2_ebitda=h2, h2_ebitda_ly=h2l, h2_yoy=h2_yoy * 100,
        fy_ebitda=fy.ebitda, fy_adjusted=fy.adjusted_ebitda,
        implied_run_rate=round(implied, 1),
        gap_pct=(implied / fy.adjusted_ebitda - 1) * 100 if fy.adjusted_ebitda else 0.0,
        margin_now=q4.margin * 100, margin_ly=q4l.margin * 100)


# --------------------------------------------------------------------------- segments
@dataclass
class Segment:
    name: str
    revenue: float
    ebitda: float               # segment EBITDA, before unallocated corporate costs
    capex: float
    multiple: float             # what this kind of business trades at
    note: str = ""

    @property
    def margin(self) -> float:
        return self.ebitda / self.revenue if self.revenue else 0.0

    @property
    def value(self) -> float:
        return self.ebitda * self.multiple


# Segment shapes by sector: (name, share of revenue, margin relative to the group,
# multiple, one line on what it is). The point of the spread in multiples is that a
# blended multiple on consolidated EBITDA can be materially wrong.
SEGMENT_SHAPES = {
    "Specialty retail": [
        ("Retail stores", 0.74, 0.78, 4.5, "the estate: leases, inventory and footfall"),
        ("Direct and digital", 0.26, 1.62, 8.0, "grows, carries the margin, could be sold alone"),
    ],
    "Healthcare services": [
        ("Clinics", 0.58, 0.82, 7.0, "labour cost and payer mix decide this one"),
        ("Diagnostics", 0.27, 1.45, 10.5, "equipment-heavy, contracted, scarce"),
        ("Home health", 0.15, 1.10, 8.5, "fastest growing, smallest, most regulated"),
    ],
    "Commodity chemicals": [
        ("Base chemicals", 0.66, 0.70, 4.5, "price takers at the bottom of the cycle"),
        ("Specialty intermediates", 0.34, 1.70, 8.5, "formulated, contracted, far less cyclical"),
    ],
    "Oil and gas production": [
        ("Upstream", 0.72, 1.12, 3.8, "PDP reserves are the collateral that matters"),
        ("Midstream and gathering", 0.28, 0.72, 7.5, "fee-based, contracted, sits in a different box"),
    ],
    "Enterprise software": [
        ("Subscription", 0.68, 1.38, 11.0, "recurring, renews, the whole valuation case"),
        ("Services and licence", 0.32, 0.30, 4.0, "low margin, lumpy, flatters bookings"),
    ],
    "Building products": [
        ("New construction", 0.61, 0.86, 5.5, "moves with housing starts"),
        ("Repair and remodel", 0.39, 1.25, 8.0, "steadier, better margin, holds in a downturn"),
    ],
    "Transport and logistics": [
        ("Asset-based trucking", 0.64, 0.72, 4.5, "tractors, trailers and drivers"),
        ("Brokerage", 0.36, 1.52, 9.0, "asset-light, no collateral, high multiple"),
    ],
    "Media": [
        ("Linear", 0.63, 1.22, 3.5, "declining, cash generative, cheap for a reason"),
        ("Streaming and digital", 0.37, 0.62, 9.5, "loses money, holds the growth story"),
    ],
    "Consumer products": [
        ("Branded", 0.70, 1.22, 8.0, "the brand is most of the enterprise value"),
        ("Private label", 0.30, 0.49, 4.5, "volume, thin margin, customer concentration"),
    ],
    "Business services": [
        ("Contracted services", 0.72, 1.10, 7.5, "multi-year, sticky, visible"),
        ("Project work", 0.28, 0.74, 4.5, "discretionary, first thing clients cut"),
    ],
    "Restaurants": [
        ("Company-operated", 0.78, 0.68, 5.0, "occupancy and labour sit here"),
        ("Franchise royalties", 0.22, 2.10, 12.0, "pure margin, and the reason the whole thing is worth something"),
    ],
    "Industrial manufacturing": [
        ("Original equipment", 0.66, 0.74, 5.5, "cyclical, working-capital hungry"),
        ("Aftermarket parts", 0.34, 1.55, 9.5, "the annuity inside the industrial"),
    ],
}
# The generator names three sectors differently from the shapes above, and without these
# they fell through to the default "Core operations / Adjacent" note.
SEGMENT_SHAPES["Trucking and logistics"] = SEGMENT_SHAPES["Transport and logistics"]
SEGMENT_SHAPES["Consumer packaged goods"] = SEGMENT_SHAPES["Consumer products"]
SEGMENT_SHAPES["Leisure and lodging"] = [
    ("Owned hotels", 0.71, 0.84, 7.0, "property-heavy, occupancy times rate, and the collateral"),
    ("Management and franchise fees", 0.29, 1.40, 11.0, "asset-light fee income, worth a higher multiple"),
]

# The authored cases describe their own segments in the business write-up, and the 10-K's
# note has to say the same thing. Keyed by company name, which no generated name shares.
CASE_SEGMENTS = {
    "Calderon Stores": [
        ("Retail stores", 0.81, 0.78, 4.5, "412 leased stores: inventory, rent and footfall"),
        ("Direct and digital", 0.19, 1.62, 8.0, "the website, growing, could be sold alone"),
    ],
    "Pinewell Health Partners": [
        ("Hospital staffing", 0.77, 0.28, 5.5, "contract revenue, no assets, thin after the payer reset"),
        ("Ambulatory surgery centres", 0.23, 3.27, 11.0, "61 owned centres, high margin, growing"),
    ],
    "Halcyon Software Group": [
        ("Subscription", 0.86, 1.12, 11.0, "recurring, renews, the whole valuation case"),
        ("Services and licence", 0.14, 0.30, 4.0, "implementation work, low margin, lumpy"),
    ],
    "Meridian Freight Systems": [
        ("LTL network", 0.88, 0.92, 5.0, "terminals, tractors, drivers and the freight"),
        ("Logistics and brokerage", 0.12, 1.55, 8.0, "asset-light, separable, a buyer could lift it out"),
    ],
}

DEFAULT_SHAPE = [
    ("Core operations", 0.72, 0.92, 5.5, "the main business"),
    ("Adjacent", 0.28, 1.25, 8.0, "higher margin, separable"),
]


def segments(s: Situation) -> tuple[list[Segment], float]:
    """Reportable segments and the unallocated corporate cost, for the latest period.

    Returns (segments, corporate_cost). Segment EBITDA less the corporate cost equals
    consolidated reported EBITDA exactly, which is how a segment note actually ties.
    """
    rng = random.Random(f"seg::{s.id}")
    shape = CASE_SEGMENTS.get(s.name) or SEGMENT_SHAPES.get(s.sector, DEFAULT_SHAPE)
    y = s.years[-1]

    # Corporate costs that no segment carries: 2.0% to 3.2% of revenue is the usual band.
    corporate = y.revenue * (0.020 + rng.random() * 0.012)
    pool = y.ebitda + corporate                 # what the segments must sum to

    shares = [sh for _, sh, _, _, _ in shape]
    revs = _split(y.revenue, tuple(shares))
    rel = [r * m for (_, _, m, _, _), r in zip(shape, shares)]
    weights = _norm(tuple(rel))
    ebitdas = _split(pool, weights)
    capexes = _split(y.capex, tuple(shares))

    segs = []
    for (name, _, _, mult, note), rev, eb, cx in zip(shape, revs, ebitdas, capexes):
        jitter = 0.92 + rng.random() * 0.16
        segs.append(Segment(name=name, revenue=round(rev, 1), ebitda=round(eb, 1),
                            capex=round(cx, 1), multiple=round(mult * jitter, 1), note=note))
    return segs, round(corporate, 1)


@dataclass
class SOTP:
    segments: list[Segment]
    corporate: float
    corporate_multiple: float
    gross_value: float          # sum of the parts before corporate drag
    corporate_drag: float
    enterprise_value: float
    blended_multiple: float     # the EV implied divided by consolidated EBITDA
    consolidated_ebitda: float


def sum_of_the_parts(s: Situation, ebitda: float | None = None) -> SOTP:
    """Value each segment on its own multiple, then take off the corporate cost.

    The corporate line has to be capitalised at something. Using the weighted average
    segment multiple is the convention and it is also the honest one: those costs do not
    disappear in a sale, somebody carries them.
    """
    segs, corp = segments(s)
    # The segments are reported off the reported year. If the player runs this at a
    # different EBITDA — their own honest number, or a normalised mid-cycle figure —
    # the segments have to move with it, or the answer is a sum of parts that do not
    # belong to the whole being valued. On a cyclical at a trough this is the whole
    # argument: the same multiples on a normalised number give a different company.
    cons_reported = s.years[-1].adjusted_ebitda
    if ebitda is not None and cons_reported:
        scale = (ebitda + corp) / (s.years[-1].ebitda + corp)
        segs = [Segment(x.name, x.revenue, round(x.ebitda * scale, 1), x.capex,
                        x.multiple, x.note) for x in segs]
    gross = sum(x.value for x in segs)
    wavg = (sum(x.value for x in segs) / sum(x.ebitda for x in segs)) if segs else 6.0
    drag = corp * wavg
    ev = gross - drag
    cons = ebitda if ebitda is not None else s.years[-1].adjusted_ebitda
    if ebitda is None:        # headline view: management's own adjusted number
        scale = (cons + corp) / (s.years[-1].ebitda + corp)
        segs = [Segment(x.name, x.revenue, round(x.ebitda * scale, 1), x.capex,
                        x.multiple, x.note) for x in segs]
        gross = sum(x.value for x in segs)
        drag = corp * ((gross / sum(x.ebitda for x in segs)) if segs else 6.0)
        ev = gross - drag
    return SOTP(segments=segs, corporate=corp, corporate_multiple=round(wavg, 2),
                gross_value=round(gross, 1), corporate_drag=round(drag, 1),
                enterprise_value=round(ev, 1),
                blended_multiple=round(ev / cons, 2) if cons else 0.0,
                consolidated_ebitda=cons)


# --------------------------------------------------------------------------- working capital
@dataclass
class WorkingCapital:
    label: str
    dso: float                  # days sales outstanding
    dio: float                  # days inventory outstanding
    dpo: float                  # days payable outstanding
    ccc: float                  # cash conversion cycle


def working_capital(s: Situation, qs: list[Quarter] | None = None) -> list[WorkingCapital]:
    """Days by quarter. A receivable stretching while revenue falls is the tell."""
    qs = qs or quarters(s)
    out = []
    for q in qs:
        dso = q.receivables / q.revenue * 91.25 if q.revenue else 0.0
        dio = q.inventory / q.cogs * 91.25 if q.cogs else 0.0
        dpo = q.payables / q.cogs * 91.25 if q.cogs else 0.0
        out.append(WorkingCapital(q.label, round(dso, 1), round(dio, 1), round(dpo, 1),
                                  round(dso + dio - dpo, 1)))
    return out


# --------------------------------------------------------------------------- comparables
# A comp set arrives as five finished multiples. That is a fact to accept, and accepting
# facts is not the exercise — so each one is given the pieces it would have been built
# from, back-solved so the arithmetic closes on the multiple that is already there.
# Nothing revalues; the same number is simply now derivable rather than asserted.
#
# The shape of the set is deliberate and matches the notes the cases already carry:
#
#   1  the leader        bigger, better margin, and **net cash** — the one comp where
#                        EV = market cap + net debt catches people out, and the one the
#                        note tells you is not a fair comparison
#   2  the close peer    similar size, similar margin, ordinary leverage
#   3  the weaker peer   smaller, thinner margin, more levered
#   4  precedent, strategic   a control premium
#   5  precedent, distressed  a forced seller
# The shape is keyed to where a comp sits in the set **by multiple**, not to its position
# in the list. The first version used position and got two of the six authored cases
# wrong — on Pinewell and Northwind the first comp is not the richest one, so the
# net-cash treatment landed on a levered peer and the note contradicted the balance
# sheet. Rank is also the more honest rule: a company trading at the top of its sector's
# range generally has the balance sheet to go with it, and the one at the bottom is
# levered, which is most of why it is at the bottom.
#
#   rank 0 (richest)  bigger, better margin, **net cash** — the comp whose EV is below
#                     its market capitalisation, and the one that catches people out
#   ...
#   rank n (cheapest) smaller, thinner margin, most levered
COMP_SHAPE = [
    # (ebitda vs subject, leverage x, margin vs subject, growth)
    (2.40, -0.55, 1.45, 0.045),
    (1.35, 3.10, 1.12, 0.026),
    (1.05, 3.90, 1.02, 0.012),
    (0.80, 4.60, 0.84, -0.018),
    (0.62, 5.40, 0.78, -0.055),
]


def with_components(s: Situation) -> list:
    """The case's comps, each carrying the figures its multiple is built from.

    Pure: it returns new `Comp` objects and never touches the case. Callers that only
    want the multiple can go on reading `ev_ebitda` as before.
    """
    from dataclasses import replace

    y = s.years[-1]
    base_e = max(y.adjusted_ebitda, 1.0)
    base_margin = (y.ebitda / y.revenue) if y.revenue else 0.12
    priced = [i for i, c in enumerate(s.comps) if c.ev_ebitda > 0]
    order = sorted(priced, key=lambda i: -s.comps[i].ev_ebitda)
    rank_of = {idx: r for r, idx in enumerate(order)}

    out = []
    for i, cp in enumerate(s.comps):
        if cp.ev_ebitda <= 0:
            # Some transactions are priced on something that is not an EBITDA multiple
            # at all — per door, on PV-10, against appraised value. The cases say so
            # deliberately and the right thing is to carry no components rather than
            # invent them: not every precedent gives you a multiple, and noticing that
            # is part of reading a comp set.
            out.append(cp)
            continue
        r = rank_of[i]
        scale, lev, mfac, growth = COMP_SHAPE[min(r, len(COMP_SHAPE) - 1)]
        ebitda = round(base_e * scale, 1)
        ev = cp.ev_ebitda * ebitda                 # the multiple is the input, not output
        # Cap the debt so the equity stub stays positive. A cheap comp with the shape's
        # full leverage can have net debt above its whole enterprise value, which would
        # print a negative market capitalisation — a number that cannot exist and would
        # make the arithmetic look broken rather than hard.
        net_debt = round(min(lev * ebitda, 0.85 * ev), 1)
        market_cap = round(ev - net_debt, 1)
        margin = max(0.02, min(0.60, base_margin * mfac))
        out.append(replace(cp, ebitda=ebitda, net_debt=net_debt, market_cap=market_cap,
                           revenue=round(ebitda / margin, 1), growth=growth))
    return out
