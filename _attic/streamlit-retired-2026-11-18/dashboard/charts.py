"""The two diagrams that carry the most teaching weight.

`balance_sheet` shows the accounting identity: how the business is funded on the left,
what that capital is invested in on the right, both summing to total assets.

`plan_of_reorganisation` shows what a recovery percentage hides: which NEW securities
each OLD claim actually receives. That mapping is the central mechanic of a
restructuring and the thing a bar chart of recoveries cannot say.
"""
from __future__ import annotations

import plotly.graph_objects as go

from dashboard import theme as th
from dashboard import ui
from situations.model import Situation


def _rgba(hex_colour: str, a: float) -> str:
    h = hex_colour.lstrip("#")
    return f"rgba({int(h[0:2],16)},{int(h[2:4],16)},{int(h[4:6],16)},{a})"


# --------------------------------------------------------------------- balance sheet
def balance_sheet(s: Situation) -> tuple[go.Figure, str]:
    """Funding on the left, assets on the right. Returns the figure and a caption."""
    y = s.ltm
    assets = [("Cash", y.cash), ("Receivables", y.receivables), ("Inventory", y.inventory),
              ("Net PP&E", y.ppe), ("Goodwill & intangibles", y.intangibles)]
    assets = [(n, v) for n, v in assets if v > 0.5]
    total_assets = sum(v for _, v in assets)

    debt = s.total_debt + s.abl_drawn
    other_liab = y.payables + y.lease_liability
    equity = total_assets - debt - other_liab

    funding = [("Debt", debt, th.RED), ("Operating liabilities", other_liab, th.AMBER)]
    if equity > 0.5:
        funding.insert(0, ("Shareholders' equity", equity, th.GREEN))
        note = ("Left is how the business is funded. Right is what that capital is invested in. "
                "Both sides sum to total assets, which is the accounting identity.")
    else:
        # Normal for a levered company at book value, and worth saying out loud.
        note = (f"Left is how the business is funded, right is what it is invested in. Book equity is "
                f"<b>negative ${abs(equity):,.0f}M</b>: the liabilities exceed the assets on the balance "
                f"sheet. That is common after a leveraged buyout and says nothing directly about whether "
                f"the debt is covered, which is a question about <i>enterprise value</i>, not book value. "
                f"The funding side below is shown at the share of assets each claim actually funds.")
        scale = total_assets / max(debt + other_liab, 1e-9)
        funding = [(n, v * scale, c) for n, v, c in funding]

    labels = [n for n, _, _ in funding] + ["Total assets"] + [n for n, _ in assets]
    colours = [c for _, _, c in funding] + [th.ACCENT] + \
              [th.T.rank_colors[i % len(th.T.rank_colors)] for i in range(len(assets))]
    hub = len(funding)
    src = list(range(len(funding))) + [hub] * len(assets)
    dst = [hub] * len(funding) + [hub + 1 + i for i in range(len(assets))]
    val = [v for _, v, _ in funding] + [v for _, v in assets]
    links = [_rgba(c, 0.15) for _, _, c in funding] + \
            [_rgba(th.T.rank_colors[i % len(th.T.rank_colors)], 0.14) for i in range(len(assets))]

    fig = ui.sankey(labels, colours, src, dst, val, links, height=330)
    return fig, note


# --------------------------------------------------------------------- plan of reorganisation
NEW_SECURITY_KIND = {
    "equity": ("New common equity", th.GREEN),
    "debt": ("New debt", th.ACCENT),
    "cash": ("Cash", th.GREEN),
    "warrant": ("Warrants", th.AMBER),
    "cancel": ("Cancelled", th.RED),
}


def _new_colour(name: str) -> str:
    n = name.lower()
    if "cancel" in n:
        return th.RED
    if "warrant" in n:
        return th.AMBER
    if "equity" in n:
        return th.GREEN
    if "cash" in n or "repaid" in n or "paid in full" in n:
        return "#4f8fe8"
    return th.ACCENT


def plan_of_reorganisation(s: Situation, height: int = 400) -> go.Figure | None:
    """Old capital structure on the left, new securities on the right."""
    flows = [(o, n, v) for o, n, v in s.hidden.plan_flows if v > 0.01]
    if not flows:
        return None
    olds, news = [], []
    for o, n, _ in flows:
        if o not in olds:
            olds.append(o)
        if n not in news:
            news.append(n)
    labels = olds + news
    colours = [th.MUTED] * len(olds) + [_new_colour(n) for n in news]
    src = [olds.index(o) for o, _, _ in flows]
    dst = [len(olds) + news.index(n) for _, n, _ in flows]
    val = [v for _, _, v in flows]
    links = [_rgba(_new_colour(n), 0.15) for _, n, _ in flows]
    fig = ui.sankey(labels, colours, src, dst, val, links, height=height)
    return fig


def plan_summary(s: Situation) -> list[dict]:
    """One row per old claim: what it was owed, what it received, and in what form."""
    rows = []
    face = {t.name: t.amount for t in s.tranches}
    face["ABL revolver"] = s.abl_drawn
    face["Trade and other unsecured"] = s.trade_claims
    for t in s.tranches:
        got = [(n, v) for o, n, v in s.hidden.plan_flows if o == t.name]
        total = sum(v for _, v in got)
        rows.append({"claim": t.name, "owed": t.amount, "received": total,
                     "recovery": 100 * total / t.amount if t.amount else 0.0,
                     "form": " + ".join(f"${v:,.0f}M {n.lower()}" for n, v in got) or "nothing",
                     "fulcrum": t.id == s.hidden.fulcrum_id})
    for other in ("ABL revolver", "Trade and other unsecured"):
        got = [(n, v) for o, n, v in s.hidden.plan_flows if o == other]
        if not got:
            continue
        total = sum(v for _, v in got)
        amt = face.get(other, 0.0)
        rows.append({"claim": other, "owed": amt, "received": total,
                     "recovery": 100 * total / amt if amt else 0.0,
                     "form": " + ".join(f"${v:,.0f}M {n.lower()}" for n, v in got),
                     "fulcrum": False})
    return rows
