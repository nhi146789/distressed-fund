"""Drill two: the recovery waterfall.

The distressed-specific model. Three things separate a real waterfall from a stack of
subtraction: administrative costs come out before anybody, a secured claim is only
secured up to its collateral and the rest rejoins the unsecured pool as a deficiency
claim, and the fulcrum is wherever value happens to break — which moves.
"""
from __future__ import annotations

from openpyxl import Workbook

from drills.core import Check, Drill, blank, given, label, layout, near, note, title

SHEET = "Waterfall"
COL_CLAIM, COL_RANK, COL_AMT, COL_SEC, COL_PAID, COL_PCT = 1, 2, 3, 4, 5, 6
R = {"inputs": 4, "ev": 5, "cash": 6, "admin_pct": 7, "admin": 8, "coll": 9, "distrib": 10,
     "table": 13, "first": 14}
SECURED_SHARE = 0.92


def _claims(s):
    out = []
    if s.abl_drawn:
        out.append(("ABL revolver", 1, float(s.abl_drawn), True))
    for t in sorted(s.tranches, key=lambda x: x.rank):
        out.append((t.name, t.rank, float(t.amount), bool(t.secured)))
    if s.trade_claims:
        out.append(("Trade and other unsecured", 5, float(s.trade_claims), False))
    return out


def build(s) -> Workbook:
    wb = Workbook()
    ws = wb.active
    ws.title = SHEET
    layout(ws, {1: 34, 2: 7, 3: 13, 4: 9, 5: 13, 6: 12})
    cl = _claims(s)
    ev = round(float(s.hidden.ev_at_resolution) * 0.92, 0)     # a value to test, not the answer

    title(ws, 1, f"{s.name.upper()} — RECOVERY WATERFALL", 6)
    note(ws, 2, "All figures $M. Blue is given, yellow is yours. Build with formulas.")

    title(ws, R["inputs"], "INPUTS", 6)
    for key, text, val, fmt in [
        ("ev", "Enterprise value at resolution", ev, "#,##0"),
        ("cash", "Cash on the balance sheet", float(max(s.years[-1].cash, 0)), "#,##0"),
        ("admin_pct", "Administrative and professional costs, % of EV", 0.06, "0.0%"),
        ("coll", "Collateral value as a share of EV", SECURED_SHARE, "0%"),
    ]:
        label(ws, R[key], text)
        given(ws, R[key], 3, val, fmt)
    label(ws, R["admin"], "Administrative costs", bold=False)
    blank(ws, R["admin"], 3)
    label(ws, R["distrib"], "Value available to creditors", bold=True)
    blank(ws, R["distrib"], 3)
    note(ws, 11, "Administrative costs rank ahead of every creditor. In a contested case "
                 "they run 5 to 8 per cent of enterprise value.")

    title(ws, R["table"], "THE WATERFALL", 6)
    for col, head in [(COL_CLAIM, "CLAIM"), (COL_RANK, "RANK"), (COL_AMT, "AMOUNT"),
                      (COL_SEC, "SECURED"), (COL_PAID, "RECOVERS"), (COL_PCT, "%")]:
        ws.cell(row=R["table"], column=col, value=head)
    for i, (name, rank, amt, sec) in enumerate(cl):
        r = R["first"] + i
        label(ws, r, name)
        given(ws, r, COL_RANK, rank, "0")
        given(ws, r, COL_AMT, amt, "#,##0")
        given(ws, r, COL_SEC, "yes" if sec else "no", "@")
        blank(ws, r, COL_PAID)
        blank(ws, r, COL_PCT, "0%")
    last = R["first"] + len(cl)
    label(ws, last, "Total distributed", bold=True)
    blank(ws, last, COL_PAID)
    label(ws, last + 2, "Which claim is the fulcrum?  (type its name)")
    blank(ws, last + 2, 3, "@")
    label(ws, last + 3, "Breakeven EV for the fulcrum to be made whole")
    blank(ws, last + 3, 3)
    note(ws, last + 5, "A secured claim is secured only up to its collateral. Whatever is "
                       "left over is a deficiency claim and ranks with the unsecured.")
    note(ws, last + 6, "The fulcrum is the most senior claim that is not paid in full. It "
                       "is where the equity of the reorganised company goes.")
    shared = sorted({rk for _n, rk, _a, sec in cl if sec
                     and sum(1 for _m, r2, _b, s2 in cl if s2 and r2 == rk) > 1})
    if shared:
        note(ws, last + 7, f"Secured claims that share rank {shared[0]} are paid in the order "
                           "listed, the first in full before the next: here the documents "
                           "put the first one ahead. Unsecured claims of one rank share "
                           "pari passu.")
    return wb


NO_FULCRUM = "<none>"
_NONE_WORDS = {"none", "equity", "no fulcrum", "n/a", "na", "nothing", "no one", "-"}


def _words(text: str) -> list[str]:
    return [w for w in "".join(ch if ch.isalnum() or ch in ".%" else " "
                               for ch in text.lower()).split() if w]


def _which_claim(said: str, names: list[str]) -> str | None:
    """The one claim an answer identifies, NO_FULCRUM, or None if it is not one claim.

    It used to be a substring test either way round, so a single letter that appears in
    the right name scored the mark. An answer now has to point at exactly one claim: its
    full name, two or more of its whole words, or its initials ("TLB").
    """
    s = said.strip().lower()
    if s in _NONE_WORDS:
        return NO_FULCRUM
    sw = _words(said)
    hits = []
    for n in names:
        nw = _words(n)
        initials = "".join(w[0] for w in nw)
        if (sw == nw or (len(sw) >= 2 and all(w in nw for w in sw))
                or (len(sw) == 1 and len(sw[0]) >= 2 and sw[0] == initials)):
            hits.append(n)
    return hits[0] if len(hits) == 1 else None


def _expected(s, ev, cash, admin_pct, coll_share):
    """The same arithmetic the engine runs, so the grade is reproducible, not asserted."""
    from credit.recovery import Claim, waterfall
    claims = [Claim(n, rk, amt, sec, subordinated=rk >= 6) for n, rk, amt, sec in _claims(s)]
    return waterfall(ev, cash, claims, admin_costs=admin_pct * ev,
                     secured_collateral_share=coll_share)


def checks(s) -> list[Check]:
    cl = _claims(s)
    rows = [R["first"] + i for i in range(len(cl))]
    last = R["first"] + len(cl)

    def _ctx(g):
        ev = g.v(R["ev"], 3)
        cash = g.v(R["cash"], 3)
        pct = g.v(R["admin_pct"], 3)
        coll = g.v(R["coll"], 3) or SECURED_SHARE
        return ev, cash, pct, coll

    def admin(g):
        ev, _, pct, _ = _ctx(g)
        a = g.v(R["admin"], 3)
        if a is None:
            return False, "administrative costs are empty"
        return near(abs(a), ev * pct, 0.01), (
            "administrative costs taken off the top" if near(abs(a), ev * pct, 0.01)
            else f"expected {ev * pct:,.0f}")

    def distributable(g):
        ev, cash, pct, _ = _ctx(g)
        d = g.v(R["distrib"], 3)
        if d is None:
            return False, "value available is empty"
        want = ev + cash - ev * pct
        return near(d, want, 0.01), ("ties" if near(d, want, 0.01) else f"expected {want:,.0f}")

    def conserved(g):
        """Nothing may be distributed that the estate does not hold."""
        tot = g.v(last, COL_PAID)
        paid = [g.v(r, COL_PAID) for r in rows]
        if tot is None or any(p is None for p in paid):
            return False, "the waterfall is not filled in"
        if not near(tot, sum(paid)):
            return False, "the total does not equal the column above it"
        ev, cash, pct, _ = _ctx(g)
        avail = ev + cash - ev * pct
        claims_total = sum(a for _, _, a, _ in cl)
        want = min(avail, claims_total)
        return near(tot, want, 0.015), ("value is conserved" if near(tot, want, 0.015)
                                        else f"{tot:,.0f} distributed against {want:,.0f} available")

    def priority(g):
        """Three things that must hold however the estate breaks.

        Note what is NOT checked here: a secured claim can be short while a junior
        unsecured one is paid, because the secured claim's shortfall drops to unsecured
        rank and shares that pool pari passu. Getting that wrong is the commonest error
        in a hand-built waterfall, and the deficiency check below is where it is caught.
        """
        seen = []
        for r, (name, rank, amt, sec) in zip(rows, cl):
            p = g.v(r, COL_PAID)
            if p is None:
                return False, "the waterfall is not filled in"
            seen.append((rank, name, amt, p, sec))

        over = [n for _rk, n, a, p, _s in seen if p > a + 0.5]
        if over:
            return False, f"{over[0]} is paid more than it is owed"
        neg = [n for _rk, n, _a, p, _s in seen if p < -0.5]
        if neg:
            return False, f"{neg[0]} has a negative recovery"

        # Pari passu: unsecured claims of one rank recover the same percentage. Secured
        # claims that share a rank are paid in the order listed, as `credit.waterfall`
        # pays them (credit/CLAUDE.md, Known limit): on Tamarind the double dip comes
        # first, which is that case's lesson, and demanding equal recoveries there failed
        # the model the engine itself builds.
        by_rank = {}
        for rk, n, a, p, sec in seen:
            if a > 0 and not sec:
                by_rank.setdefault(rk, []).append((n, p / a))
        for rk, members in by_rank.items():
            if len(members) < 2:
                continue
            lo, hi = min(m[1] for m in members), max(m[1] for m in members)
            if hi - lo > 0.02:
                return False, (f"rank {rk} is not pari passu: "
                               f"{members[0][0]} and {members[-1][0]} differ")

        # Strict priority among the unsecured, where no collateral complicates it.
        unsec = sorted([x for x in seen if not x[4]], key=lambda x: x[0])
        for i, (rk_i, n_i, a_i, p_i, _) in enumerate(unsec):
            if p_i < a_i - 0.5:
                for rk_j, n_j, _a, p_j, _ in unsec[i + 1:]:
                    if rk_j > rk_i and p_j > 0.5:
                        return False, f"{n_j} paid while the more senior {n_i} is short"
        return True, "nothing is overpaid, equal ranks are equal, juniors wait"

    def against_engine(g):
        """Every line within a point of the mechanical answer at the same inputs."""
        ev, cash, pct, coll = _ctx(g)
        if ev is None:
            return False, "inputs missing"
        wf = _expected(s, ev, cash, pct, coll).set_index("claim")
        bad = []
        for r, (name, _, _, _) in zip(rows, cl):
            p = g.v(r, COL_PAID)
            if name not in wf.index or p is None:
                bad.append(name); continue
            if not near(p, float(wf.loc[name, "paid"]), 0.02, 1.0):
                bad.append(f"{name} ({p:,.0f} vs {float(wf.loc[name, 'paid']):,.0f})")
        return (not bad, "every line ties" if not bad else "out at " + "; ".join(bad[:2]))

    def deficiency(g):
        """A secured claim short of its collateral rejoins the unsecured pool — which
        shows up as the unsecured recovering less than a naive split would give."""
        ev, cash, pct, coll = _ctx(g)
        if ev is None:
            return False, "inputs missing"
        wf = _expected(s, ev, cash, pct, coll).set_index("claim")
        unsec = [(r, n) for r, (n, _, _, sec) in zip(rows, cl) if not sec]
        if not unsec:
            return True, "no unsecured class in this structure"
        bad = [n for r, n in unsec
               if (p := g.v(r, COL_PAID)) is None or n not in wf.index
               or not near(p, float(wf.loc[n, "paid"]), 0.03, 1.0)]
        return (not bad, "deficiency claims handled" if not bad
                else "the unsecured pool is wrong at " + ", ".join(bad[:2]))

    def percents(g):
        bad = []
        for r, (name, _, amt, _) in zip(rows, cl):
            p, q = g.v(r, COL_PAID), g.v(r, COL_PCT)
            if p is None or q is None or amt <= 0:
                bad.append(name); continue
            if not near(q, p / amt, 0.02, 0.005):
                bad.append(name)
        return (not bad, "recovery percentages tie" if not bad else "wrong at " + ", ".join(bad[:2]))

    def fulcrum(g):
        ev, cash, pct, coll = _ctx(g)
        if ev is None:
            return False, "inputs missing"
        wf = _expected(s, ev, cash, pct, coll)
        truth = wf[wf["fulcrum"]]
        want = str(truth["claim"].iloc[0]) if not truth.empty else ""
        said = str(g.forms.cell(row=last + 2, column=3).value or "").strip()
        if not said:
            return False, "no fulcrum named"
        named = _which_claim(said, [n for n, _, _, _ in cl])
        if not want:
            # Every claim is paid in full. There is no fulcrum, and saying so is the answer.
            ok = named == NO_FULCRUM
            return ok, ("right: every claim is covered, the equity takes the residual"
                        if ok else "every claim is paid in full at this value — "
                                   "there is no fulcrum")
        if named is None:
            return False, (f"{said!r} does not identify one claim. Use its name, or "
                           f"enough of it that only one claim fits")
        ok = named == want
        return ok, ("the fulcrum is right" if ok else f"you said {said!r}")

    def formulas(g):
        hit, n = g.all_built(rows, [COL_PAID, COL_PCT])
        extra = sum(1 for r, c in ((R["admin"], 3), (R["distrib"], 3), (last, COL_PAID))
                    if g.built(r, c))
        hit, n = hit + extra, n + 3
        return (hit / n >= 0.85 if n else False,
                f"{hit} of {n} build cells hold formulas")

    return [
        Check("admin", "Administrative costs come off the top", 8, admin,
              "They rank ahead of every creditor, and in a contested case they take "
              "5 to 8 per cent of enterprise value out of the impaired classes."),
        Check("avail", "Value available to creditors", 8, distributable),
        Check("cons", "Value is conserved", 14, conserved,
              "You cannot distribute more than the estate holds, and you cannot pay a "
              "claim more than it is owed."),
        Check("prio", "Priority and pari passu hold", 16, priority,
              "Nothing is paid more than it is owed, claims of equal rank recover the "
              "same percentage, and a junior unsecured claim waits for a senior one. A "
              "secured claim short of its collateral is the exception: its shortfall "
              "drops to unsecured rank and shares that pool equally."),
        Check("lines", "Every line ties to the mechanical answer", 16, against_engine),
        Check("defic", "Deficiency claims rejoin the unsecured pool", 12, deficiency,
              "A secured claim is secured only up to its collateral. The shortfall is an "
              "unsecured claim and dilutes everyone already in that pool."),
        Check("pct", "Recovery percentages tie", 6, percents),
        Check("fulc", "The fulcrum is identified", 12, fulcrum,
              "The most senior claim not paid in full. It takes the equity of the "
              "reorganised company, and it moves as value moves."),
        Check("built", "It was built, not typed", 18, formulas,
              "A waterfall typed from an answer teaches nothing. The formulas are the "
              "model.", gate=True),
    ]


DRILL = Drill(
    key="wf", name="Recovery waterfall", sheet=SHEET,
    blurb="Distribute the estate by priority. Administrative costs first, then each class "
          "in rank order. A secured claim is secured only to its collateral and the rest "
          "is a deficiency claim. Then say where value breaks.",
    build=build, checks=checks, unlocks="capstruct", minutes=25)
