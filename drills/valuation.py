"""Drill six: build the comp set, then find out what your own range does to the fulcrum.

The third drill that hands over an empty sheet, and the one that closes the loop between
the valuation work and the thing distressed investing is actually about.

**Why this exists.** `VAL` used to hand over four finished ranges and ask nothing. The
multiples were pre-computed, the trading and precedent sets pre-sorted, the field drawn
on management's adjusted EBITDA, and the only act left was reading a number off a screen.
That tests nothing — and worse, it quietly undid Step 3(a), because a player who had just
spent the `fin` drill stripping out add-backs opened `VAL` and found the whole valuation
rebuilt on the number they had rejected.

Three things make this more than typing, and each is a place real comps tables go wrong.

**Enterprise value is market capitalisation plus net debt, and one comp has net cash.**
Its EV is therefore *below* its market cap. Getting that sign the wrong way round inflates
the richest comparable in the set and drags the top of the field up with it. It is the
most common error in a first comps table and the set is built so that you meet it.

**A comp set is a judgement, not a list.** Five names arrive; they are not five
comparables. One is twice the size with a better margin and no debt — the note says as
much — and including it is a decision you have to make rather than a default you inherit.
Precedent transactions are a separate range, not more trading comps, and some
transactions are not priced on EBITDA at all: a terminal portfolio sold per door, a
producing package sold on PV-10. Those have no multiple and putting one on them is wrong.
The grader marks the set you chose, not the arithmetic you did on it.

**The range has to be run on an EBITDA you would defend.** The same multiples on
management's number and on an honest one are two different valuations — on Calderon, 318
points apart at the top of the field.

**Then the part that is not an investment banking exercise.** Take your own low, mid and
high, run the waterfall at each, and write down which tranche the value breaks at. In a
healthy company a valuation range is a range of share prices. Here it is a range of
*answers to a different question*: who owns the company afterwards. A 10% move in
enterprise value can move the fulcrum a whole tranche, and a range wide enough to span
three fulcrums has not decided anything — which is also exactly what `CAL` charges you
for. If your own range cannot tell you where value breaks, it is not yet a view.
"""
from __future__ import annotations

from openpyxl import Workbook

from analysis.metrics import football_field, is_precedent
from drills.core import Check, Drill, blank, label, layout, near, note, title
from situations.reporting import with_components

SHEET = "Valuation"

# Columns: C market cap, D net debt, E EV, F EBITDA, G EV/EBITDA, H in or out
CC = {"mcap": 3, "nd": 4, "ev": 5, "ebitda": 6, "mult": 7, "use": 8}

R = {
    "comps": 4,            # header; the five comps sit at 5..9
    "first": 5,
    "sets": 12,
    "trade_lo": 13, "trade_hi": 14, "prec_lo": 15, "prec_hi": 16,
    "ebitda": 18,
    "mgmt": 19, "yours": 20,
    "field": 22,
    "f_tlo": 23, "f_thi": 24, "f_plo": 25, "f_phi": 26,
    "range": 28,
    "r_lo": 29, "r_mid": 30, "r_hi": 31,
    "fulc": 33,
    "fulc_lo": 34, "fulc_mid": 35, "fulc_hi": 36, "spans": 37,
}


def _rank_of_fulcrum(s, ev: float) -> int:
    """Which rank the value breaks at: 1 for the most senior, counting down the stack.

    A rank rather than a name, because the drill asks for it in a numeric cell and
    because the lesson is the *distance* between the answers at either end of a range,
    which only reads as a number. One past the bottom means everything is covered.
    """
    from career.judgement import _fulcrum_at
    tid = _fulcrum_at(s, ev)
    order = sorted(s.tranches, key=lambda x: x.rank)
    for i, t in enumerate(order, 1):
        if t.id == tid:
            return i
    return len(order) + 1


def build(s) -> Workbook:
    wb = Workbook()
    ws = wb.active
    ws.title = SHEET
    layout(ws, {1: 44, 2: 2, 3: 13, 4: 13, 5: 13, 6: 13, 7: 13, 8: 10})

    title(ws, 1, f"{s.name.upper()} — THE COMP SET, AND WHAT YOUR RANGE DOES", 8)
    note(ws, 2, "Every figure comes off VAL. Nothing here is given. $M.")

    comps = with_components(s)
    title(ws, R["comps"], "THE SET — BUILD EACH MULTIPLE, THEN DECIDE WHAT STAYS", 8)
    for i, h in enumerate(["Market cap", "Net debt", "Enterprise value", "EBITDA",
                           "EV / EBITDA", "Use? 1/0"]):
        ws.cell(row=R["comps"], column=3 + i, value=h)
    for i, cp in enumerate(comps):
        row = R["first"] + i
        label(ws, row, f"{i + 1}. {cp.name[:40]}")
        for key in ("mcap", "nd", "ev", "ebitda"):
            blank(ws, row, CC[key], "#,##0")
        blank(ws, row, CC["mult"], '0.0"x"')
        blank(ws, row, CC["use"], "0")
    note(ws, R["first"] + len(comps) + 1,
         "Enterprise value is market capitalisation plus net debt. One of these has net "
         "cash, so its EV is below its market cap. Two of them may not be priced on "
         "EBITDA at all — leave those blank rather than inventing a multiple.")

    title(ws, R["sets"], "THE TWO RANGES — FROM THE COMPS YOU KEPT", 8)
    for key, text in (("trade_lo", "Trading comps, low multiple"),
                      ("trade_hi", "Trading comps, high multiple"),
                      ("prec_lo", "Precedent transactions, low multiple"),
                      ("prec_hi", "Precedent transactions, high multiple")):
        label(ws, R[key], text)
        blank(ws, R[key], 3, '0.0"x"')
    note(ws, R["prec_hi"] + 1,
         "Precedents are a separate range. A control premium is not a trading multiple.")

    title(ws, R["ebitda"], "THE DENOMINATOR", 8)
    for key, text in (("mgmt", "Management's adjusted EBITDA"),
                      ("yours", "The EBITDA you would defend")):
        label(ws, R[key], text, bold=(key == "yours"))
        blank(ws, R[key], 3, "#,##0.0")
    note(ws, R["yours"] + 1,
         "The same multiples on a different denominator are a different valuation. This "
         "is where Step 3(a) either mattered or did not.")

    title(ws, R["field"], "THE FIELD — ON YOUR EBITDA", 8)
    for key, text in (("f_tlo", "Trading comps, low"), ("f_thi", "Trading comps, high"),
                      ("f_plo", "Precedents, low"), ("f_phi", "Precedents, high")):
        label(ws, R[key], text)
        blank(ws, R[key], 3, "#,##0")

    title(ws, R["range"], "YOUR RANGE", 8)
    for key, text in (("r_lo", "Low"), ("r_mid", "Midpoint"), ("r_hi", "High")):
        label(ws, R[key], text, bold=(key == "r_mid"))
        blank(ws, R[key], 3, "#,##0")

    title(ws, R["fulc"], "AND WHERE VALUE BREAKS AT EACH END", 8)
    for key, text in (("fulc_lo", "Fulcrum rank at your low"),
                      ("fulc_mid", "Fulcrum rank at your midpoint"),
                      ("fulc_hi", "Fulcrum rank at your high")):
        label(ws, R[key], text)
        blank(ws, R[key], 3, "0")
    label(ws, R["spans"], "How many tranches your range spans", bold=True)
    blank(ws, R["spans"], 3, "0")
    note(ws, R["spans"] + 2,
         "Rank 1 is the most senior tranche, counting down the stack. Run the waterfall "
         "on WF at your low, your midpoint and your high and read off which tranche is "
         "partly recovered at each.")
    note(ws, R["spans"] + 3,
         "If the answer is the same tranche at all three, your range is tight enough to "
         "have a view. If it spans three, you have not decided anything yet — and CAL "
         "charges you for the width either way.")
    return wb


def checks(s) -> list[Check]:
    comps = with_components(s)
    priced = [(i, c) for i, c in enumerate(comps) if c.has_components]
    unpriced = [i for i, c in enumerate(comps) if not c.has_components]
    y = s.years[-1]
    honest, mgmt_e = y.honest_ebitda, y.adjusted_ebitda

    # The field the grader marks against: the player's own honest EBITDA, the comps a
    # defensible set would keep. "Defensible" is not one answer — it is any set that
    # drops the comp the notes call out and keeps at least two trading names.
    drop = max(priced, key=lambda p: p[1].ev_ebitda)[0] if priced else None

    def ev_built(G):
        """EV has to be computed from the two cells above it, not typed."""
        built = sum(1 for i, _ in priced if G.built(R["first"] + i, CC["ev"]))
        return built >= max(2, len(priced) - 1), (
            f"{built} of {len(priced)} enterprise values are formulas")

    def components(G):
        hits = 0
        for i, cp in priced:
            row = R["first"] + i
            if (near(G.v(row, CC["mcap"]), cp.market_cap, 0.02)
                    and near(G.v(row, CC["nd"]), cp.net_debt, 0.02)
                    and near(G.v(row, CC["ebitda"]), cp.ebitda, 0.02)):
                hits += 1
        return hits >= len(priced) - 1, f"{hits} of {len(priced)} comps read off correctly"

    def net_cash(G):
        """The one comp whose enterprise value is below its market capitalisation."""
        cash = [(i, c) for i, c in priced if c.net_debt < 0]
        if not cash:
            return True, "no net-cash comp in this set"
        i, cp = cash[0]
        got = G.v(R["first"] + i, CC["ev"])
        if got is None:
            return False, "the net-cash comp has no enterprise value"
        if near(got, cp.market_cap - cp.net_debt, 0.02):
            return False, (f"EV came out at {got:,.0f}: net cash was *subtracted* from "
                           f"market cap instead of added, which is the sign error")
        return near(got, cp.ev, 0.02), f"got {got:,.0f}, expected {cp.ev:,.0f}"

    def unpriced_left_blank(G):
        """Only worth marks once the priced ones are actually there.

        The first version of this check passed on an empty sheet: with nothing filled in
        anywhere, the unpriced transactions were trivially blank. A check you can pass by
        doing nothing is worse than no check, so it now requires that most of the set has
        a multiple before it credits the two that should not.
        """
        done = sum(1 for i, _ in priced if G.v(R["first"] + i, CC["mult"]))
        if done < max(2, len(priced) - 1):
            return False, "the priced comps are not built yet"
        if not unpriced:
            return True, "every comp in this set is priced on EBITDA"
        bad = [i for i in unpriced if G.v(R["first"] + i, CC["mult"]) not in (None, 0)]
        return not bad, (f"{len(bad)} transaction(s) given a multiple they were not "
                         f"priced on" if bad else "the unpriced transactions left blank")

    def set_chosen(G):
        kept = [i for i, _ in priced if (G.v(R["first"] + i, CC["use"]) or 0) >= 1]
        if not kept:
            return False, "nothing kept in the set"
        if drop is not None and drop in kept:
            return False, ("the richest comp is still in the set, and the note on it says "
                           "it is not a fair comparison")
        return len(kept) >= 2, f"{len(kept)} comps kept"

    def own_ebitda(G):
        got = G.v(R["yours"], 3)
        if got is None:
            return False, "no EBITDA of your own"
        if near(got, mgmt_e, 0.01):
            return False, (f"you used management's {mgmt_e:,.0f}, add-backs and all — "
                           f"the field is then theirs, not yours")
        lo, hi = min(honest, mgmt_e) * 0.88, max(honest, mgmt_e) * 0.99
        return lo <= got <= hi, f"got {got:,.0f}, defensible is around {honest:,.0f}"

    def range_built(G):
        built = sum(1 for k in ("r_lo", "r_mid", "r_hi") if G.built(R[k], 3))
        return built >= 2, f"{built} of 3 range cells are formulas"

    def midpoint(G):
        lo, mid, hi = (G.v(R["r_lo"], 3), G.v(R["r_mid"], 3), G.v(R["r_hi"], 3))
        if None in (lo, mid, hi):
            return False, "the range is incomplete"
        if not lo < hi:
            return False, "the low is not below the high"
        return near(mid, (lo + hi) / 2, 0.02), f"midpoint {mid:,.0f} against {(lo+hi)/2:,.0f}"

    def fulcrum_at_each(G):
        lo, mid, hi = (G.v(R["r_lo"], 3), G.v(R["r_mid"], 3), G.v(R["r_hi"], 3))
        if None in (lo, mid, hi):
            return False, "no range to run the waterfall on"
        want = [_rank_of_fulcrum(s, v) for v in (lo, mid, hi)]
        got = [G.v(R[k], 3) for k in ("fulc_lo", "fulc_mid", "fulc_hi")]
        hits = sum(1 for a, b in zip(got, want) if a is not None and abs(a - b) < 0.5)
        return hits >= 2, f"{hits} of 3 fulcrum ranks match a waterfall at your own value"

    def spans(G):
        got = G.v(R["spans"], 3)
        ranks = [G.v(R[k], 3) for k in ("fulc_lo", "fulc_mid", "fulc_hi")]
        if got is None or any(r is None for r in ranks):
            return False, "the span is not worked out"
        want = len({int(r) for r in ranks})
        return abs(got - want) < 0.5, f"got {got:.0f}, your own ranks give {want}"

    return [
        Check("components", "The comps read off correctly", 12, components, gate=True,
              teaches="Every figure is on VAL. A model built on a number that is not in "
                      "the source is wrong before the arithmetic starts."),
        Check("ev_built", "Enterprise value is computed, not typed", 12, ev_built, gate=True,
              teaches="Market cap plus net debt, as a formula. Typing the answer means it "
                      "came from somewhere it should not have."),
        Check("net_cash", "The net-cash comp", 16, net_cash,
              teaches="EV = market cap + net debt. Where net debt is negative that makes "
                      "EV *lower* than market cap. Subtracting instead inflates the "
                      "richest name in the set and lifts the whole top of the field."),
        Check("unpriced", "Transactions not priced on EBITDA", 8, unpriced_left_blank,
              teaches="A portfolio sold per door or a package sold on PV-10 has no EBITDA "
                      "multiple. Putting one on it is inventing a comparable."),
        Check("set", "The set you kept", 14, set_chosen,
              teaches="A comp set is a judgement. A business twice the size with a better "
                      "margin and no debt is not comparable to this credit, whatever the "
                      "sector screen returns."),
        Check("own_ebitda", "Run on an EBITDA you would defend", 14, own_ebitda, gate=True,
              teaches="The same multiples on management's number and on an honest one are "
                      "two different valuations. This is where Step 3(a) pays or does not."),
        Check("range_built", "The range is built off the field", 8, range_built,
              teaches="Low, midpoint and high should follow from the two ranges above "
                      "them, not be typed in underneath."),
        Check("midpoint", "The midpoint is the midpoint", 4, midpoint,
              teaches="Small, but a range whose middle is not in the middle is one nobody "
                      "can read."),
        Check("fulcrum", "Where value breaks at each end of your range", 14, fulcrum_at_each,
              teaches="This is the question the valuation was for. Run the waterfall at "
                      "your own low, mid and high and read off which tranche is partly "
                      "recovered at each."),
        Check("spans", "How many tranches your range spans", 8, spans,
              teaches="One tranche across the whole range is a view. Three is a range that "
                      "has not decided anything — and CAL charges you for the width."),
    ]


DRILL = Drill(key="val", name="The comp set, and what your range does to the fulcrum",
              sheet=SHEET,
              blurb="Nothing is given. Open VAL, read each comparable's market cap, net "
                    "debt and EBITDA, and build the multiples yourself — one of them "
                    "has net cash, and two may not be priced on EBITDA at all. Then "
                    "decide what belongs in the set, run the field on an EBITDA you "
                    "would defend rather than management's, and finish by running the "
                    "waterfall at your own low, midpoint and high to see where value "
                    "breaks at each. If your range spans three tranches it has not "
                    "decided anything.",
              build=build, checks=checks, unlocks="comps", minutes=45)
