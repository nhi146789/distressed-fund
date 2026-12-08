"""The book: positions, execution, carry and resolution.

A position is in one tranche of one case. Sizes are in $M of face value for debt
and $M of market value for equity. Prices are percent of par for debt and dollars
per share for equity.

**Carry.** For most of this module's life the word above was a promise it did not keep:
P&L was exit price less entry price, so holding period did not matter and a short cost
nothing to hold. Now a long earns the cash coupon by days held, a short pays it plus a
borrow fee, defaulted or in-court paper pays nothing, and PIK accretes to face instead of
paying cash. Gatto lays the same arithmetic out for every long/short he discusses — the
annual cost of carry tables in ch. 19, pp. 534 and 558.

The book does not know what day it is. Every caller that moves time passes the world day
(`Clock.world_day`) in. A caller that passes none gets the book exactly as it was before
carry existed, which is what keeps every older test and every save meaningful.

**IRR and MOIC** per closed case, on Gatto's definitions (ch. 3, p. 111): IRR is the
discount rate that sets the NPV of the dated cash flows to zero; MOIC is all cash received
divided by all cash invested. A short is costed as fully collateralised — the proceeds of
the sale are capital put up, returned with the price move less what it cost to carry —
so a long and a short report on the same footing.
"""
from __future__ import annotations

from dataclasses import dataclass, field

from situations.library import get_case
from situations.model import Situation

START_NAV = 250.0           # $M
GROSS_LIMIT = 1.5           # of NAV
SHORT_LIMIT = 0.6
SINGLE_NAME_LIMIT = 0.35

# Coupon accrues on a 360-day year, the convention `credit/bondmath.py` already checks
# against a real YAS screen. World days are calendar days.
DAY_COUNT = 360.0
# What a short pays the lender of the paper, per year, on the market value borrowed.
# Asquith, Au, Covert and Pathak, "The market for borrowing corporate bonds", JFE 2013:
# mean 33bp, median 18bp across ratings, higher for lower-rated bonds. Everything in this
# universe is rated B or below, so 50bp is a modest allowance above the mean (§7).
BORROW_BP = 50.0


def pays_pik(s: Situation, t) -> bool:
    """Interest that accretes to principal instead of being paid in cash."""
    return "PIK" in (t.coupon or "").upper() and _performing(s, t)


def _performing(s: Situation, t) -> bool:
    """Whether the issuer is paying this claim at all.

    Read off the paper's own state and the case's stage rather than a new flag: a tranche
    whose maturity reads "Defaulted" has stopped paying, and in Chapter 11 the automatic
    stay stops interest on every pre-petition claim. The DIP is the one claim paid in
    court, because it was lent after the filing on the court's terms.
    """
    if (t.maturity or "").strip().lower() == "defaulted":
        return False
    if "chapter 11" in (s.stage or "").lower():
        return "DIP" in t.name.upper()
    return True


def pays_cash(s: Situation, t) -> bool:
    return _performing(s, t) and "PIK" not in (t.coupon or "").upper()


# Below this many days a return is shown over the holding period, not annualised. The
# GIPS Standards for Firms (CFA Institute, 2020) do not allow returns for periods of less
# than a year to be annualised, because compounding a few weeks' move over twelve months
# describes nothing that happened: a 21-day short printed +248,382% before this existed.
# A full year would hide most of this game's cases, so the cut-off is one quarter.
SHORT_HOLD_DAYS = 90


def annualised(days) -> bool:
    """True when a hold is long enough for its return to be stated as an annual rate."""
    return days is not None and days >= SHORT_HOLD_DAYS


def holding_return(flows) -> float | None:
    """Money out over money in, less one: the return over the hold, not annualised."""
    inn = -sum(float(a) for _d, a in flows if float(a) < 0)
    out = sum(float(a) for _d, a in flows if float(a) > 0)
    return out / inn - 1.0 if inn > 1e-12 else None


def case_irr(flows) -> float | None:
    """The annual rate that sets the NPV of dated flows to zero (Gatto ch. 3, p. 109).

    `flows` is [(world_day, amount)]. None when there is no rate to find: no outlay, no
    return, or no time elapsed between them. A total loss is -100%: the outlay came back
    as nothing. Its zero proceeds are a flow with no amount but a date, and the date is
    what says time elapsed, so the span is read before zero amounts are dropped; until it
    was, a total loss printed a dash and the debrief dropped its benchmark.
    """
    dated = [(float(d), float(a)) for d, a in flows]
    flows = [(d, a) for d, a in dated if abs(a) > 1e-12]
    if not flows or not any(a < 0 for _, a in flows):
        return None
    t0 = min(d for d, _ in flows)
    if max(d for d, _ in dated) - t0 < 1:
        return None
    if not any(a > 0 for _, a in flows):
        return -1.0

    def npv(r):
        return sum(a / (1 + r) ** ((d - t0) / 365.0) for d, a in flows)

    lo, hi = -0.9999, 1.0
    while npv(hi) > 0 and hi < 1e6:
        hi *= 2
    if npv(lo) * npv(hi) > 0:
        return None
    for _ in range(200):
        mid = (lo + hi) / 2
        if npv(lo) * npv(mid) <= 0:
            hi = mid
        else:
            lo = mid
    return (lo + hi) / 2


# Where a debt mark starts bending toward par as the cycle lifts it (Book.mark).
PAR_KNEE = 95.0


@dataclass
class Fill:
    case_id: str
    tranche_id: str
    side: str               # "buy" | "sell"
    size: float             # $M face (debt) or $M market value (equity)
    price: float
    cash: float             # signed cash movement
    note: str = ""


@dataclass
class Position:
    case_id: str
    tranche_id: str
    face: float = 0.0       # signed: positive long, negative short
    avg_price: float = 0.0
    realised: float = 0.0
    since: int | None = None     # world day carry has been accrued to; None = undated
    carry: float = 0.0           # coupons received less coupons and borrow paid, $M

    @property
    def is_equity(self) -> bool:
        return self.tranche_id == "EQUITY"


def late_joiner_price(final: float, part: float, excl: float, amount: float,
                      face: float, ratio: float, cap: float) -> tuple[float, float]:
    """What a late joiner's loan pays, and what a dollar of the new facility pays.

    The case states three prices for one tranche of `amount`: the pool (`final`, the
    tranche's recovery however it is sliced), the group's (`part`) and the excluded
    lenders' (`excl`). The group's share of the tranche is the one that makes those three
    agree: final = share x part + (1 - share) x excl.

    A late joiner moves `face` (up to `cap`) from outside the group to inside it, but
    exchanges at `ratio` dollars of new facility per dollar of loan instead of par. The
    pool does not change: the excluded lenders who remain still take `excl`, and what is
    left is shared across the new facility, the group's at par and the joiner's at
    `ratio`. So whatever ratio is won comes out of the group's share, never from nowhere.
    Returns (the joiner's price per 100 of face, the new facility's price per 100).
    """
    if part <= excl or amount <= 0:
        return part, part
    share = min(1.0, max(0.0, (final - excl) / (part - excl)))
    group = amount * share
    admitted = max(0.0, min(face, cap, amount - group))
    pool = final * amount
    new_pool = pool - excl * (amount - group - admitted)
    p_new = new_pool / (group + ratio * admitted) if group + ratio * admitted > 0 else part
    if face <= 0:
        return p_new, p_new
    price = (admitted * ratio * p_new + (face - admitted) * excl) / face
    return price, p_new


def _value(tranche_id: str, face: float, price: float) -> float:
    return face * price if tranche_id == "EQUITY" else face * price / 100.0


@dataclass
class Book:
    cash: float = START_NAV
    positions: dict[tuple[str, str], Position] = field(default_factory=dict)
    fills: list[Fill] = field(default_factory=list)
    joined_group: dict[str, bool] = field(default_factory=dict)      # case_id -> joined the lender group
    # case_id -> {"ratio", "cap", "tranche"}: a late joiner's exchange terms (career/table.py)
    late_terms: dict[str, dict] = field(default_factory=dict)
    committed: dict[str, bool] = field(default_factory=dict)         # case_id -> recommendation committed
    closed: dict[str, dict] = field(default_factory=dict)            # case_id -> resolution record
    # Dated capital flows per case, for IRR and MOIC. A case touched by any undated trade
    # is marked so, and reports no IRR rather than a wrong one.
    flows: dict[str, list] = field(default_factory=dict)
    undated: dict[str, bool] = field(default_factory=dict)
    # Each dated trade's position afterwards, per case: [day, tranche, face, avg price].
    # What the charts replay to mark a case day by day; kept whole, unlike `fills`.
    trail: dict[str, list] = field(default_factory=dict)
    # The credit cycle this book is marking against. The world sets it when the clock
    # moves; None means no macro, which is exactly the behaviour that existed before one
    # was written. It is deliberately not serialised — it is derived from the week.
    macro: object = field(default=None, repr=False, compare=False)

    # ---------------------------------------------------------------- quotes
    def quote(self, s: Situation, tranche_id: str) -> tuple[float, float]:
        """The two-way price, marked to the cycle.

        The case author's bid and ask are the anchor — what this paper is worth in a
        normal market. The cycle moves it from there, by more for a cyclical sector than
        a defensive one. At cycle zero the factor is exactly 1.0, so a fresh campaign
        quotes precisely the number that was written into the case.
        """
        if tranche_id == "EQUITY":
            bid, ask = s.equity.bid, s.equity.ask
        else:
            t = s.tranche(tranche_id)
            bid, ask = t.bid, t.ask
        return self.mark(s, bid, ask, equity=(tranche_id == "EQUITY"))

    def mark(self, s: Situation, bid: float, ask: float, equity: bool = False):
        """Apply the cycle to an anchor quote, and widen the spread when credit is tight.

        Two separate effects, because they are two separate things in life: the level
        moves with the cycle, and the *spread between bid and ask* widens when nobody
        wants to make a price. A player who waits for a better level in a shut market
        pays for it twice.
        """
        if self.macro is None or self.macro.cycle == 0.0:
            # A flat market is the market the case author wrote. Returning the anchors
            # untouched rather than re-deriving them keeps that exact to the cent, which
            # matters because every one of the fifty-four was priced by hand.
            return bid, ask
        f = self.macro.price_factor(getattr(s, "sector", ""))
        mid, half = (bid + ask) / 2 * f, (ask - bid) / 2
        half *= 1.0 + max(0.0, -self.macro.cycle) * 1.2        # wider when credit is shut
        if not equity and mid > PAR_KNEE:
            # Debt rallies toward par, never through it. A hard cap at 100 once quoted a
            # whole stack level in a good market, a HoldCo PIK with its first lien; bending
            # the factor smoothly toward par keeps every class in its order.
            room = 100.0 - PAR_KNEE
            mid = 100.0 - room / (1.0 + (mid - PAR_KNEE) / room)
        cap = 1e9 if equity else 100.0                          # debt does not trade over par here
        hi = min(cap, max(0.02, mid + half))
        lo = max(0.01, min(hi - 0.01, mid - half))
        return round(lo, 2), round(hi, 2)

    @staticmethod
    def impact(s: Situation, tranche_id: str, size: float) -> float:
        """Bigger clips move the price. Thin tranches move more."""
        if tranche_id == "EQUITY":
            return 0.0
        t = s.tranche(tranche_id)
        depth = max(20.0, t.amount * 0.08)
        return min(6.0, 2.0 * (size / depth))

    def fill_price(self, s: Situation, tranche_id: str, side: str, size: float) -> float:
        bid, ask = self.quote(s, tranche_id)
        imp = self.impact(s, tranche_id, size)
        if tranche_id == "EQUITY":
            return ask if side == "buy" else bid
        return (ask + imp) if side == "buy" else max(0.25, bid - imp)

    # ---------------------------------------------------------------- state
    def nav(self, live_cases: list[str] | None = None) -> float:
        v = self.cash
        for (cid, tid), p in self.positions.items():
            if p.face == 0:
                continue
            s = get_case(cid)
            bid, ask = self.quote(s, tid)
            mid = (bid + ask) / 2
            v += _value(tid, p.face, mid)
        return v

    def gross(self) -> float:
        g = 0.0
        for (cid, tid), p in self.positions.items():
            if p.face == 0:
                continue
            s = get_case(cid)
            bid, ask = self.quote(s, tid)
            g += abs(_value(tid, p.face, (bid + ask) / 2))
        return g

    def short_exposure(self) -> float:
        g = 0.0
        for (cid, tid), p in self.positions.items():
            if p.face >= 0:
                continue
            s = get_case(cid)
            bid, ask = self.quote(s, tid)
            g += abs(_value(tid, p.face, (bid + ask) / 2))
        return g

    def case_exposure(self, case_id: str) -> float:
        g = 0.0
        for (cid, tid), p in self.positions.items():
            if cid != case_id or p.face == 0:
                continue
            s = get_case(cid)
            bid, ask = self.quote(s, tid)
            g += abs(_value(tid, p.face, (bid + ask) / 2))
        return g

    # ---------------------------------------------------------------- carry
    def _accrue_one(self, p: Position, day: int | None) -> None:
        if day is None:
            return
        if p.face == 0 or p.since is None:
            p.since = day if p.face != 0 else None
            return
        days = day - p.since
        if days <= 0:
            return
        p.since = day
        s = get_case(p.case_id)
        amt = 0.0
        if p.tranche_id != "EQUITY":
            t = s.tranche(p.tranche_id)
            accrued = p.face * t.cash_coupon * days / DAY_COUNT
            if pays_pik(s, t):
                # Accretes to face at no cost, so the cost basis is spread over more paper.
                new = p.face + accrued
                p.avg_price = p.avg_price * p.face / new
                p.face = new
            elif pays_cash(s, t):
                amt += accrued                      # signed: a short pays it
        if p.face < 0:
            amt -= _value(p.tranche_id, -p.face, p.avg_price) * BORROW_BP / 10_000 * days / DAY_COUNT
        if amt:
            p.carry += amt
            self.cash += amt
            if not self.undated.get(p.case_id):
                self.flows.setdefault(p.case_id, []).append([day, amt])

    def accrue(self, day: int | None) -> None:
        """Accrue every open position to `day`. Path-independent: accruing daily and
        accruing once give the same money, because face is constant between trades."""
        for p in self.positions.values():
            self._accrue_one(p, day)

    def _flow(self, case_id: str, day: int | None, amount: float) -> None:
        if day is None:
            self.undated[case_id] = True
            self.flows.pop(case_id, None)
            self.trail.pop(case_id, None)
            return
        if not self.undated.get(case_id):
            self.flows.setdefault(case_id, []).append([day, amount])

    # ---------------------------------------------------------------- trading
    def execute(self, case_id: str, tranche_id: str, side: str, size: float,
                day: int | None = None) -> tuple[bool, str]:
        if case_id in self.closed:
            return False, "This case is resolved. You cannot trade it any more."
        if self.committed.get(case_id):
            return False, "You have committed on this case. The tape is running and trading is closed."
        if self.joined_group.get(case_id):
            # Restricted means restricted. Taking a seat where the structure is decided is
            # paid for in liquidity, and that is the whole of the trade-off: a participant
            # gets the better recovery and cannot act on anything the market does first.
            return False, ("You are restricted on this name. You took a seat in the lender "
                           "group, so you cannot trade it until it resolves.")
        if size <= 0:
            return False, "Enter a size above zero."
        s = get_case(case_id)
        if tranche_id != "EQUITY":
            t = s.tranche(tranche_id)
            if side == "sell" and not t.borrowable:
                key = (case_id, tranche_id)
                held = self.positions.get(key, Position(case_id, tranche_id)).face
                if size > held:
                    return False, f"{t.name} cannot be borrowed, so you cannot short it."
        price = self.fill_price(s, tranche_id, side, size)
        sign = 1 if side == "buy" else -1
        face = size / price if tranche_id == "EQUITY" else size
        cash_delta = -sign * _value(tranche_id, face, price)
        if self.cash + cash_delta < -1e-9:
            return False, f"Not enough cash. You have ${self.cash:,.1f}M."

        key = (case_id, tranche_id)
        pos = self.positions.setdefault(key, Position(case_id, tranche_id))
        # Carry to today on the position as it stood, before the trade changes its size.
        self._accrue_one(pos, day)
        before_face, before_avg, before_real, before_cash = pos.face, pos.avg_price, pos.realised, self.cash
        before_since = pos.since
        new_face = pos.face + sign * face
        # Capital flows for IRR: a long's purchase is an outlay and its sale a return; a
        # short puts the proceeds up as capital and gets back twice the entry less the
        # cover, which is the proceeds plus the price move.
        flows = []
        closing = min(abs(face), abs(pos.face)) if pos.face and (sign * face) * pos.face < 0 else 0.0
        opening = abs(face) - closing
        if closing:
            if pos.face > 0:
                flows.append(_value(tranche_id, closing, price))
            else:
                flows.append(_value(tranche_id, closing, 2 * pos.avg_price - price))
        if opening:
            flows.append(-_value(tranche_id, opening, price))

        # realise P&L on the part of the trade that reduces an existing position
        if pos.face != 0 and (sign * face) * pos.face < 0:
            closing = min(abs(face), abs(pos.face))
            direction = 1 if pos.face > 0 else -1
            pos.realised += direction * _value(tranche_id, closing, price - pos.avg_price)
        if abs(new_face) < 1e-9:
            pos.face, pos.avg_price = 0.0, 0.0
        elif pos.face == 0 or (new_face > 0) != (pos.face > 0):
            pos.face, pos.avg_price = new_face, price
        elif abs(new_face) > abs(pos.face):
            pos.avg_price = (abs(pos.face) * pos.avg_price + face * price) / abs(new_face)
            pos.face = new_face
        else:
            pos.face = new_face
        self.cash += cash_delta
        if pos.face == 0:
            pos.since = None
        elif before_face == 0 or pos.since is None:
            pos.since = day

        nav = self.nav()
        if self.gross() > GROSS_LIMIT * nav + 1e-6:
            pos.face, pos.avg_price, pos.realised, self.cash = before_face, before_avg, before_real, before_cash
            pos.since = before_since
            return False, f"That would take gross exposure above {GROSS_LIMIT:.0%} of NAV."
        if self.short_exposure() > SHORT_LIMIT * nav + 1e-6:
            pos.face, pos.avg_price, pos.realised, self.cash = before_face, before_avg, before_real, before_cash
            pos.since = before_since
            return False, f"That would take short exposure above {SHORT_LIMIT:.0%} of NAV."
        if self.case_exposure(case_id) > SINGLE_NAME_LIMIT * nav + 1e-6:
            pos.face, pos.avg_price, pos.realised, self.cash = before_face, before_avg, before_real, before_cash
            pos.since = before_since
            return False, f"That would take this single name above {SINGLE_NAME_LIMIT:.0%} of NAV."

        name = "Equity" if tranche_id == "EQUITY" else s.tranche(tranche_id).name
        unit = "$" if tranche_id == "EQUITY" else ""
        msg = (f"{'Bought' if side == 'buy' else 'Sold'} ${size:,.1f}M {name} at {unit}{price:,.2f}"
               f"{'' if tranche_id == 'EQUITY' else ''}.")
        self.fills.append(Fill(case_id, tranche_id, side, size, price, cash_delta, msg))
        for f in flows:
            self._flow(case_id, day, f)
        if day is not None and not self.undated.get(case_id):
            self.trail.setdefault(case_id, []).append(
                [day, tranche_id, pos.face, pos.avg_price])
        return True, msg

    # ---------------------------------------------------------------- resolution
    def resolve(self, case_id: str, day: int | None = None) -> dict:
        """Close every position in a case at the hidden final prices.

        The prices are exactly the case's. What `day` adds is the carry earned or paid up
        to it, and the dated flows an IRR is solved from.
        """
        if case_id in self.closed:
            return self.closed[case_id]
        for (cid, _t), p in self.positions.items():
            if cid == case_id:
                self._accrue_one(p, day)
        s = get_case(case_id)
        h = s.hidden
        joined = self.joined_group.get(case_id, False)
        legs, pnl, carry = [], 0.0, 0.0
        for (cid, tid), p in list(self.positions.items()):
            if cid != case_id or p.face == 0:
                continue
            if tid == "EQUITY":
                final = h.equity_final
            else:
                final = h.final_prices.get(tid, 0.0)
                if joined and tid in h.participated_bonus:
                    final = h.participated_bonus[tid]
                    lt = self.late_terms.get(case_id)
                    if lt and lt.get("tranche", tid) == tid and p.face > 0:
                        final, _ = late_joiner_price(
                            h.final_prices.get(tid, 0.0), h.participated_bonus[tid],
                            h.excluded_penalty.get(tid, h.final_prices.get(tid, 0.0)),
                            s.tranche(tid).amount, p.face, lt["ratio"], lt["cap"])
                elif (not joined) and tid in h.excluded_penalty:
                    final = h.excluded_penalty[tid]
            proceeds = _value(tid, p.face, final)
            leg_pnl = _value(tid, p.face, final - p.avg_price) + p.realised + p.carry
            self._flow(case_id, day, proceeds if p.face > 0
                       else _value(tid, -p.face, 2 * p.avg_price - final))
            self.cash += proceeds
            pnl += leg_pnl
            carry += p.carry
            legs.append({"tranche": "Equity" if tid == "EQUITY" else s.tranche(tid).name,
                         "face": p.face, "entry": p.avg_price, "final": final, "pnl": leg_pnl,
                         "carry": p.carry})
            p.face, p.avg_price, p.realised, p.carry, p.since = 0.0, 0.0, 0.0, 0.0, None
        # realised P&L from positions already flattened before resolution
        for (cid, tid), p in self.positions.items():
            if cid == case_id and (p.realised or p.carry) and not any(
                    l["tranche"] in ("Equity", s.tranche(tid).name if tid != "EQUITY" else "Equity") for l in legs):
                pnl += p.realised + p.carry
                carry += p.carry
                legs.append({"tranche": "Equity" if tid == "EQUITY" else s.tranche(tid).name,
                             "face": 0.0, "entry": p.avg_price, "final": 0.0,
                             "pnl": p.realised + p.carry, "carry": p.carry})
                p.realised, p.carry = 0.0, 0.0
        flows = [] if self.undated.get(case_id) else self.flows.get(case_id, [])
        invested = -sum(a for _d, a in flows if a < 0)
        received = sum(a for _d, a in flows if a > 0)
        days = (max(d for d, _ in flows) - min(d for d, _ in flows)) if flows else None
        rec = {"case_id": case_id, "path": h.path, "path_label": h.path_label, "joined": joined,
               "terms": self.late_terms.get(case_id) if joined else None,
               "legs": legs, "pnl": pnl, "narrative": h.narrative, "lesson": h.lesson,
               "carry": carry, "invested": invested or None, "days": days,
               "moic": (received / invested) if invested > 1e-12 else None,
               "irr": case_irr(flows) if flows else None,
               "hpr": holding_return(flows) if flows else None}
        self.closed[case_id] = rec
        return rec

    # ---------------------------------------------------------------- saving
    def to_dict(self) -> dict:
        """A book has to survive the process. It did not before, because it only ever
        lived in Streamlit's session state, which meant a career was a career and the
        positions behind it were not."""
        return {
            "cash": self.cash,
            "positions": [{"case_id": p.case_id, "tranche_id": p.tranche_id,
                           "face": p.face, "avg_price": p.avg_price, "realised": p.realised,
                           "since": p.since, "carry": p.carry}
                          for p in self.positions.values()],
            "fills": [{"case_id": f.case_id, "tranche_id": f.tranche_id, "side": f.side,
                       "size": f.size, "price": f.price, "cash": f.cash, "note": f.note}
                      for f in self.fills[-400:]],
            "joined_group": dict(self.joined_group),
            "late_terms": dict(self.late_terms),
            "committed": dict(self.committed),
            "closed": dict(self.closed),
            "flows": {k: [list(x) for x in v] for k, v in self.flows.items()},
            "undated": dict(self.undated),
            "trail": {k: [list(x) for x in v] for k, v in self.trail.items()},
        }

    @classmethod
    def from_dict(cls, d: dict) -> "Book":
        b = cls(cash=float(d.get("cash", START_NAV)))
        for r in d.get("positions", []):
            pos = Position(r["case_id"], r["tranche_id"], r.get("face", 0.0),
                           r.get("avg_price", 0.0), r.get("realised", 0.0),
                           r.get("since"), r.get("carry", 0.0))
            b.positions[(pos.case_id, pos.tranche_id)] = pos
        b.fills = [Fill(**r) for r in d.get("fills", [])]
        b.joined_group = dict(d.get("joined_group", {}))
        b.late_terms = dict(d.get("late_terms", {}))
        b.committed = dict(d.get("committed", {}))
        b.closed = dict(d.get("closed", {}))
        b.flows = {k: [list(x) for x in v] for k, v in d.get("flows", {}).items()}
        # A save from before carry has open positions with no dated history: their IRR
        # would be computed from half the flows, so it is not computed at all.
        b.undated = dict(d.get("undated", {}))
        b.trail = {k: [list(x) for x in v] for k, v in d.get("trail", {}).items()}
        if "flows" not in d:
            for r in d.get("positions", []):
                b.undated[r["case_id"]] = True
        return b

    def open_cases(self) -> list[str]:
        return sorted({cid for (cid, _), p in self.positions.items() if p.face != 0} - set(self.closed))
