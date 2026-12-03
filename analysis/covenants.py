"""Covenant compliance: the schedule a credit analyst actually builds.

Three facts drive everything here, and all three are routinely left out of teaching
material because each one is awkward.

**One. The EBITDA that matters is the one the credit agreement defines, and it is not
the GAAP number and not the honest number.** It is a third figure, built by taking the
reported number and adding back whatever the definition permits. Since roughly 2017 that
definition has usually permitted "run-rate cost savings, operating improvements and
synergies" that have not happened yet — subject to a cap, commonly 25% of the resulting
EBITDA. Note *resulting*: the cap is applied to the number it is helping to produce, so
the definition is circular and has to be solved rather than added up. Analysts solve it
every day and most courses never mention it.

**Two. The covenant level moves.** Step-downs tighten the test over the life of the
facility, so headroom erodes even in a business that is merely flat. A schedule that
tests every period against today's level will tell you there is no problem until the
quarter there suddenly is one.

**Three. Most of the market is covenant-lite, which does not mean there is nothing to
test.** The term loans have no maintenance covenant, but the revolver almost always has
one that springs when availability falls through a threshold — which is precisely when a
company is in trouble and least able to pass it. And the incurrence tests never go away:
they decide how much more debt can be put in front of you, which is the question the
whole liability management chapter turns on.

So the schedule here reports, for each test date: credit agreement EBITDA with its
components shown, the metric, the level in force that quarter, the headroom, and the one
number a creditor actually quotes — how far EBITDA can fall before the test fails.
"""
from __future__ import annotations

import re
from dataclasses import dataclass, field

from situations.model import Situation
from situations.reporting import Quarter, quarters

# The market-standard cap on unrealised cost savings and synergies, as a share of the
# credit agreement EBITDA they form part of. 25% is the modal term; aggressive documents
# go uncapped, which is itself a finding.
SYNERGY_CAP = 0.25
# Add-backs at or above this legitimacy are treated as documented one-time items and
# permitted in full. Below it they are run-rate savings and fall inside the cap.
ONE_TIME_FLOOR = 0.50


# --------------------------------------------------------------------------- EBITDA
@dataclass
class CAEbitda:
    """Credit agreement EBITDA, with every step shown so it can be checked."""
    reported: float
    one_time: float             # permitted in full
    run_rate_claimed: float     # claimed by management
    run_rate_allowed: float     # after the cap
    capped: bool
    cap_pct: float
    value: float

    @property
    def disallowed(self) -> float:
        return self.run_rate_claimed - self.run_rate_allowed


def cap_for(docs) -> float:
    """The cap this agreement puts on unrealised savings.

    It is not a market constant. A document that already gives away subordination and
    carries a trapdoor was not negotiated by anyone defending the lenders, and its EBITDA
    definition is loose to match; a document with blockers in it was. Reading the number
    out of the definition rather than assuming 25% is the habit worth building.
    """
    loose = (not docs.subordination_sacred) and docs.trapdoor
    if loose:
        return 0.35
    return 0.20 if docs.blockers else 0.25


def credit_agreement_ebitda(reported: float, addbacks: list[tuple[str, float, float]],
                            cap_pct: float = SYNERGY_CAP) -> CAEbitda:
    """Solve the circular definition.

    Uncapped, the answer is reported + one-time + run-rate. The cap binds when the
    run-rate piece exceeds `cap_pct` of the total, and because the total includes that
    piece the binding case solves to base / (1 - cap_pct), where base is everything the
    cap does not touch.
    """
    one_time = sum(a for _, a, legit in addbacks if legit >= ONE_TIME_FLOOR)
    run_rate = sum(a for _, a, legit in addbacks if legit < ONE_TIME_FLOOR)
    base = reported + one_time
    uncapped = base + run_rate
    if cap_pct <= 0 or cap_pct >= 1:
        return CAEbitda(reported, one_time, run_rate, run_rate, False, cap_pct, uncapped)
    if run_rate <= cap_pct * uncapped:
        return CAEbitda(reported, one_time, run_rate, run_rate, False, cap_pct, uncapped)
    value = base / (1 - cap_pct)
    return CAEbitda(reported, one_time, run_rate, round(value - base, 1), True, cap_pct,
                    round(value, 1))


# --------------------------------------------------------------------------- definitions
@dataclass
class Covenant:
    key: str
    name: str
    kind: str                   # "maintenance" | "springing" | "incurrence"
    metric: str                 # "total_net_leverage" | "first_lien_net_leverage" | "fccr"
    direction: str              # "max" | "min"
    opening: float              # the level at the earliest test date shown
    step: float                 # how much it tightens each year
    tested_when: str = ""       # the condition, for a springing or incurrence test
    cures: int = 0              # equity cures remaining under the agreement
    cure_cap_pct: float = 0.0   # each cure capped at this share of EBITDA
    note: str = ""

    def level_at(self, i: int, n: int) -> float:
        """The level in force at test date `i` of `n`, oldest first.

        Step-downs run forward in time, so the earliest date shown carries the loosest
        level. Quoting one level for every period is the most common way to build this
        schedule wrong.
        """
        years_from_start = i / 4.0
        if self.direction == "max":
            return round(self.opening - self.step * years_from_start, 2)
        return round(self.opening + self.step * years_from_start, 2)


_LEVEL = re.compile(r"(\d+\.?\d*)\s*x")


def _stated_level(text: str | None) -> float | None:
    if not text:
        return None
    m = _LEVEL.search(text)
    return float(m.group(1)) if m else None


def covenants(s: Situation) -> list[Covenant]:
    """What this credit agreement actually tests, derived from its own terms."""
    d = s.docs
    out: list[Covenant] = []
    stated = _stated_level(d.maintenance_covenant)
    text = (d.maintenance_covenant or "").lower()

    if stated and ("current ratio" in text or "borrowing base" in text):
        out.append(Covenant(
            key="maint", name="Current ratio", kind="maintenance",
            metric="current_ratio", direction="min",
            opening=round(stated * 0.94, 2), step=-0.02,
            note="A reserve-based facility tests liquidity, not leverage. The borrowing "
                 "base is redetermined semi-annually against reserves, and a cut to the "
                 "base is a repayment demand whether or not the ratio is met."))
    elif stated and "spring" not in text and "no longer operative" not in text:
        first_lien = "first lien" in text
        out.append(Covenant(
            key="maint", name=d.maintenance_covenant.split(",")[0],
            kind="maintenance",
            metric="first_lien_net_leverage" if first_lien else "total_net_leverage",
            direction="max",
            # The level shown at the oldest test date is looser by one year of step-downs.
            opening=round(stated + 0.25, 2), step=0.25,
            cures=2, cure_cap_pct=0.20,
            note="Tested quarterly on a trailing twelve month basis. Equity cures are "
                 "limited in number and each is capped; a cure increases EBITDA for the "
                 "covenant only, never for the business."))
    elif stated and "spring" in text:
        out.append(Covenant(
            key="spring", name="Springing first lien net leverage", kind="springing",
            metric="first_lien_net_leverage", direction="max",
            opening=round(stated + 0.25, 2), step=0.25,
            tested_when=d.maintenance_covenant,
            cures=2, cure_cap_pct=0.20,
            note="Only tested when the condition is met. That condition is met when "
                 "liquidity is already tight, which is the point at which the test is "
                 "hardest to pass."))
    elif "no longer operative" in text:
        out.append(Covenant(
            key="default", name="Covenants not operative", kind="maintenance",
            metric="total_net_leverage", direction="max", opening=0.0, step=0.0,
            note="The company is in default or in a proceeding; the financial covenants "
                 "have been superseded by the forbearance, the DIP or the plan."))
    else:
        # Covenant-lite: no maintenance test on the term debt. The revolver still has a
        # springing one, and it is the test that matters in practice.
        out.append(Covenant(
            key="spring", name="Springing first lien net leverage (revolver)",
            kind="springing", metric="first_lien_net_leverage", direction="max",
            opening=round(_implied_spring_level(s) + 0.25, 2), step=0.25,
            tested_when="Tested only when revolver availability is below the greater of "
                        "10% of the commitment and $12.5 million",
            cures=2, cure_cap_pct=0.20,
            note="The term loans are covenant-lite. This is the only financial "
                 "maintenance test in the structure and it does not apply until the "
                 "company draws the line down."))

    # The incurrence test applies to everybody, and it is the one that decides how much
    # more debt can be put in front of the paper you own.
    out.append(Covenant(
        key="incur", name="Ratio debt incurrence test", kind="incurrence",
        metric="total_net_leverage", direction="max",
        opening=round(_incurrence_level(s), 2), step=0.0,
        tested_when="Pro forma for the incurrence. Additional ratio debt may be incurred "
                    "if the test is met; capacity under the fixed baskets is available "
                    "whether or not it is.",
        note="Failing the ratio test does not stop the incurrence. It only limits it to "
             "the fixed baskets, which on a modern document are large enough to matter."))
    return out


def _implied_spring_level(s: Situation) -> float:
    """A springing level set the way one is set: with a cushion over opening leverage."""
    lev = s.leverage_through(3)
    return max(3.5, round(lev * 1.35, 2))


def _incurrence_level(s: Situation) -> float:
    lev = s.leverage()
    return max(3.0, round(min(lev * 0.95, lev - 0.25), 2))


# --------------------------------------------------------------------------- schedule
@dataclass
class TestRow:
    period: str
    ltm_reported: float
    ca: CAEbitda
    net_debt: float
    metric_value: float
    level: float
    headroom_pct: float         # how far inside the level, as a share of the level
    cushion_ebitda: float       # how far EBITDA can fall before the test fails, $M
    cushion_pct: float
    status: str                 # "pass" | "tight" | "fail" | "not tested"


@dataclass
class Schedule:
    covenant: Covenant
    rows: list[TestRow]
    breach_period: str | None
    note: str = ""


def _ltm_windows(qs: list[Quarter]) -> list[tuple[str, list[Quarter]]]:
    """Every trailing-twelve-month window the eight quarters support, oldest first."""
    out = []
    for end in range(3, len(qs)):
        window = qs[end - 3:end + 1]
        out.append((qs[end].label, window))
    return out


def _metric(s: Situation, cov: Covenant, ebitda: float, cash: float) -> tuple[float, float]:
    if cov.metric == "current_ratio":
        return 0.0, 0.0        # measured per period in `schedule`, from the balance sheet
    if cov.metric == "first_lien_net_leverage":
        debt = sum(t.amount for t in s.tranches if t.rank <= 3)
    else:
        debt = s.total_debt
    net = debt - cash
    return (net / ebitda if ebitda > 0 else 99.0), net


def schedule(s: Situation, cov: Covenant, qs: list[Quarter] | None = None) -> Schedule:
    """The compliance schedule for one covenant, on a trailing twelve month basis."""
    qs = qs or quarters(s)
    windows = _ltm_windows(qs)
    rows: list[TestRow] = []
    breach = None

    for i, (label, window) in enumerate(windows):
        reported = sum(q.ebitda for q in window)
        merged: dict[str, list[float]] = {}
        for q in window:
            for name, amt, legit in q.addbacks:
                if name in merged:
                    merged[name][0] += amt
                else:
                    merged[name] = [amt, legit]
        ab = [(k, round(v[0], 1), v[1]) for k, v in merged.items()]
        ca = credit_agreement_ebitda(reported, ab, cap_for(s.docs))
        cash = window[-1].cash
        q = window[-1]
        if cov.metric == "current_ratio":
            current_debt = sum(t.amount for t in s.tranches if t.months_to_maturity <= 12)
            cur_assets = q.cash + q.receivables + q.inventory
            cur_liabs = q.payables + current_debt
            value = cur_assets / cur_liabs if cur_liabs else 99.0
            net = round(cur_liabs, 1)
        else:
            value, net = _metric(s, cov, ca.value, cash)
        level = cov.level_at(i, len(windows))

        if cov.key == "default" or level <= 0:
            rows.append(TestRow(label, round(reported, 1), ca, round(net, 1),
                                round(value, 2), 0.0, 0.0, 0.0, 0.0, "not tested"))
            continue

        headroom = headroom_of(cov, value, level)
        if cov.metric == "current_ratio":
            # What a creditor quotes here is the current assets that can be lost.
            cushion = round((value - level) * net, 1)
        else:
            # The EBITDA that makes the test exactly: net debt divided by the level.
            cushion = ca.value - (net / level if level else 0.0)

        if cov.kind == "incurrence":
            # Failing a ratio test is not a default. It closes the ratio pipe and leaves
            # the fixed baskets, which on a modern document are the dangerous ones anyway.
            status = ("baskets only" if headroom < 0
                      else "tight" if headroom < 0.10 else "capacity")
        else:
            status = maintenance_status(headroom)
            if status == "fail":
                breach = breach or label

        rows.append(TestRow(
            label, round(reported, 1), ca, round(net, 1), round(value, 2), level,
            round(headroom * 100, 1), round(cushion, 1),
            round(cushion / ca.value * 100, 1) if ca.value else 0.0, status))

    note = ""
    if cov.kind == "springing":
        avail = max(0.0, s.abl_commitment - s.abl_drawn)
        trigger = max(0.10 * s.abl_commitment, 12.5)
        note = (f"Availability is ${avail:,.1f}M against a trigger of ${trigger:,.1f}M, so "
                f"the test is {'LIVE' if avail < trigger else 'not currently tested'}. "
                f"The schedule shows what it would read if it were.")
    return Schedule(covenant=cov, rows=rows, breach_period=breach, note=note)


def headroom_of(cov: Covenant, value: float, level: float) -> float:
    """The room left on a test, as a share of the level; negative is a failure."""
    if not level:
        return 0.0
    if cov.direction == "max" and cov.metric != "current_ratio":
        return (level - value) / level
    return (value - level) / level


def maintenance_status(headroom: float) -> str:
    """A maintenance test's verdict: under ten per cent of room is tight."""
    return "fail" if headroom < 0 else "tight" if headroom < 0.10 else "pass"


def projected_breach(s: Situation, cov: Covenant, ebitda_growth: float,
                     quarters_out: int = 8) -> tuple[int | None, list[tuple[str, float, float]]]:
    """Carry the last test forward at a rate of change and find the first failure.

    Returns (quarters until breach or None, [(label, metric, level)]).
    """
    sched = schedule(s, cov)
    if not sched.rows or cov.key == "default":
        return None, []
    last = sched.rows[-1]
    n_hist = len(sched.rows)
    ebitda = last.ca.value
    out = []
    first = None
    for k in range(1, quarters_out + 1):
        ebitda = ebitda * (1 + ebitda_growth) ** 0.25
        value, _net = _metric(s, cov, ebitda, 0.0)
        # Cash is held flat: a company in this position is not building cash, and
        # assuming it does is the optimistic error.
        value = (last.net_debt) / ebitda if ebitda > 0 else 99.0
        level = cov.level_at(n_hist - 1 + k, n_hist + quarters_out)
        out.append((f"+{k}Q", round(value, 2), level))
        if first is None and cov.direction == "max" and value > level:
            first = k
        if first is None and cov.direction == "min" and value < level:
            first = k
    return first, out


def summary(s: Situation) -> list[Schedule]:
    return [schedule(s, c) for c in covenants(s)]
