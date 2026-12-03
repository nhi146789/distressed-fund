"""Day-by-day paths for the charts: a trade, the book, and the same money in the index.

The benchmark (`benchmark.py`) answers "did you beat the market" with one number at the
end. A number at the end hides the part that teaches: a long that was down twelve points
in month two while the index was flat, then rallied, is a different trade from one that
went straight up, and the difference is what you would have had to sit through. These
paths draw it.

**Your line** is the case's P&L on each day: every dated cash flow so far (purchases,
sales, coupons, borrow) plus what is still held, valued at that day's mark, the price
`Book.quote` would have shown at that week's cycle. On the day the case resolves the
held paper is replaced by the resolution proceeds, already in the flows, so the line ends
at exactly the case's P&L.

**The index line** puts the same cash in and takes it out on the same days, in the CCC
index: each flow's P&L is the index's move since that flow's day. Its end is above or
below your end exactly when the Kaplan–Schoar PME is below or above 1.

Position between trades is the one `Book` recorded after each trade (`Book.trail`). PIK
accretion between trades is not replayed, so a PIK long reads slightly low until the day
it resolves; nothing on these lines feeds a price, a recovery or a grade.
"""
from __future__ import annotations

from analysis.benchmark import DAYS_PER_WEEK, leg_value, level
from analysis.portfolio import Book
from situations.library import get_case
from situations.macro import path as macro_path

MAX_POINTS = 120


def mark_mid(s, tranche_id: str, day: int, seed: int = 20270111) -> float:
    """The mid `Book.quote` shows on a world day: the case's anchor marked to that week."""
    b = Book()
    b.macro = macro_path(seed).at(int(day) // DAYS_PER_WEEK)
    bid, ask = b.quote(s, tranche_id)
    return (bid + ask) / 2


def mark_history(s, tranche_id: str, today: int, seed: int = 20270111,
                 weeks: int = 26) -> list[tuple[int, float]]:
    """The tranche's mid at the start of each of the last `weeks` weeks, ending today."""
    wk = int(today) // DAYS_PER_WEEK
    days = [w * DAYS_PER_WEEK for w in range(max(0, wk - weeks + 1), wk + 1)]
    if not days or days[-1] != today:
        days.append(int(today))
    return [(d, mark_mid(s, tranche_id, d, seed)) for d in days]


def _grid(start: int, end: int, events) -> list[int]:
    if end - start + 1 <= MAX_POINTS:
        return list(range(start, end + 1))
    step = (end - start) / (MAX_POINTS - 1)
    pts = {start + round(i * step) for i in range(MAX_POINTS)}
    pts |= {int(d) for d in events if start <= d <= end}
    return sorted(pts)


class _Case:
    """One case's P&L and its index twin, evaluable on any day."""

    def __init__(self, book, case_id: str, seed: int, today: int):
        self.ok = False
        if book.undated.get(case_id):
            return
        flows = [(int(d), float(a)) for d, a in book.flows.get(case_id, [])]
        trail = [(int(d), t, float(f), float(p)) for d, t, f, p in book.trail.get(case_id, [])]
        if not flows or not trail or min(d for d, *_ in trail) != min(d for d, _ in flows):
            return                       # traded before the trail existed: no honest path
        self.s, self.seed = get_case(case_id), seed
        self.flows, self.trail = flows, trail
        self.start = min(d for d, _ in flows)
        self.closed = case_id in book.closed
        last = max(d for d, _ in flows)
        self.end = last if self.closed else max(int(today), last)
        self.events = sorted({d for d, _ in flows} | {d for d, *_ in trail})
        self.ok = True

    def at(self, day: int) -> tuple[float, float]:
        d = min(max(int(day), self.start), self.end)
        cash = sum(a for t, a in self.flows if t <= d)
        held = 0.0
        if not (self.closed and d >= self.end):
            state = {}
            for t, tid, face, avg in self.trail:
                if t <= d:
                    state[tid] = (face, avg)
            for tid, (face, avg) in state.items():
                if abs(face) > 1e-12:
                    held += leg_value(tid, face, avg, mark_mid(self.s, tid, d, self.seed))
        lv = level(d, self.seed)
        idx = sum(-a * (lv / level(t, self.seed) - 1.0) for t, a in self.flows if t <= d)
        return cash + held, idx


def case_path(book, case_id: str, seed: int = 20270111, today: int = 0) -> dict | None:
    """{"days", "you", "index"} for one case from its first trade to its end, or None."""
    c = _Case(book, case_id, seed, today)
    if not c.ok:
        return None
    days = _grid(c.start, c.end, c.events)
    pts = [c.at(d) for d in days]
    return {"days": days, "you": [p[0] for p in pts], "index": [p[1] for p in pts]}


def book_path(book, today: int, seed: int = 20270111) -> dict | None:
    """The book's P&L since its first dated trade against the same flows in the index.

    Cases with no honest path (traded before dates or the trail existed) are counted in
    `left_out` rather than drawn wrong.
    """
    ids = set(book.flows) | set(book.trail) | {cid for cid, _ in book.positions}
    cases, left_out = [], 0
    for cid in sorted(ids):
        c = _Case(book, cid, seed, today)
        if c.ok:
            cases.append(c)
        elif book.flows.get(cid) or book.undated.get(cid):
            left_out += 1
    if not cases:
        return None
    start, end = min(c.start for c in cases), max(int(today), max(c.end for c in cases))
    events = [d for c in cases for d in c.events]
    days = _grid(start, end, events)
    you, idx = [], []
    for d in days:
        y = i = 0.0
        for c in cases:
            if d < c.start:
                continue
            a, b = c.at(d)
            y, i = y + a, i + b
        you.append(y)
        idx.append(i)
    return {"days": days, "you": you, "index": idx, "left_out": left_out}


def duel(p: dict) -> dict | None:
    """What the race between you and the index looked like, computed from a path.

    `ahead` is your P&L less the index's at the last point; `lead_changes` counts the days
    the one in front changed; `worst` and `best` are your lowest and highest P&L with the
    day each happened; `widest` is your biggest lead and `deepest` your biggest deficit.
    """
    if not p or not p.get("days"):
        return None
    days, you, idx = p["days"], p["you"], p["index"]
    gap = [y - i for y, i in zip(you, idx)]
    changes, side = 0, 0
    for g in gap:
        s = 1 if g > 1e-9 else (-1 if g < -1e-9 else 0)
        if s and side and s != side:
            changes += 1
        side = s or side
    lo = min(range(len(you)), key=lambda k: you[k])
    hi = max(range(len(you)), key=lambda k: you[k])
    w = max(range(len(gap)), key=lambda k: gap[k])
    dp = min(range(len(gap)), key=lambda k: gap[k])
    return {"ahead": gap[-1], "lead_changes": changes,
            "worst": (days[lo], you[lo]), "best": (days[hi], you[hi]),
            "widest": (days[w], gap[w]), "deepest": (days[dp], gap[dp])}
