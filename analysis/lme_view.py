"""What a liability management transaction does to the waterfall, before and after.

Step 6 has always been a table: which structures the document permits, the vote, the
litigation read. That says a drop-down is *available*. It does not show what a drop-down
*does*, which is the whole lesson of Calderon: the term loan is covered on any honest
valuation, and then the best asset leaves the collateral pool and it is not.

So this runs the same waterfall twice — the structure as it stands, and the structure once
each available transaction has been done to it — at one value, on one scale.

**Only public inputs.** Every figure comes from the credit agreement or the capital
structure, which a player has read by the time this screen is open: the unrestricted
subsidiary basket sizes what can walk out, the incremental capacity sizes what can be put
in front, and the Required Lenders threshold is the least that has to participate. The
value is the player's own midpoint if they have called one, otherwise what the market
implies. Nothing here reads the case's resolution, and a test strips the docstrings and
fails if this module so much as names it.

**Stylised, and says so.** A real transaction is negotiated: the asset moved is worth what
it is worth, not the basket, and participation is whatever the group can gather. The
picture uses the document's ceiling and the vote's floor because those are the two numbers
that bound what can be done to you, and bounding it is what Step 6 is for. The double dip
is not drawn: an uncapped intercompany basket has no figure to size it with.
"""
from __future__ import annotations

from dataclasses import dataclass, field

from credit.lme import available_structures
from credit.recovery import Claim, waterfall
from situations.model import Situation

ADMIN_PCT = 0.05          # the same admin load the recovery screens use
DROPDOWN_CEILING = 0.45   # never move more than this share of value, whatever the basket says


@dataclass
class Band:
    name: str
    amount: float
    pct: float                  # recovery, 0-100
    tag: str = ""               # "" | "new" | "participant" | "excluded" | "outside"
    origin: str = ""            # the original claim this came from, for the deltas


@dataclass
class Scenario:
    key: str
    name: str
    before: list[Band]
    after: list[Band]
    outside: float = 0.0        # value moved beyond the reach of the existing creditors
    assumption: str = ""
    caption: str = ""
    deltas: list[tuple[str, float, float]] = field(default_factory=list)


def _base_claims(s: Situation) -> list[Claim]:
    out = []
    if s.abl_drawn:
        out.append(Claim("ABL revolver", 1, float(s.abl_drawn), True))
    for t in s.tranches:
        if "DIP" in t.name:
            continue
        out.append(Claim(t.name, t.rank, float(t.amount), bool(t.secured),
                         subordinated=t.rank >= 6))
    if s.trade_claims:
        out.append(Claim("Trade and other unsecured", 5, float(s.trade_claims), False))
    return out


def _admin(s: Situation, ev: float) -> float:
    return ADMIN_PCT * ev + sum(t.amount for t in s.tranches if "DIP" in t.name)


def _run(s: Situation, ev: float, claims: list[Claim], tags: dict[str, tuple[str, str]]):
    """One waterfall, as bands. `tags` maps a claim name to (tag, origin)."""
    wf = waterfall(ev, max(s.ltm.cash, 0.0), claims, admin_costs=_admin(s, ev))
    wf = wf[wf["claim"] != "Equity"]
    bands = []
    for _, r in wf.iterrows():
        tag, origin = tags.get(str(r["claim"]), ("", str(r["claim"])))
        bands.append(Band(str(r["claim"]), float(r["amount"]),
                          round(float(r["recovery_pct"]), 1), tag, origin))
    return bands


def _target(claims: list[Claim]) -> Claim | None:
    """The largest funded tranche below the revolver: the paper a majority acts on."""
    funded = [c for c in claims if c.name not in ("ABL revolver", "Trade and other unsecured")]
    return max(funded, key=lambda c: c.amount) if funded else None


def _split(target: Claim, share: float, ahead_rank: float):
    """A tranche split into the participants, moved up, and the holdouts, left behind."""
    part = Claim(f"{target.name} — in the group", ahead_rank, target.amount * share, True)
    left = Claim(f"{target.name} — left out", target.rank, target.amount * (1 - share),
                 target.secured, target.subordinated)
    return part, left


def _deltas(before: list[Band], after: list[Band]) -> list[tuple[str, float, float]]:
    """For each original claim, its recovery before and its recovery after.

    Where a claim was split, each half is reported separately, because the participant
    and the holdout holding the same paper is the point of a non-pro-rata transaction.
    """
    was = {b.name: b.pct for b in before}
    out = []
    for b in after:
        if b.tag in ("new",):
            continue
        out.append((b.name, was.get(b.origin, 0.0), b.pct))
    return out


def scenarios(s: Situation, ev: float) -> list[Scenario]:
    """Every available structure that the document gives a figure for, at value `ev`."""
    d = s.docs
    base = _base_claims(s)
    before = _run(s, ev, base, {})
    avail = {x.key: x for x in available_structures(d) if x.available}
    out: list[Scenario] = []
    share = min(max(d.required_lenders, 0.5), 0.9)
    target = _target(base)

    if "dropdown" in avail and d.unrestricted_basket > 0:
        moved = min(d.unrestricted_basket, DROPDOWN_CEILING * ev)
        after = _run(s, ev - moved, base, {})
        dd = avail["dropdown"]
        where = {"dropdown.nonguarantor": "a non-guarantor restricted subsidiary",
                 "dropdown.release": "a guarantor released by a minority sale"}.get(
                     dd.route, "an unrestricted subsidiary")
        vote = (f" A {d.required_lenders:.0%} vote to waive the blocker first." if dd.needs_vote
                else " No vote needed.")
        sc = Scenario("dropdown", dd.name, before, after, outside=moved,
                      assumption=(f"${moved:,.0f}M of value moved to {where} — sized at the "
                                  f"investment basket (${d.unrestricted_basket:,.0f}M)"
                                  + (", capped at 45% of value" if moved < d.unrestricted_basket
                                     else "") + "." + vote),
                      caption=(("Nobody votes. " if not dd.needs_vote else
                                "The majority waives the blocker, then nobody else is asked. ")
                               + "The asset leaves the collateral pool, new money is "
                               "secured on it outside the reach of every existing claim, and "
                               "the stack you lent against is re-run on what is left."))
        sc.deltas = _deltas(before, after)
        out.append(sc)

    if "uptier" in avail and d.incremental_capacity > 0 and target is not None:
        new = Claim("New super-priority money", 1.2, float(d.incremental_capacity), True)
        part, left = _split(target, share, 1.4)
        claims = [new] + [c for c in base if c.name != target.name] + [part, left]
        after = _run(s, ev, claims, {
            new.name: ("new", ""), part.name: ("participant", target.name),
            left.name: ("excluded", target.name)})
        sc = Scenario("uptier", avail["uptier"].name, before, after,
                      assumption=(f"${d.incremental_capacity:,.0f}M of incremental capacity "
                                  f"designated senior; {share:.0%} of the {target.name} "
                                  f"(the Required Lenders threshold) exchanges up behind it, "
                                  f"the rest is left where it was. The new money is assumed "
                                  f"spent, not added to value."),
                      caption=("A majority amends the subordination it was never asked to "
                               "protect, and moves itself ahead of the lenders who were not "
                               "in the room. Same paper, two recoveries."))
        sc.deltas = _deltas(before, after)
        out.append(sc)

    if "exchange" in avail and target is not None:
        part, left = _split(target, share, target.rank - 0.5)
        claims = [c for c in base if c.name != target.name] + [part, left]
        after = _run(s, ev, claims, {part.name: ("participant", target.name),
                                     left.name: ("excluded", target.name)})
        sc = Scenario("exchange", avail["exchange"].name, before, after,
                      assumption=(f"{share:.0%} of the {target.name} exchanges at par into "
                                  f"paper ranking ahead of the rest of its own tranche; exit "
                                  f"consents strip the covenants from what is left."),
                      caption=("No new money and no asset moves. The pool is fixed; the "
                               "exchange only decides who stands at the front of it."))
        sc.deltas = _deltas(before, after)
        out.append(sc)
    return out


def not_drawn(s: Situation) -> list[str]:
    """Available structures the picture cannot size, said rather than silently skipped."""
    avail = {x.key for x in available_structures(s.docs) if x.available}
    drawn = {sc.key for sc in scenarios(s, 1000.0)}
    out = []
    if "double_dip" in avail:
        out.append("Double dip: available, not drawn. The intercompany basket is uncapped, "
                   "so there is no figure in the document to size the second claim with — "
                   "which is exactly why a cap is the only defence.")
    for k in avail - drawn - {"double_dip"}:
        out.append(f"{k}: available, but the document gives no figure to size it.")
    return out
