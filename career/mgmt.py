"""The management call: an hour with the CFO, three questions out of six, and spin.

Once you have read a name's filings you know enough to ask the company something. You
get one call per name and three questions, because the CFO's time is short and so is
yours. Every answer is built from the company's own public numbers, said the way a CFO
says them: the adjusted figure first, the problem last, every maturity a "constructive
dialogue". After each answer comes what the filings actually say, in plain figures.

The point is to hear the add-back story told with a straight face, and then to check it.
Nothing here reads how a case ends, and nothing here grades your view; it puts the
company's framing next to the company's numbers and leaves the rest to you.
"""
from __future__ import annotations

from dataclasses import dataclass

CALL_HOURS = 1.0
PICKS = 3
XP = 8
CFO = "the CFO"


@dataclass(frozen=True)
class Answer:
    key: str
    ask: str
    says: str           # the company's framing
    filings: str        # what the numbers in the filings say


def _m(x: float) -> str:
    return f"-${-x:,.0f} million" if x < -0.5 else f"${abs(x):,.0f} million"


def _addbacks(s) -> Answer:
    y = s.ltm
    items = [(label, amt) for label, amt, *_ in y.addbacks]
    total = sum(a for _, a in items)
    if not items:
        return Answer("addbacks", "Walk me through the adjustments to EBITDA.",
                      f"There aren't any to speak of. Reported EBITDA of {_m(y.ebitda)} is the "
                      f"number we run the business on.",
                      "The filings show no add-backs this year. Reported and adjusted EBITDA "
                      "are the same.")
    top = max(items, key=lambda kv: kv[1])[0]
    seen = sum(1 for yr in s.years if any(l == top for l, *_ in yr.addbacks))
    pct = total / y.adjusted_ebitda * 100 if y.adjusted_ebitda > 0 else 0.0
    return Answer(
        "addbacks", "Walk me through the adjustments to EBITDA.",
        f"Adjusted EBITDA of {_m(y.adjusted_ebitda)} reflects {_m(total)} of items we view "
        f"as non-recurring, chiefly {top.lower()}. The underlying business is performing "
        f"in line with plan.",
        f"Add-backs are {_m(total)}, {pct:.0f}% of adjusted EBITDA. Reported EBITDA is "
        f"{_m(y.ebitda)}. {top} appears in {seen} of the {len(s.years)} years on file.")


def _liquidity(s) -> Answer:
    y = s.ltm
    avail = max(0.0, s.abl_commitment - s.abl_drawn)
    liq = y.cash + avail
    if y.fcf < 0:
        runway = liq / (-y.fcf / 12)
        burn = (f"Free cash flow was {_m(y.fcf)} last year; at that rate the liquidity lasts "
                f"about {runway:.0f} months.")
    else:
        burn = f"Free cash flow was {_m(y.fcf)} last year, so the cash is not running down."
    return Answer(
        "liquidity", "How much liquidity do you have?",
        f"We have {_m(liq)} of liquidity, which we view as ample to execute our plan.",
        f"That is {_m(y.cash)} of cash and {_m(avail)} undrawn on a {_m(s.abl_commitment)} "
        f"revolver. {burn}")


def _maturity(s) -> Answer:
    t = min(s.tranches, key=lambda t: t.months_to_maturity)
    y = s.ltm
    liq = y.cash + max(0.0, s.abl_commitment - s.abl_drawn)
    return Answer(
        "maturity", f"What is the plan for the {t.name}, due {t.maturity}?",
        f"We're in constructive dialogue with our lenders and evaluating a range of options "
        f"well ahead of the {t.maturity} maturity.",
        f"{_m(t.amount)} falls due in {t.months_to_maturity} months, against {_m(liq)} of "
        f"liquidity. A range of options is what every company says, whatever its position.")


def _capex(s) -> Answer:
    y = s.ltm
    ratio = y.capex / y.da * 100 if y.da > 0 else 0.0
    trend = " ".join(f"{yr.label} {_m(yr.capex)}." for yr in s.years)
    return Answer(
        "capex", "Is the capex budget enough to maintain the business?",
        f"We've right-sized capex to {_m(y.capex)} while protecting investment in the core.",
        f"Capex is {ratio:.0f}% of depreciation. {trend} Spending below depreciation for "
        f"long enough shrinks the asset base, and the EBITDA follows.")


def _working_capital(s) -> Answer:
    a, b = s.years[-2], s.years[-1]
    way = "a use of cash" if b.delta_nwc > 0 else "a source of cash"
    fact = (f" Receivables are also lower by {_m(b.factoring)} sold under a factoring "
            f"programme." if b.factoring > 0 else "")
    return Answer(
        "workingcap", "What drove working capital this year?",
        f"Working capital was {way} of {_m(abs(b.delta_nwc))}, largely timing. We expect it "
        f"to normalise.",
        f"Receivables went from {_m(a.receivables)} to {_m(b.receivables)}, inventory from "
        f"{_m(a.inventory)} to {_m(b.inventory)}, payables from {_m(a.payables)} to "
        f"{_m(b.payables)}.{fact}")


def _off_balance_sheet(s) -> Answer:
    y = s.ltm
    bits = []
    if y.rent > 0:
        bits.append(f"operating lease rent of {_m(y.rent)} a year, {_m(8 * y.rent)} at eight "
                    f"times")
    if y.factoring > 0:
        bits.append(f"{_m(y.factoring)} of receivables factored")
    found = ("The filings show " + " and ".join(bits) + ", none of it in funded debt."
             if bits else "The filings show no leases or factoring of any size.")
    return Answer(
        "offbs", "Is there anything that works like debt but isn't in the debt figure?",
        f"Our funded debt is {_m(s.total_debt)}, and that's the number we manage to.",
        found)


BUILDERS = (_addbacks, _liquidity, _maturity, _capex, _working_capital, _off_balance_sheet)


def answers(s) -> list[Answer]:
    """All six, in a fixed order, so `ASK 1 3 5` means the same thing every time."""
    return [b(s) for b in BUILDERS]


def done(c, case_id: str) -> dict | None:
    return c.floor.get("mgmt", {}).get(case_id)


def transcript(s, keys: list[str]) -> str:
    by = {a.key: a for a in answers(s)}
    out = []
    for k in keys:
        a = by[k]
        out += [f"You: {a.ask}", f"CFO: {a.says}", f"The filings: {a.filings}", ""]
    return "\n".join(out).strip()
