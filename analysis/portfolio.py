"""The book: positions, execution, carry and resolution.

A position is in one tranche of one case. Sizes are in $M of face value for debt
and $M of market value for equity. Prices are percent of par for debt and dollars
per share for equity.
"""
from __future__ import annotations

from dataclasses import dataclass, field

from situations.library import get_case
from situations.model import Situation

START_NAV = 250.0           # $M
GROSS_LIMIT = 1.5           # of NAV
SHORT_LIMIT = 0.6
SINGLE_NAME_LIMIT = 0.35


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

    @property
    def is_equity(self) -> bool:
        return self.tranche_id == "EQUITY"


def _value(tranche_id: str, face: float, price: float) -> float:
    return face * price if tranche_id == "EQUITY" else face * price / 100.0


@dataclass
class Book:
    cash: float = START_NAV
    positions: dict[tuple[str, str], Position] = field(default_factory=dict)
    fills: list[Fill] = field(default_factory=list)
    joined_group: dict[str, bool] = field(default_factory=dict)      # case_id -> joined the lender group
    committed: dict[str, bool] = field(default_factory=dict)         # case_id -> recommendation committed
    closed: dict[str, dict] = field(default_factory=dict)            # case_id -> resolution record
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

    # ---------------------------------------------------------------- trading
    def execute(self, case_id: str, tranche_id: str, side: str, size: float) -> tuple[bool, str]:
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
        before_face, before_avg, before_real, before_cash = pos.face, pos.avg_price, pos.realised, self.cash
        new_face = pos.face + sign * face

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

        nav = self.nav()
        if self.gross() > GROSS_LIMIT * nav + 1e-6:
            pos.face, pos.avg_price, pos.realised, self.cash = before_face, before_avg, before_real, before_cash
            return False, f"That would take gross exposure above {GROSS_LIMIT:.0%} of NAV."
        if self.short_exposure() > SHORT_LIMIT * nav + 1e-6:
            pos.face, pos.avg_price, pos.realised, self.cash = before_face, before_avg, before_real, before_cash
            return False, f"That would take short exposure above {SHORT_LIMIT:.0%} of NAV."
        if self.case_exposure(case_id) > SINGLE_NAME_LIMIT * nav + 1e-6:
            pos.face, pos.avg_price, pos.realised, self.cash = before_face, before_avg, before_real, before_cash
            return False, f"That would take this single name above {SINGLE_NAME_LIMIT:.0%} of NAV."

        name = "Equity" if tranche_id == "EQUITY" else s.tranche(tranche_id).name
        unit = "$" if tranche_id == "EQUITY" else ""
        msg = (f"{'Bought' if side == 'buy' else 'Sold'} ${size:,.1f}M {name} at {unit}{price:,.2f}"
               f"{'' if tranche_id == 'EQUITY' else ''}.")
        self.fills.append(Fill(case_id, tranche_id, side, size, price, cash_delta, msg))
        return True, msg

    # ---------------------------------------------------------------- resolution
    def resolve(self, case_id: str) -> dict:
        """Close every position in a case at the hidden final prices."""
        if case_id in self.closed:
            return self.closed[case_id]
        s = get_case(case_id)
        h = s.hidden
        joined = self.joined_group.get(case_id, False)
        legs, pnl = [], 0.0
        for (cid, tid), p in list(self.positions.items()):
            if cid != case_id or p.face == 0:
                continue
            if tid == "EQUITY":
                final = h.equity_final
            else:
                final = h.final_prices.get(tid, 0.0)
                if joined and tid in h.participated_bonus:
                    final = h.participated_bonus[tid]
                elif (not joined) and tid in h.excluded_penalty:
                    final = h.excluded_penalty[tid]
            proceeds = _value(tid, p.face, final)
            leg_pnl = _value(tid, p.face, final - p.avg_price) + p.realised
            self.cash += proceeds
            pnl += leg_pnl
            legs.append({"tranche": "Equity" if tid == "EQUITY" else s.tranche(tid).name,
                         "face": p.face, "entry": p.avg_price, "final": final, "pnl": leg_pnl})
            p.face, p.avg_price = 0.0, 0.0
        # realised P&L from positions already flattened before resolution
        for (cid, tid), p in self.positions.items():
            if cid == case_id and p.realised and not any(
                    l["tranche"] in ("Equity", s.tranche(tid).name if tid != "EQUITY" else "Equity") for l in legs):
                pnl += p.realised
                legs.append({"tranche": "Equity" if tid == "EQUITY" else s.tranche(tid).name,
                             "face": 0.0, "entry": p.avg_price, "final": 0.0, "pnl": p.realised})
                p.realised = 0.0
        rec = {"case_id": case_id, "path": h.path, "path_label": h.path_label, "joined": joined,
               "legs": legs, "pnl": pnl, "narrative": h.narrative, "lesson": h.lesson}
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
                           "face": p.face, "avg_price": p.avg_price, "realised": p.realised}
                          for p in self.positions.values()],
            "fills": [{"case_id": f.case_id, "tranche_id": f.tranche_id, "side": f.side,
                       "size": f.size, "price": f.price, "cash": f.cash, "note": f.note}
                      for f in self.fills[-400:]],
            "joined_group": dict(self.joined_group),
            "committed": dict(self.committed),
            "closed": dict(self.closed),
        }

    @classmethod
    def from_dict(cls, d: dict) -> "Book":
        b = cls(cash=float(d.get("cash", START_NAV)))
        for r in d.get("positions", []):
            pos = Position(r["case_id"], r["tranche_id"], r.get("face", 0.0),
                           r.get("avg_price", 0.0), r.get("realised", 0.0))
            b.positions[(pos.case_id, pos.tranche_id)] = pos
        b.fills = [Fill(**r) for r in d.get("fills", [])]
        b.joined_group = dict(d.get("joined_group", {}))
        b.committed = dict(d.get("committed", {}))
        b.closed = dict(d.get("closed", {}))
        return b

    def open_cases(self) -> list[str]:
        return sorted({cid for (cid, _), p in self.positions.items() if p.face != 0} - set(self.closed))
