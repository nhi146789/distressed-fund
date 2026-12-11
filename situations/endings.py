"""How a generated name ends, told from its own facts.

The six authored cases end in a story somebody wrote: which clause did it, where value
broke, who was in the room and who was not, and what a holder at today's price walked away
with. A generated name used to end in a paragraph chosen by its path. This module writes
the ending from what the generator actually built, so every name's ending is its own:

- the transaction, with the document language that permitted it and the forum that would
  hear the fight;
- the value: the enterprise value at resolution against what the market priced and what
  the business was worth, the costs ahead of every creditor, the DIP where there is one,
  and the turn of leverage where value ran out;
- every class, from the price you first saw to what it received and in what form;
- the group and the outsiders, where the path divides a class;
- a lesson that names the trade that worked, the one that did not, and the piece of work
  that would have told you which was which.

Everything here is hidden until COMMIT. Nothing in it is shown before.

Consequences are drawn on a stream of their own (`ENDING_STREAM`, in procedural.py), so
a DIP's size or a group's share can change without moving a statement or a quote.
"""
from __future__ import annotations

from dataclasses import dataclass

from credit.lme import best_route, permitting_clause

# The in-group / out-group gap in a non-pro-rata transaction, in points: 11-15 (Pari Passu
# estimates; Empire Today 93 against 82, Quest Software 92 against 77). situations/CLAUDE.md,
# Calibration.
GROUP_GAP = (11.0, 15.0)
# The share of a class that signs up: enough to amend (a majority) and rarely everyone.
GROUP_SHARE = (0.52, 0.72)
# New money ranking ahead of every prepetition claim, as a share of enterprise value at
# resolution. Contested and post-LME cases need a real DIP; a prepack usually a small one.
DIP_SHARE = {"freefall": (0.08, 0.16), "double_dip": (0.08, 0.14), "prepack": (0.03, 0.07),
             # A sale case needs liquidity until the auction closes, and the lender that means
             # to buy usually provides it: Fortress's DIP at Red Lobster was then credit bid
             # whole (red-lobster.txt pp. 15-16), Apollo's at Bird assumed as the exit loan
             # (pari-passu-bird-global.txt p. 9).
             "credit_bid": (0.06, 0.12)}
# Which paths divide one class into those who took part and those who did not.
DIVIDING = ("uptier", "dropdown", "nonprorata", "double_dip")


@dataclass
class Group:
    tranche_id: str
    share: float          # of the class, inside the group
    inside: float         # price for the group
    outside: float        # price for those left out


def dip_for(path: str, res_ev: float, erng) -> float:
    lo_hi = DIP_SHARE.get(path)
    if not lo_hi:
        return 0.0
    return float(round(res_ev * float(erng.uniform(*lo_hi)), 0))


def target_class(path: str, tranches, final: dict, fulcrum_id: str):
    """The class a dividing transaction is done to.

    An uptier, a drop-down and a double dip are done by and to the most senior class that is
    impaired: there is nothing to gain from priming lenders who will be paid in full anyway,
    so a sponsor reaches for the first class with value at stake. A non-pro-rata exchange is
    a discounted swap offered to some holders of the class where value breaks. Either way
    the class has to have something to divide: neither paid in full nor wiped out.
    """
    live = [t for t in tranches if 2 < final[t.id] < 99]
    if path == "nonprorata":
        hit = next((t for t in live if t.id == fulcrum_id), None)
        if hit:
            return hit
    if live:
        return live[0]
    # Nothing is partly paid: divide the class with the most room either way.
    return max(tranches, key=lambda t: min(final[t.id], 100 - final[t.id]))


def split(path: str, tranches, final: dict, fulcrum_id: str, erng) -> Group | None:
    """Divide the target class's aggregate recovery between the group and the rest.

    The transaction redivides the pool, it does not enlarge it: the group's share at its
    price plus the rest at theirs is the class's aggregate recovery, which is what the
    waterfall paid. The gap is the cited 11-15 points, narrowed only where the group is
    already at par and cannot be paid more.
    """
    if path not in DIVIDING:
        return None
    t = target_class(path, tranches, final, fulcrum_id)
    agg = final[t.id]
    share = float(erng.uniform(*GROUP_SHARE))
    gap = float(erng.uniform(*GROUP_GAP))
    inside = min(100.0, agg + (1 - share) * gap)
    outside = (agg - share * inside) / (1 - share)
    if outside < 0:
        outside, inside = 0.0, agg / share
    return Group(t.id, round(share, 2), round(inside, 1), round(outside, 1))


# --------------------------------------------------------------------------- the story
def _fmt_px(x: float) -> str:
    return f"{x:.0f}"


def _multiple(final: float, mid: float) -> float:
    return final / mid if mid > 0.5 else 0.0


def _pick(prng, options):
    return options[int(prng.integers(len(options)))]


_STRUCTURE = {"uptier": "uptier", "dropdown": "dropdown", "nonprorata": "exchange",
              "double_dip": "double_dip"}


def _route(path: str, docs) -> str:
    """The route the document left open for this path, as `credit.lme` reads it."""
    r = best_route(docs, _STRUCTURE[path]) if path in _STRUCTURE else None
    return r.route if r else ""


def _a(name: str) -> str:
    return ("an " if name[0] in "AEIOU" else "a ") + name


def _through(path: str, docs) -> str:
    """A sentence naming the carve-out or waiver a dividing transaction went through, if any."""
    r = best_route(docs, _STRUCTURE[path]) if path in _STRUCTURE else None
    if r is None or (r.carve is None and not r.waiver):
        return ""
    if r.carve is not None:
        return (f" The document did carry {_a(r.blocker.spec.name)}, but it had been negotiated with a "
                f"carve-out: {r.carve.text}. {r.carve.why}")
    return (f" The document did carry {_a(r.blocker.spec.name)}, but it was not a sacred right, so the "
            f"same majority waived it first.")


def _transaction(path, name, short, docs, weeks, res_ev, dip, group, tranches, prng,
                 headline="", fulcrum="", cyclical=False, final=None) -> str:
    t0 = tranches[0]
    gt = next((t for t in tranches if group and t.id == group.tranche_id), None)
    forum = docs.forum
    opening = _pick(prng, [
        f"{name} was {headline}.",
        f"When it reached the screen, {name} was {headline}.",
        f"The story of {name} starts as {headline}.",
    ]) if headline else ""
    if path == "recovers" and cyclical:
        body = _pick(prng, [
            f"It did not restructure. Volumes and prices turned over the following quarters, the "
            f"{t0.name} was refinanced at par ahead of its maturity, and every class priced as though "
            f"it would be impaired was paid as though it never was. Nothing about the capital "
            f"structure changed; what changed was the denominator the market had been dividing it by.",
            f"Nothing broke. The cycle turned, the trailing ratios that had frightened the market "
            f"rolled off one quarter at a time, and the {t0.name} was taken out by a refinancing at "
            f"par. The holders who sold at the bottom sold to people who had read the cycle rather "
            f"than the last twelve months.",
            f"The restructuring the prices anticipated never came. {short} refinanced the "
            f"{t0.name} once its market recovered, the junior paper rallied with it, and the only "
            f"losses were taken by holders who had sold the ratio rather than the business.",
        ])
    elif path == "recovers":
        body = _pick(prng, [
            f"It did not restructure. The business was worth more than the claims on it, and once "
            f"lenders could see that, {short} refinanced the {t0.name} at par ahead of its maturity. "
            f"Every class priced as though it would be impaired was paid as though it never was.",
            f"The refinancing the market doubted got done. {short} took the numbers to new lenders, "
            f"the value behind the debt was there to be seen, and the {t0.name} was repaid at par. "
            f"The junior paper followed it up.",
            f"There was no restructuring because there did not need to be one. The prices were "
            f"pricing a default; the enterprise value was not. {short} refinanced, the {t0.name} was "
            f"taken out at par, and the classes below it were paid in full as they fell due.",
        ])
    elif path == "prepack":
        dip_line = _pick(prng, [
            f" A ${dip:,.0f}M debtor-in-possession facility funded the case and was repaid in full "
            f"at exit, ahead of everyone.",
            f" ${dip:,.0f}M of DIP financing kept the lights on for the weeks in court and came out "
            f"first, in full.",
        ]) if dip else ""
        body = _pick(prng, [
            f"It filed in {forum} with a restructuring support agreement already signed and a plan "
            f"already solicited, and was out of court within weeks.{dip_line} The plan handed the "
            f"business to the {fulcrum}, the class where value ran out, reinstated or repaid what "
            f"sat above it, and left almost nothing for what sat below.",
            f"The holders of the {fulcrum} organised early, hired counsel and a banker, and "
            f"negotiated the plan before anyone filed. When {short} did file, in {forum}, the votes "
            f"were already counted.{dip_line} Everything senior to them was left whole; everything "
            f"junior was offered warrants or nothing.",
            f"There was no fight. The sponsor conceded the equity, the {fulcrum} agreed to take the "
            f"company in exchange for its claim, and a prepackaged plan went through {forum} in the "
            f"time it takes to solicit votes.{dip_line} A consensual case costs a fraction of a "
            f"contested one, and the saving went to the class that owned the result.",
        ])
    elif path == "freefall":
        body = _pick(prng, [
            f"It filed in {forum} without a deal. The case ran for months, each side's valuation "
            f"expert defending a number that suited the class paying them, and a ${dip:,.0f}M DIP "
            f"sat ahead of every claim from the first day. By the time the judge settled on a value "
            f"the professionals had been paid out of it, and the juniors had paid for most of the "
            f"argument they lost.",
            f"A missed payment forced the filing before any plan existed. {short} went into {forum} "
            f"on a ${dip:,.0f}M DIP, the creditors' committee and the {fulcrum} hired rival experts, "
            f"and the valuation hearing became the case. Every month of it was paid for out of the "
            f"estate.",
            f"Nobody could agree on what {short} was worth, so a court decided. The filing in {forum} "
            f"came with a ${dip:,.0f}M DIP and no support agreement, the plan went through three "
            f"versions, and the final one was settled at mediation after the costs had already done "
            f"their damage.",
        ])
    elif path == "uptier" and _route(path, docs) == "uptier.waterfall":
        quote = docs.sacred_rights_quote.strip().rstrip(".")
        body = _pick(prng, [
            f"Subordination was a sacred right: the document said \"{quote}\". So nothing was "
            f"subordinated to other debt. Lenders holding {group.share:.0%} of the {gt.name} and the "
            f"sponsor rewrote the payment waterfall inside the agreement instead, with "
            f"{docs.required_lenders:.1%} of the class, and took a first-out tranche ahead of the "
            f"{1 - group.share:.0%} they had not asked. No clause protected the waterfall. The "
            f"lenders left behind sued in {forum}.",
            f"The sponsor needed {docs.required_lenders:.1%} of the {gt.name} and found "
            f"{group.share:.0%}. The sacred rights, \"{quote}\", stopped priming debt under another "
            f"agreement, so the group primed the minority under this one: an amendment to the "
            f"waterfall made their loans first-out and left the rest last-out. The minority went to "
            f"court in {forum}.",
            f"It was NYDJ again. The document read \"{quote}\", which guarded against "
            f"subordination to other indebtedness and said nothing of the order of payment within "
            f"the facility. A group of {group.share:.0%} of the {gt.name} amended that order, put "
            f"its own loans first, and left the rest behind them. The lenders left out sued in "
            f"{forum}.",
        ])
    elif path == "uptier" and _route(path, docs) == "uptier.extend_exchange":
        # quest-software-lme.txt [p. 10], [p. 11]: extend first, so the participants are a class
        # of their own, then exchange that class pro rata into priming debt.
        quote = docs.sacred_rights_quote.strip().rstrip(".")
        body = _pick(prng, [
            f"The sponsor did not amend the sharing provision; it did not have to. It offered the "
            f"{gt.name} lenders a longer maturity, and the {group.share:.0%} who took it became a "
            f"class of their own. That class was then exchanged, pro rata within itself, into new "
            f"super-priority debt. Sharing bound only lenders of the same class, so the "
            f"{1 - group.share:.0%} who had not extended had no share in the exchange and were left "
            f"behind it. The sacred rights read \"{quote}\", and that was all the priming had to clear. "
            f"The lenders left behind sued in {forum}, without the Serta argument to make.",
            f"It was an extend-and-exchange, the form uptiers took after the Fifth Circuit's Serta "
            f"ruling. Step one: {group.share:.0%} of the {gt.name} agreed to extend their maturity, "
            f"which split them from the rest. Step two: the extended loans were swapped for priority "
            f"debt, offered pro rata to every extended holder. The sacred rights read \"{quote}\"; "
            f"the priority was tested against those words and nothing else. Nothing was bought in the open market "
            f"and no sharing clause was rewritten, which is what made it hard to challenge in "
            f"{forum}.",
            f"Two steps, each permitted on its own words. A group holding {group.share:.0%} of the "
            f"{gt.name} accepted a maturity extension and so stood in a new class; that class "
            f"exchanged into super-priority paper on equal terms among its members. The "
            f"{1 - group.share:.0%} outside it kept the original loan, now behind the new debt, under "
            f"sacred rights that read \"{quote}\". They took the fight to {forum}.",
        ])
    elif path == "uptier":
        quote = docs.sacred_rights_quote.strip().rstrip(".")
        body = _pick(prng, [
            f"Lenders holding {group.share:.0%} of the {gt.name} signed an amendment with the "
            f"sponsor. The required-lender threshold was {docs.required_lenders:.1%}, and "
            f"subordination was not a sacred right: the document said \"{quote}\". That was "
            f"enough. The majority exchanged into new super-priority paper and the "
            f"{1 - group.share:.0%} who were not asked kept the old loan, now behind it. The "
            f"excluded lenders sued in {forum}; the litigation took longer than the transaction and "
            f"changed less.",
            f"The sponsor needed {docs.required_lenders:.1%} of the {gt.name} to amend, and found "
            f"{group.share:.0%}. Because the document read \"{quote}\", subordinating the rest needed "
            f"no more than that. Overnight the group held new priority debt and the minority held a "
            f"loan that had been first lien the evening before. The minority went to court in "
            f"{forum}.",
            f"It began as a refinancing proposal and ended as an uptier. A group of "
            f"{group.share:.0%} of the {gt.name} took new money and new seniority in exchange for "
            f"their consent; the language that allowed it, \"{quote}\", had been in the credit "
            f"agreement since the day it was signed. The lenders left behind sued in {forum}.",
        ])
    elif path == "dropdown" and _route(path, docs) == "dropdown.nonguarantor":
        body = _pick(prng, [
            f"The document kept the assets out of an unrestricted subsidiary, so they went "
            f"to a non-guarantor restricted subsidiary instead, which the document let {short} fund "
            f"without limit. The subsidiary borrowed against them from a group holding "
            f"{group.share:.0%} of the {gt.name}; the guarantors' lenders had a claim on a smaller "
            f"estate than the one they had lent to.",
            f"The assets never left the restricted group, which is why the blocker did not catch "
            f"them. They moved to a subsidiary that guaranteed nothing, and a group holding "
            f"{group.share:.0%} of the {gt.name} lent against them there. No vote was needed, so "
            f"none was held.",
            f"Pluralsight had shown the way. {short}'s document kept its best assets out of an "
            f"unrestricted subsidiary and said nothing of a non-guarantor one, so that is "
            f"where they went. The new lenders, {group.share:.0%} of the {gt.name}, got first claim "
            f"on what had moved; the rest were left with what had not, and the {forum} courts were "
            f"never asked to undo it in time to matter.",
        ])
    elif path == "dropdown" and _route(path, docs) == "dropdown.release":
        body = _pick(prng, [
            f"{short} sold a minority stake in its most valuable guarantor to an affiliate, through "
            f"the ${docs.unrestricted_basket:,.0f}M basket. The subsidiary was no longer wholly "
            f"owned, so its guarantee and its collateral fell away, and it borrowed against its "
            f"assets from a group holding {group.share:.0%} of the {gt.name}.",
            f"It was the Chewy move. A minority stake changed hands, the guarantor stopped being "
            f"wholly owned, and the document released it on those words alone. A group holding "
            f"{group.share:.0%} of the {gt.name} financed the freed subsidiary. No vote was needed, "
            f"so none was held.",
            f"Nobody amended anything. The document released a guarantor once it ceased to be wholly "
            f"owned, so {short} made sure one did. The freed subsidiary's lenders, "
            f"{group.share:.0%} of the {gt.name}, got first claim on its assets; the rest were left "
            f"with what had not moved, and the {forum} courts were never asked to undo it in time "
            f"to matter.",
        ])
    elif path == "dropdown":
        body = _pick(prng, [
            f"It designated the subsidiary holding its most valuable assets as unrestricted, using "
            f"the ${docs.unrestricted_basket:,.0f}M investment basket and a trapdoor that let a "
            f"non-guarantor pass the assets on. The new subsidiary borrowed against them from a "
            f"group holding {group.share:.0%} of the {gt.name}. The lenders left at the parent had a "
            f"claim on a smaller estate than the one they had lent to.",
            f"The assets moved first and the announcement came after. Through a "
            f"${docs.unrestricted_basket:,.0f}M basket and a non-guarantor subsidiary, the most "
            f"valuable part of {short} ended up outside the lenders' collateral, financed by a group "
            f"holding {group.share:.0%} of the {gt.name}. No vote was needed, so none was held.",
            f"Nobody amended anything. The document already allowed {short} to invest "
            f"${docs.unrestricted_basket:,.0f}M into an unrestricted subsidiary and to route assets "
            f"there through a non-guarantor, and it did both. The new subsidiary's lenders, "
            f"{group.share:.0%} of the {gt.name}, got first claim on what had moved; the rest were "
            f"left with what had not. The {forum} courts were never asked to undo it in time to matter.",
        ])
    elif path == "nonprorata":
        quote = docs.repurchase_quote.strip().rstrip(".")
        body = _pick(prng, [
            f"It bought back its {gt.name} at a discount, but not from everyone. The document "
            f"allowed it: \"{quote}\". Holders of {group.share:.0%} of the class exchanged into new "
            f"paper ranking ahead of the old; the rest were not offered the exchange and kept the "
            f"old {gt.name}, now behind the paper their former peers had taken. Whether that "
            f"language reaches a privately negotiated exchange is what courts in {forum} have been "
            f"asked since Serta and Mitel.",
            f"The exchange offer went to the holders who had organised, {group.share:.0%} of the "
            f"{gt.name}, and to nobody else. The repurchase clause read \"{quote}\", and {short}'s "
            f"counsel read it as permission. The holders left out learned about it from the press "
            f"release and found themselves behind new paper they had never been offered.",
            f"A discounted exchange closed one weekend with {group.share:.0%} of the {gt.name}. "
            f"The rest of the class was not in the room, and the document, \"{quote}\", did not "
            f"require that they be. Litigation followed in {forum}, on the question every such "
            f"exchange now raises: what the words \"purchase\" and \"open market\" actually reach.",
        ])
    elif path == "double_dip":
        body = _pick(prng, [
            f"A group holding {group.share:.0%} of the {gt.name} lent new money to a finance "
            f"subsidiary, which on-lent it to the parent under an intercompany loan the document did "
            f"not cap. The new money held two claims on one estate: a guarantee, and the "
            f"intercompany loan. It bought time, about as much as the record says such financings "
            f"buy, and then {short} filed in {forum} anyway, with a ${dip:,.0f}M DIP ahead of "
            f"everything and the double-dip lenders first in line behind it.",
            f"The liability management exercise had already happened: a double dip, with "
            f"{group.share:.0%} of the {gt.name} lending through a finance subsidiary and claiming "
            f"twice. What followed was the part the record predicts. Liquidity ran down, the "
            f"company filed in {forum} on a ${dip:,.0f}M DIP, and the new money's two claims met "
            f"the old lenders' one.",
            f"Two claims on one estate is the whole of a double dip, and {short} showed what that "
            f"means in court. The group, {group.share:.0%} of the {gt.name}, held a guarantee and an "
            f"uncapped intercompany loan; when the company filed in {forum}, behind a ${dip:,.0f}M "
            f"DIP, they were paid on both and everyone else on one.",
        ])
    elif path == "credit_bid":
        bt = next(t for t in tranches if final[t.id] < 99)
        bid = bt.amount * final[bt.id] / 100
        ahead = [t.name for t in tranches if final[t.id] >= 99]
        behind = [t for t in tranches if t.rank > bt.rank or (t.rank == bt.rank and t.id != bt.id)]
        left = sum(t.amount * final[t.id] / 100 for t in behind)
        leftover = (" No class stood behind it." if not behind else
                    " Every class behind it was left with whatever the price left over, which was "
                    "nothing." if left < 0.5 else
                    f" Every class behind it shared what the price left over, ${left:,.0f}M between "
                    f"them on ${sum(t.amount for t in behind):,.0f}M of claims.")
        paid = (f" The {', the '.join(ahead)} ahead of it had to be paid in cash out of the price, "
                f"and was." if ahead else "")
        dip_line = (f" The same lenders had provided the ${dip:,.0f}M DIP that kept {short} open "
                    f"until the auction, and it was rolled into their bid."
                    if dip else "")
        body = _pick(prng, [
            f"It filed in {forum} with one purpose: to sell the business under Section 363. The "
            f"holders of the {bt.name} signed up as stalking horse, bidding their ${bt.amount:,.0f}M "
            f"claim at face rather than cash, which the document let the Required Lenders direct "
            f"the agent to do. No outside buyer came near the bid, and the court approved a sale "
            f"free and clear of every lien and claim at ${res_ev:,.0f}M of enterprise value.{paid}"
            f"{dip_line} The {bt.name} used ${bid:,.0f}M of its claim to pay and took the company."
            f"{leftover}",
            f"This was a loan-to-own. The holders of the {bt.name} let the company run down its "
            f"liquidity, then took it into {forum} on a sale timetable with themselves as the "
            f"stalking horse.{dip_line} Their bid was their claim: ${bid:,.0f}M of the "
            f"${bt.amount:,.0f}M they were owed, counted at face, so their own capital at risk was "
            f"whatever they had paid for the paper. The auction drew no competing bid above "
            f"${res_ev:,.0f}M, the sale closed free and clear,{paid and ' the classes ahead of them were paid in cash,'} "
            f"and the juniors argued, as juniors always do, that a quick sale had been a cheap one.",
            f"{short} went into {forum} and was sold rather than reorganised. Under Section 363 the "
            f"business could be bought free and clear of its liabilities, and under Section 363(k) "
            f"the {bt.name} could pay with its own claim instead of cash.{dip_line} The auction "
            f"opened with that credit bid and closed with it: ${bid:,.0f}M of claim for the "
            f"business, at ${res_ev:,.0f}M of enterprise value.{paid} The lenders became the "
            f"owners, and the unsecured creditors were left to argue that the sale had been a plan "
            f"in all but name.",
        ])
    else:
        raise KeyError(path)
    return f"{opening} {body}{_through(path, docs)}".strip()


def _value(res_ev, true_ev, market_ev, admin, dip, fulcrum, break_turns, honest, reported, adjusted,
           path="", debt=0.0, cash=0.0, equity_value=0.0) -> str:
    gap = (true_ev - market_ev) / max(market_ev, 1)
    read = (f"The market had priced the business at about ${market_ev:,.0f}M of enterprise value, "
            f"{gap:.0%} below what it was worth." if gap > 0.08 else
            f"The market had priced the business at about ${market_ev:,.0f}M of enterprise value, "
            f"{-gap:.0%} more than it was worth." if gap < -0.08 else
            f"The market had priced the business at about ${market_ev:,.0f}M, roughly what it was "
            f"worth; the return here came from the structure, not the valuation.")
    if path == "recovers":
        cushion = res_ev + cash - debt
        return (f"The business proved to be worth about ${res_ev:,.0f}M. "
                f"{read} Against ${debt:,.0f}M of claims, that left about ${cushion:,.0f}M of value "
                f"beneath the debt, a cushion the trailing figures had hidden. On honest EBITDA of "
                f"${honest:,.0f}M (management reported ${adjusted:,.0f}M adjusted, and "
                f"${reported:,.0f}M before add-backs) the debt was {debt / max(honest, 1):.1f} turns, "
                f"covered by the value with room to spare. The equity, which the market "
                f"had priced for a restructuring, was worth about ${equity_value:,.0f}M at the end.")
    ahead = f"${admin:,.0f}M of administrative and professional costs"
    if dip:
        ahead += f" and the ${dip:,.0f}M DIP"
    return (f"Enterprise value at resolution was ${res_ev:,.0f}M, with {ahead} ahead of every "
            f"prepetition creditor. {read} On honest EBITDA of ${honest:,.0f}M (management reported "
            f"${adjusted:,.0f}M adjusted, and ${reported:,.0f}M before add-backs) value ran out "
            f"{break_turns:.1f} turns into the debt, in the {fulcrum}.")


def _flow(form: str, a: float) -> str:
    if form.startswith("Cancelled"):
        return "cancelled with no distribution"
    if form.startswith("Reinstated"):
        return f"${a:,.0f}M reinstated or repaid in cash"
    if form.startswith("Unaffected"):
        return f"untouched, ${a:,.0f}M paid at par"
    if form.startswith("Left in place"):
        return (f"left in place behind the new debt, worth ${a:,.0f}M" if a > 0.5 else
                "left in place behind the new debt, and worth nothing")
    if form.startswith("The business"):
        return f"the business, paid for with ${a:,.0f}M of its claim bid at face"
    if form.startswith("Repaid in cash"):
        return f"${a:,.0f}M repaid in cash from the sale"
    if form.startswith("Cash left"):
        return f"${a:,.0f}M of cash left over from the sale"
    if form.startswith("New priority"):
        return f"${a:,.0f}M of new priority debt for the group"
    if form.startswith("Old paper"):
        return f"${a:,.0f}M for the holders left behind it"
    return f"${a:,.0f}M of {form.lower()}"


def _classes(path, tranches, final, flows, group) -> str:
    lines = []
    got = {}
    for label, form, amt in flows:
        got.setdefault(label, []).append((form, amt))
    for t in tranches:
        f = final[t.id]
        forms = got.get(t.name, [])
        if path == "recovers":
            how = "refinanced or paid at par" if f >= 99 else "back towards par"
        elif not forms:
            how = "reinstated"
        else:
            how = " and ".join(_flow(form, a) for form, a in forms)
        # The anchor, not the screen's price: the screen marks it to the cycle of the day,
        # so "when it reached your screen" was up to seven points wrong on some names.
        line = (f"The {t.name}, quoted at {_fmt_px(t.mid)} before the credit cycle moved it, "
                f"finished at "
                f"{_fmt_px(f)}: {how}.")
        if group and t.id == group.tranche_id:
            line += (f" Inside the group it was worth {_fmt_px(group.inside)}; outside it, "
                     f"{_fmt_px(group.outside)}.")
        lines.append(line)
    return " ".join(lines)


def narrative(*, name, path, docs, weeks, res_ev, true_ev, market_ev, admin, dip, tranches,
              final, flows, group, fulcrum_name, break_turns, honest, reported, adjusted,
              prng, headline="", debt=0.0, cash=0.0, equity_value=0.0, cyclical=False) -> str:
    short = name.split()[0]
    return "\n\n".join([
        _transaction(path, name, short, docs, weeks, res_ev, dip, group, tranches, prng,
                     headline=headline, fulcrum=fulcrum_name, cyclical=cyclical, final=final),
        _value(res_ev, true_ev, market_ev, admin, dip, fulcrum_name, break_turns, honest,
               reported, adjusted, path=path, debt=debt, cash=cash, equity_value=equity_value),
        _classes(path, tranches, final, flows, group),
    ])


# --------------------------------------------------------------------------- the lesson
_PATH_LESSON = {
    "recovers_cyclical": [
        "Distressed is not defaulted. A business at the bottom of its cycle produces ratios that "
        "look like a default, and the market prices the ratio.",
        "Trailing EBITDA is the wrong denominator at a trough. The work was to normalise the cycle, "
        "and the market had not.",
        "A recovery instrument that turns out to be a yield instrument is the best trade in credit, "
        "and it is only available to whoever looked past the last twelve months.",
    ],
    "recovers": [
        "Distressed is not defaulted. A price that implies a restructuring is a view about value, "
        "and the view can be wrong.",
        "A liquidity problem is not a solvency problem when the value is there. The market priced "
        "the maturity; the work priced the business.",
        "When the enterprise value covers the debt, someone will refinance it. The question was "
        "only whether the value was really there.",
    ],
    "prepack": [
        "A consensual deal preserves value, and the class where value breaks owns the result.",
        "Find the fulcrum and you have found the new owners. In a prepack that is nearly the whole "
        "of the analysis.",
        "The cheapest restructuring is the one agreed before filing, and the saving goes to the "
        "class that ends up with the equity.",
    ],
    "freefall": [
        "Costs and new money are senior to you. In a contested case they come out of the impaired "
        "classes before anyone argues about value.",
        "A fight is paid for by the estate, which means by the classes still waiting to be paid. "
        "The absence of a deal is itself a price.",
        "In a contested case the valuation is an argument, and the argument is expensive. Every "
        "month in court is a month of fees ahead of you.",
    ],
    "uptier": [
        "The document overrides the credit work. Being right about the business does not help if a "
        "majority of your own class can move ahead of you.",
        "Read the amendment provisions before the financials. A first lien that a majority can "
        "subordinate is a first lien in name only.",
        "The pool did not grow. An uptier only decides who stands first in it, and that is decided "
        "by who signs.",
    ],
    "dropdown": [
        "Analyse the estate, not the company. A trapdoor and a basket let value leave the entity you "
        "lent to, and nobody had to vote.",
        "Collateral is only collateral while it stays in the box. The covenants decide whether it can "
        "walk out.",
        "A blocker is worth points. Its absence is a free option for the sponsor, exercised at your "
        "expense.",
    ],
    "nonprorata": [
        "Being in the room is part of the return. The same instrument paid two prices, depending on "
        "which side of the signature page you were on.",
        "Pro rata is a protection you have only if the document says so. Here it did not.",
        "Organise early. The holders who were in the group were paid for being there; the rest were "
        "paid for the paper alone.",
    ],
    "credit_bid": [
        "A secured claim is a currency in a sale. Bid at face, it buys the business for whoever "
        "holds it, whatever they paid for the paper.",
        "Loan-to-own is a trade in the fulcrum security. The class that can credit bid decides who "
        "owns the company, and everything behind it is left with what the price leaves.",
        "A 363 sale needs no vote. The juniors who were waiting for a plan to negotiate found "
        "that the business had been sold before there was one.",
    ],
    "double_dip": [
        "Liability management mostly buys time. On the record 40 per cent of these companies file "
        "within a year and 71 per cent within three.",
        "New money that can claim twice will be paid twice, and the old lenders pay for the second "
        "claim.",
        "An LME that does not fix the business only rearranges who loses when it fails, and it "
        "usually fails within two years.",
    ],
}


def lesson(*, path, tranches, final, equity_mid, equity_final, docs, group, fulcrum_name,
           honest, adjusted, true_ev, market_ev, prng, cyclical=False) -> str:
    rows = [(t.name, t.mid, final[t.id]) for t in tranches]
    if equity_mid > 0:
        rows.append(("equity", equity_mid, equity_final))
    priced = [(n, m, f, _multiple(f, m)) for n, m, f in rows if m >= 3]
    best = max(priced, key=lambda r: r[3])
    worst = min(priced, key=lambda r: r[3])
    if best[3] >= 1:
        trade = (f"The trade was the {best[0]}: bought at {_fmt_px(best[1])}, it returned "
                 f"{best[2]:.0f}, {best[3]:.2f} times the money before carry.")
    else:
        trade = _pick(prng, [
            f"No long on this screen made money. The least bad was the {best[0]}, bought at "
            f"{_fmt_px(best[1])} and finishing at {best[2]:.0f}; the job was to pass or to be short.",
            f"Every class was priced above what it recovered. The {best[0]} came closest, "
            f"{_fmt_px(best[1])} in and {best[2]:.0f} out, which is a loss before carry.",
            f"There was no long here. Even the {best[0]}, the best of the stack, went from "
            f"{_fmt_px(best[1])} to {best[2]:.0f}: the discipline was the trade not taken.",
        ])
    if worst[0] != best[0]:
        if worst[3] < 0.8:
            trade += (f" The {worst[0]} at {_fmt_px(worst[1])} was the short: it finished at "
                      f"{worst[2]:.0f}.")
        else:
            trade += (f" The {worst[0]} at {_fmt_px(worst[1])} was the weakest long on the screen, "
                      f"finishing at {worst[2]:.0f}.")
    gap = (true_ev - market_ev) / max(market_ev, 1)
    addbacks = adjusted - honest
    work = [f"Step 3(a) would have taken ${addbacks:,.0f}M of management's add-backs off before "
            f"anything was valued" if addbacks > 1 else
            "The add-backs were small, so the EBITDA was close to what it said"]
    if abs(gap) > 0.08:
        work.append(f"a valuation on that figure would have put the business {abs(gap):.0%} "
                    f"{'above' if gap > 0 else 'below'} the market's number")
    if path in ("uptier", "dropdown", "nonprorata", "double_dip"):
        clause = permitting_clause(path, docs)
        work.append(f"and Step 6 would have found {clause} before the trade, not after it")
    elif path == "credit_bid":
        work.append(f"and Step 6 would have found an agent able to credit bid for a secured "
                    f"{fulcrum_name} where value broke: the class that would take the keys in a sale")
    elif path == "freefall":
        work.append("and the absence of any support agreement was the tell that this would be fought")
    elif path == "recovers":
        work.append("and a mid-cycle EBITDA, not the trailing one, would have shown the debt was covered "
                    "all the way down" if cyclical else
                    "and a valuation on honest EBITDA would have shown the debt was covered all the "
                    "way down")
    else:
        work.append(f"and the waterfall at that value says the {fulcrum_name} owns the company")
    group_line = ""
    if group:
        group_line = (f" Joining the group was worth {group.inside - group.outside:.0f} points on the "
                      f"same paper.")
    key = "recovers_cyclical" if path == "recovers" and cyclical else path
    return (f"{_pick(prng, _PATH_LESSON[key])}\n\n{trade}{group_line}\n\n"
            f"{work[0]}, {', '.join(work[1:-1]) + ', ' if len(work) > 2 else ''}{work[-1]}.")
