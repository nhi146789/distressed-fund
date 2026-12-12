"""What you actually think, recorded before the outcome is known, and marked twice.

Up to now the game only ever captured one judgement: which tranche you bought. Everything
else it measured was attendance — how many hours you had spent on a name. That rewards
grinding and teaches nothing, so this module exists to hold the calls a credit analyst is
actually paid to make, and to mark them.

It marks them in two different ways, because the job is judged both ways:

**Coherence**, when you take the memo to the committee. Nobody knows the answer yet. What
a committee can see is whether your numbers argue with each other: an EBITDA outside any
band you could defend, a fulcrum that your own enterprise value does not produce, a view
on liability management from someone who has not opened the credit agreement, conviction
that the work does not support.

**Correctness**, when the case resolves. Now the answer is known, and your call is right
or it is not.

You can be coherent and wrong, which is the ordinary condition of the job, and the
scorecard keeps the two apart so you can tell which kind of mistake you made.
"""
from __future__ import annotations

from dataclasses import asdict, dataclass, field
from typing import Any

DIRECTIONS = ("long", "short", "pair", "pass")
SIDES = ("long", "short")

# How far a target may sit from what your own valuation pays that class before the memo
# argues with itself. A long target above what your high value pays leaves room for a few
# points of trading noise and no more: nothing pays a class more than the value under it.
# A short target below what your low value pays gets more room, because a class can trade
# under its waterfall recovery when the market fears a fight; but not unlimited room.
LONG_ROOM = 5.0
SHORT_ROOM = 10.0
LME_KEYS = ("uptier", "dropdown", "double_dip", "exchange")

# The confidences a range may be stated at. Anything below a half is not a forecast, and
# anything above ninety-five is a claim nobody can hold you to inside one campaign.
CONFIDENCES = (50, 60, 70, 80, 90, 95)
DEFAULT_CONFIDENCE = 80


@dataclass
class Calls:
    """The five things you have to commit to before anyone will give you size."""
    fulcrum: str | None = None            # a tranche id, or "NONE" if nothing breaks
    ebitda: float | None = None
    ev_low: float | None = None
    ev_high: float | None = None
    ev_conf: int = DEFAULT_CONFIDENCE    # how sure you say you are that the range holds
    lme: list[str] = field(default_factory=list)
    direction: str | None = None          # long, short, pair or pass
    conviction: int | None = None         # 1 to 5
    # The trade itself, as a pitch writes it (Gatto ch. 13, Relative Value Analysis,
    # p. 386): which class you buy and which you sell, where each was marked when you
    # wrote it down, and where you think each ends. Either leg may stand alone.
    long_leg: str | None = None           # a tranche id
    long_entry: float | None = None       # the mark mid when the leg was called
    long_target: float | None = None
    short_leg: str | None = None
    short_entry: float | None = None
    short_target: float | None = None
    day: int = 0

    @property
    def ev_mid(self) -> float | None:
        if self.ev_low is None or self.ev_high is None:
            return None
        return (self.ev_low + self.ev_high) / 2

    def missing(self, needs_docs: bool = True) -> list[str]:
        out = []
        if self.fulcrum is None:
            out.append("fulcrum")
        if self.ebitda is None:
            out.append("ebitda")
        if self.ev_low is None or self.ev_high is None:
            out.append("ev")
        if self.direction is None:
            out.append("view")
        if self.conviction is None:
            out.append("conviction")
        if self.direction == "pair" and (self.long_leg is None or self.short_leg is None):
            out.append("trade")
        return out

    def legs(self) -> list[tuple[str, str, float, float]]:
        """The legs named, as (side, tranche id, entry mark, target)."""
        out = []
        for side in SIDES:
            tid = getattr(self, f"{side}_leg")
            if tid is not None:
                out.append((side, tid, getattr(self, f"{side}_entry"),
                            getattr(self, f"{side}_target")))
        return out

    def set_leg(self, side: str, tranche_id: str | None, entry: float | None = None,
                target: float | None = None) -> str:
        """Name one leg of the trade, or clear it with None. Returns '' or a refusal.

        `entry` is the mark the caller read off the book when the leg was called: the
        pitch prints its entry prices with the date they were taken, and so does this.
        """
        if side not in SIDES:
            return "LONG or SHORT."
        if tranche_id is None:
            for k in ("leg", "entry", "target"):
                setattr(self, f"{side}_{k}", None)
            return ""
        other = getattr(self, f"{'short' if side == 'long' else 'long'}_leg")
        if other == tranche_id:
            return "That line is already the other leg. A pair is two different classes."
        if target is None or not 0 < target <= 150:
            return "A target price between 0 and 150."
        setattr(self, f"{side}_leg", tranche_id)
        setattr(self, f"{side}_entry", None if entry is None else round(float(entry), 2))
        setattr(self, f"{side}_target", round(float(target), 2))
        return ""

    def points(self, finals: dict[str, float]) -> float | None:
        """The trade's P&L in points per 100 face of each leg, entry to `finals`."""
        legs = self.legs()
        if not legs or any(e is None for _s, _t, e, _x in legs):
            return None
        return sum((finals[tid] - e) if side == "long" else (e - finals[tid])
                   for side, tid, e, _x in legs)

    def to_dict(self) -> dict[str, Any]:
        return asdict(self)

    @classmethod
    def from_dict(cls, d: dict[str, Any] | None) -> "Calls":
        d = dict(d or {})
        d["lme"] = list(d.get("lme", []))
        return cls(**{k: v for k, v in d.items() if k in cls.__dataclass_fields__})


def width_allowed(conf: int) -> float:
    """How wide a range may be, as high over low, for the confidence claimed.

    A 95% range should be wider than a 50% one — that is what the confidence means — so
    the allowance rises with it: 1.25x at 50%, 2.40x at 95%. This check only stops the
    absurd end, a band so wide at so low a confidence that it cannot be wrong. Padding a
    high-confidence range is not caught here; it is priced on CAL, where a range that
    holds but is twice as wide as it needed to be scores worse than one that is tight.
    """
    lo_c, hi_c = CONFIDENCES[0], CONFIDENCES[-1]
    f = (max(lo_c, min(hi_c, conf)) - lo_c) / (hi_c - lo_c)
    return 1.25 + f * (2.40 - 1.25)


@dataclass
class Finding:
    key: str
    label: str
    ok: bool | None            # None = not assessable yet
    detail: str
    weight: int = 1


# ------------------------------------------------------------------ coherence
def review(s, calls: Calls, knowledge_has,
           model: dict[str, float] | None = None) -> tuple[list[Finding], float]:
    """What a committee can see before the outcome. Returns findings and a 0–1 quality.

    Nothing here knows the resolution. Every test is whether the memo argues with itself
    or with work the analyst has not done.

    `model` is what the analyst's own submitted tabs say (`career.own_model.figures`), or
    None when the caller has not read it. A call that differs from the analyst's own model
    is the memo arguing with its own exhibit, and counts; a call with no model behind it is
    noted at no weight, because skipping Excel is allowed and is never marked wrong.
    """
    from analysis.metrics import recovery_at
    from analysis.scorecard import ebitda_band

    out: list[Finding] = []

    # 1. Is the EBITDA one you could defend in the room?
    if calls.ebitda is None:
        out.append(Finding("ebitda", "A defensible EBITDA", None, "not stated", 3))
    else:
        lo, hi = ebitda_band(s.id)
        ok = lo <= calls.ebitda <= hi
        out.append(Finding(
            "ebitda", "A defensible EBITDA", ok,
            f"{calls.ebitda:,.0f}" + ("" if ok else
                                      f" is outside {lo:,.0f}–{hi:,.0f}, which is the range "
                                      f"a careful analyst could argue for"), 3))

    # 2. Is the valuation range an answer, or a refusal to answer?
    if calls.ev_low is None or calls.ev_high is None:
        out.append(Finding("ev", "A valuation range", None, "not stated", 2))
    elif calls.ev_high <= calls.ev_low:
        out.append(Finding("ev", "A valuation range", False, "the high is not above the low", 2))
    else:
        width = calls.ev_high / max(calls.ev_low, 1)
        # The two have to be read together: a band is only loose or tight relative to
        # the confidence attached to it. This is the one place the memo ties them, and
        # it is what stops a player gaming CAL by never committing to anything.
        allowed = width_allowed(calls.ev_conf)
        ok = width <= allowed
        out.append(Finding(
            "ev", "A valuation range", ok,
            f"{calls.ev_low:,.0f}\u2013{calls.ev_high:,.0f} at {calls.ev_conf}%"
            + ("" if ok else
               f" is {width:.2f}x wide, and {calls.ev_conf}% confidence earns "
               f"{allowed:.2f}x \u2014 a band that wide at that confidence costs nothing "
               f"to be right about"), 2))

    # 3. Does your own enterprise value produce the fulcrum you named?
    if calls.fulcrum is None:
        out.append(Finding("fulcrum", "The fulcrum follows from your own value", None,
                           "not stated", 4))
    elif calls.ev_mid is None:
        out.append(Finding("fulcrum", "The fulcrum follows from your own value", None,
                           "no valuation to check it against", 4))
    else:
        implied = _fulcrum_at(s, calls.ev_mid)
        ok = (calls.fulcrum == implied)
        said = _tranche_name(s, calls.fulcrum)
        shown = _tranche_name(s, implied)
        out.append(Finding(
            "fulcrum", "The fulcrum follows from your own value", ok,
            f"{said}" if ok else
            f"you said {said}, but a waterfall at your own midpoint breaks at {shown}", 4))

    # 4. A view on liability management from someone who has read the document.
    read_docs = bool(knowledge_has(s.id, "docs"))
    if calls.lme and not read_docs:
        out.append(Finding("lme", "The liability management view is supported", False,
                           "you have not opened the credit agreement", 3))
    elif not read_docs:
        out.append(Finding("lme", "The liability management view is supported", None,
                           "the credit agreement has not been read", 3))
    else:
        out.append(Finding("lme", "The liability management view is supported", True,
                           ", ".join(calls.lme) if calls.lme else "you say nothing is "
                           "available, and you have read the document", 3))

    # 5. A trade that follows from the view and from your own value.
    out.append(_trade_finding(s, calls))

    # 6. Conviction the work supports.
    done = sum(1 for k in ("filings", "capstruct", "industry", "model", "comps", "docs")
               if knowledge_has(s.id, k))
    if calls.conviction is None:
        out.append(Finding("conv", "Conviction the work supports", None, "not stated", 2))
    else:
        ok = calls.conviction <= 2 + done // 2
        out.append(Finding(
            "conv", "Conviction the work supports", ok,
            f"{calls.conviction}/5 on {done} of six pieces of work" + ("" if ok else
                                                                      " — that is a strong view "
                                                                      "on thin work"), 2))

    # 7. The calls stand on the analyst's own model.
    if model is not None:
        out.append(_model_finding(calls, model))

    scored = [f for f in out if f.ok is not None]
    weight = sum(f.weight for f in scored)
    quality = sum(f.weight for f in scored if f.ok) / weight if weight else 0.0
    return out, quality


MODEL_LABEL = "The calls stand on your own model"
# How far a call may sit from the analyst's own tab before the memo argues with its exhibit:
# rounding and a small judgement made after the tab was saved, but not a different number.
MODEL_TOL = {"ebitda": 0.02, "ev_low": 0.05, "ev_high": 0.05}


def _model_finding(calls: Calls, model: dict[str, float]) -> Finding:
    """Does each call agree with the tab it should come from? Reads only the player's own
    inputs: their calls, and the cells of their own workbook."""
    pairs = [("ebitda", "EBITDA", calls.ebitda), ("ev_low", "low", calls.ev_low),
             ("ev_high", "high", calls.ev_high)]
    called = [(k, w, v) for k, w, v in pairs if v is not None]
    if not called:
        return Finding("model", MODEL_LABEL, None, "nothing called yet", 0)
    behind = [(k, w, v) for k, w, v in called if k in model]
    if not behind:
        return Finding("model", MODEL_LABEL, None, "no model behind these calls: they "
                       "were typed, not taken from a tab you built", 0)
    off = [f"your {w} is {v:,.0f} and your own tab says {model[k]:,.0f}"
           for k, w, v in behind
           if abs(v - model[k]) > MODEL_TOL[k] * max(abs(model[k]), 1.0)]
    if off:
        return Finding("model", MODEL_LABEL, False,
                       "; ".join(off) + ". Either the memo or the model is wrong, and the "
                       "committee will ask which", 2)
    unbacked = [w for k, w, v in called if k not in model]
    return Finding("model", MODEL_LABEL, True,
                   "every figure ties to the tab it came from"
                   + (f" (no tab behind your {', '.join(unbacked)})" if unbacked else ""), 2)


def _paid_at(s, ev: float) -> dict[str, float]:
    """What a waterfall at this value pays each tranche, in cents on the dollar."""
    from analysis.metrics import recovery_at
    wf = recovery_at(s, ev).set_index("claim")
    return {t.id: float(wf.loc[t.name, "recovery_pct"]) if t.name in wf.index else 0.0
            for t in s.tranches}


def _trade_finding(s, calls: Calls) -> Finding:
    """Does the trade say what the view says, and can your own value pay its targets?

    Everything read here is the player's: the legs, the marks recorded when they were
    called, and a waterfall at the player's own range. Nothing knows the outcome.
    """
    label = "The trade follows from your view and your value"
    legs = calls.legs()
    d = calls.direction
    if not legs:
        if d == "pair":
            return Finding("trade", label, False,
                           "a pair needs a long leg and a short leg: CALL LONG and CALL SHORT", 3)
        return Finding("trade", label, None, "no trade named", 3)
    sides = {side for side, *_ in legs}
    if d == "pass":
        return Finding("trade", label, False, "you said pass and named a trade", 3)
    problems, parts = [], []
    if d == "pair" and sides != {"long", "short"}:
        problems.append("a pair needs a long leg and a short leg; you have named one")
    if d in SIDES and d not in sides:
        problems.append(f"you said {d}, but the only leg you named is a "
                        f"{next(iter(sides))}")

    hi = _paid_at(s, calls.ev_high) if calls.ev_high is not None else None
    lo = _paid_at(s, calls.ev_low) if calls.ev_low is not None else None
    for side, tid, entry, target in legs:
        name = _tranche_name(s, tid)
        parts.append(f"{side} {name} {entry:.1f} to {target:.1f}" if entry is not None
                     else f"{side} {name} to {target:.1f}")
        if entry is not None and side == "long" and target <= entry:
            problems.append(f"the long target on {name}, {target:.1f}, is not above its "
                            f"mark of {entry:.1f}: that long expects to lose")
        if entry is not None and side == "short" and target >= entry:
            problems.append(f"the short target on {name}, {target:.1f}, is not below its "
                            f"mark of {entry:.1f}: that short expects to lose")
        if side == "long" and hi is not None and target > hi[tid] + LONG_ROOM:
            problems.append(f"your own high value of {calls.ev_high:,.0f} pays {name} "
                            f"{hi[tid]:.1f}; a target of {target:.1f} needs value you "
                            f"say is not there")
        if (side == "short" and lo is not None and not calls.lme
                and target < lo[tid] - SHORT_ROOM):
            problems.append(f"your own low value of {calls.ev_low:,.0f} pays {name} "
                            f"{lo[tid]:.1f}; a target of {target:.1f} needs it to get less "
                            f"than the waterfall gives it, and you have called no "
                            f"liability management that would take it")
    if problems:
        return Finding("trade", label, False, "; ".join(problems), 3)
    pts = calls.points({tid: x for _s, tid, _e, x in legs})
    return Finding("trade", label, True,
                   "; ".join(parts) + ("" if pts is None else
                                       f": {pts:+.1f} points per 100 of each leg at target"),
                   3)


def _fulcrum_at(s, ev: float) -> str:
    """Which tranche a waterfall at this value breaks at, as a tranche id."""
    from analysis.metrics import recovery_at
    wf = recovery_at(s, ev)
    hit = wf[wf["fulcrum"]]
    if hit.empty:
        return "NONE"
    name = str(hit["claim"].iloc[0])
    return next((t.id for t in s.tranches if t.name == name), "NONE")


def _tranche_name(s, tid: str | None) -> str:
    if tid in (None, "NONE"):
        return "nothing breaks"
    return next((t.name for t in s.tranches if t.id == tid), str(tid))


# ---------------------------------------------------------------- correctness
def leg_finals(s, rec: dict | None = None) -> dict[str, float]:
    """Where each tranche ended. A leg the book held closes at the price the book got
    for it (the group's terms, a late joiner's ratio); anything else at the case's own
    final price. Only ever called once the case has resolved."""
    h = s.hidden
    out = {t.id: float(h.final_prices.get(t.id, 0.0)) for t in s.tranches}
    for leg in (rec or {}).get("legs", []):
        tid = next((t.id for t in s.tranches if t.name == leg["tranche"]), None)
        if tid is not None and leg.get("face"):
            out[tid] = float(leg["final"])
    return out


def mark(s, calls: Calls, pnl: float, closed: dict | None = None) -> tuple[list[Finding], int]:
    """Now the answer is known. Were you right? Returns findings and 0–100.

    `closed` is the book's resolution record, when there is one: a leg the book held is
    marked at the price the book actually got for it."""
    from analysis.scorecard import ebitda_band, fulcrum_truth, lme_truth

    out: list[Finding] = []
    h = s.hidden

    # A case where nothing breaks stores "" as its fulcrum; the call for it is "NONE",
    # as in analysis/scorecard.py and _fulcrum_at.
    truth = fulcrum_truth(s.id) or "NONE"
    if calls.fulcrum is None:
        out.append(Finding("fulcrum", "The fulcrum", None, "you never called it", 30))
    else:
        ok = calls.fulcrum == truth
        out.append(Finding("fulcrum", "The fulcrum", ok,
                           f"you said {_tranche_name(s, calls.fulcrum)}; it was "
                           f"{_tranche_name(s, truth)}", 30))

    lo, hi = ebitda_band(s.id)
    if calls.ebitda is None:
        out.append(Finding("ebitda", "Your EBITDA", None, "you never called it", 15))
    else:
        ok = lo <= calls.ebitda <= hi
        out.append(Finding("ebitda", "Your EBITDA", ok,
                           f"{calls.ebitda:,.0f} against a defensible {lo:,.0f}–{hi:,.0f}", 15))

    if calls.ev_low is None or calls.ev_high is None:
        out.append(Finding("ev", "Your valuation range", None, "you never called it", 20))
    else:
        ok = calls.ev_low <= h.ev_at_resolution <= calls.ev_high
        out.append(Finding("ev", "Your valuation range", ok,
                           f"you said {calls.ev_low:,.0f}–{calls.ev_high:,.0f}; it came in at "
                           f"{h.ev_at_resolution:,.0f}", 20))

    t = lme_truth(s.id)
    c = set(calls.lme)
    if not t and not c:
        out.append(Finding("lme", "Liability management", True,
                           "nothing was available and you said so", 20))
    else:
        tp = len(t & c)
        prec = tp / len(c) if c else 0.0
        rec = tp / len(t) if t else 0.0
        f1 = 2 * prec * rec / (prec + rec) if (prec + rec) else 0.0
        missed = sorted(t - c)
        wrong = sorted(c - t)
        ok = f1 >= 0.6
        bits = []
        if missed:
            bits.append("missed " + ", ".join(missed))
        if wrong:
            bits.append("called " + ", ".join(wrong) + " which was blocked")
        if not bits:
            detail = "you read the document right"
        elif ok:
            # Passing with gaps read as a contradiction before this: "RIGHT — missed x".
            detail = f"{tp} of {len(t)} \u2014 enough, but you {'; '.join(bits)}"
        else:
            detail = "; ".join(bits)
        out.append(Finding("lme", "Liability management", ok, detail, 20))

    legs = calls.legs()
    if legs:
        # The trade, marked as the pitch would be: the pair's points from the marks you
        # wrote down to where each leg ended, and whether each target was reached.
        finals = leg_finals(s, closed)
        pts = calls.points(finals)
        ok = (pts > 0) if pts is not None else (pnl > 0)
        out.append(Finding("dir", "Your trade", ok,
                           ("" if pts is None else f"{pts:+.1f} points per 100 of each leg; ")
                           + f"the book made {'+' if pnl >= 0 else ''}{pnl:,.1f}M", 15))
        for side, tid, _entry, target in legs:
            f = finals[tid]
            hit = f >= target if side == "long" else f <= target
            out.append(Finding(
                f"target_{side}", f"Your {side} target", hit,
                f"{_tranche_name(s, tid)} to {target:.1f}; it ended at {f:.1f}", 5))
    elif calls.direction is None:
        out.append(Finding("dir", "Your view", None, "you never stated one", 15))
    else:
        ok = (pnl > 0) if calls.direction in ("long", "short") else (abs(pnl) < 0.01)
        out.append(Finding("dir", "Your view", ok,
                           f"{calls.direction} — {'+' if pnl >= 0 else ''}{pnl:,.1f}M", 15))

    scored = [f for f in out if f.ok is not None]
    weight = sum(f.weight for f in scored)
    score = round(100 * sum(f.weight for f in scored if f.ok) / weight) if weight else 0
    return out, score
