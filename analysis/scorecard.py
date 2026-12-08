"""Performance evaluation.

Two things are scored, and they are kept apart on purpose:

  Returns  — what the book made. Noisy. One good call can carry a bad process.
  Process  — did you do the work? Did you find the fulcrum? Were you calibrated?

A real credit desk judges an analyst on the second over a career and the first
over a quarter. The scorecard reports both and grades on a blend.
"""
from __future__ import annotations

from dataclasses import dataclass, field

from analysis.portfolio import START_NAV, Book
from analysis.steps import STEPS
from situations.library import get_case


@dataclass
class CaseWork:
    """What the player did on one case."""
    case_id: str
    steps_done: set[str] = field(default_factory=set)
    notes: dict[str, str] = field(default_factory=dict)
    fulcrum_call: str | None = None          # tranche id they named as fulcrum
    ebitda_call: float | None = None         # their defensible EBITDA
    ev_low: float | None = None
    ev_high: float | None = None
    lme_calls: set[str] = field(default_factory=set)   # structures they said were available
    recommendation: str | None = None        # "long" | "short" | "pass"
    conviction: int = 3                      # 1..5
    hints_used: int = 0


def fulcrum_truth(case_id: str) -> str:
    return get_case(case_id).hidden.fulcrum_id


def lme_truth(case_id: str) -> set[str]:
    from credit.lme import available_structures
    s = get_case(case_id)
    return {x.key for x in available_structures(s.docs) if x.available}


def ebitda_band(case) -> tuple[float, float]:
    """The range of EBITDA a careful analyst could defend: the house number plus or minus 12%.
    Takes an id or the situation itself: a grader holding the situation needs no registry,
    so a generated name grades headlessly as it does in the game."""
    s = get_case(case) if isinstance(case, str) else case
    h = s.ltm.honest_ebitda
    return h * 0.88, h * 1.12


@dataclass
class CaseScore:
    case_id: str
    name: str
    pnl: float
    ret_on_risk: float
    steps_pct: float
    fulcrum_ok: bool | None
    ebitda_ok: bool | None
    lme_f1: float | None
    direction_ok: bool | None
    hints_used: int
    points: int


def score_case(book: Book, work: CaseWork) -> CaseScore:
    s = get_case(work.case_id)
    rec = book.closed.get(work.case_id)
    pnl = rec["pnl"] if rec else 0.0
    risk = max(1.0, sum(abs(f.cash) for f in book.fills if f.case_id == work.case_id))
    ret = pnl / risk if risk else 0.0

    steps_pct = len(work.steps_done) / len(STEPS)

    truth = fulcrum_truth(work.case_id)
    fulcrum_ok = None
    if work.fulcrum_call is not None:
        fulcrum_ok = (work.fulcrum_call == truth) if truth else (work.fulcrum_call == "NONE")

    ebitda_ok = None
    if work.ebitda_call is not None:
        lo, hi = ebitda_band(work.case_id)
        ebitda_ok = lo <= work.ebitda_call <= hi

    lme_f1 = None
    if work.steps_done and "s6" in work.steps_done:
        t = lme_truth(work.case_id)
        c = work.lme_calls
        if t or c:
            tp = len(t & c)
            prec = tp / len(c) if c else 0.0
            rec_ = tp / len(t) if t else 0.0
            lme_f1 = 0.0 if (prec + rec_) == 0 else 2 * prec * rec_ / (prec + rec_)
        else:
            lme_f1 = 1.0

    direction_ok = None
    if work.recommendation in ("long", "short", "pass"):
        made_money = pnl > 0
        if work.recommendation == "pass":
            direction_ok = rec is None or abs(pnl) < 1.0
        else:
            direction_ok = made_money

    pts = 0
    pts += int(28 * max(0.0, min(1.0, (ret + 0.25) / 0.75)))      # returns, capped
    pts += int(22 * steps_pct)                                     # process
    pts += 16 if fulcrum_ok else 0
    pts += 12 if ebitda_ok else 0
    pts += int(12 * lme_f1) if lme_f1 is not None else 0
    pts += 10 if direction_ok else 0
    pts -= min(8, 2 * work.hints_used)
    pts = max(0, min(100, pts))

    return CaseScore(work.case_id, s.name, pnl, ret, steps_pct, fulcrum_ok, ebitda_ok, lme_f1,
                     direction_ok, work.hints_used, pts)


@dataclass
class Overall:
    nav: float
    total_return: float
    cases_closed: int
    win_rate: float
    avg_points: float
    grade: str
    process: float
    returns: float
    strengths: list[str]
    weaknesses: list[str]


def overall(book: Book, works: dict[str, CaseWork]) -> Overall:
    scores = [score_case(book, w) for w in works.values() if w.case_id in book.closed]
    nav = book.nav()
    tot = nav / START_NAV - 1
    n = len(scores)
    wins = sum(1 for s in scores if s.pnl > 0)
    avg = sum(s.points for s in scores) / n if n else 0.0
    proc = sum(s.steps_pct for s in scores) / n if n else 0.0
    rets = sum(s.ret_on_risk for s in scores) / n if n else 0.0

    strengths, weaknesses = [], []
    if n:
        fc = [s for s in scores if s.fulcrum_ok is not None]
        if fc:
            r = sum(1 for s in fc if s.fulcrum_ok) / len(fc)
            (strengths if r >= 0.7 else weaknesses).append(
                f"Fulcrum identification: {r:.0%} correct across {len(fc)} cases")
        ec = [s for s in scores if s.ebitda_ok is not None]
        if ec:
            r = sum(1 for s in ec if s.ebitda_ok) / len(ec)
            (strengths if r >= 0.7 else weaknesses).append(
                f"Earnings quality: your EBITDA was defensible in {r:.0%} of cases")
        lc = [s.lme_f1 for s in scores if s.lme_f1 is not None]
        if lc:
            r = sum(lc) / len(lc)
            (strengths if r >= 0.7 else weaknesses).append(
                f"Document analysis: {r:.0%} accuracy on which LME structures were available")
        (strengths if proc >= 0.7 else weaknesses).append(
            f"Process discipline: you completed {proc:.0%} of the seven-step process on average")
        (strengths if wins / n >= 0.6 else weaknesses).append(f"Hit rate: {wins}/{n} cases profitable")

    grade = ("A" if avg >= 85 else "B" if avg >= 70 else "C" if avg >= 55 else "D" if avg >= 40 else "F")
    return Overall(nav, tot, n, wins / n if n else 0.0, avg, grade, proc, rets, strengths, weaknesses)
