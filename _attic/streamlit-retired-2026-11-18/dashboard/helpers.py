"""Charts, plain-English explanations and small game rules used by the app."""
from __future__ import annotations

import re

import pandas as pd
import plotly.graph_objects as go

from companies.covenants import headroom, metrics
from credit.recovery import claims_from_structure, waterfall
from dashboard.theme import AMBER, GOLD, GREEN, LINE, MUTED, RANK_COLOR, RED

MONTHS = ["Jan", "Feb", "Mar", "Apr", "May", "Jun", "Jul", "Aug", "Sep", "Oct", "Nov", "Dec"]

KIND_TAG = {"covenant_breach": ("BREACH", RED), "covenant_cured": ("CURED", GREEN), "revolver_draw": ("DRAW", AMBER),
            "refinanced": ("REFI", GREEN), "repaid": ("REPAID", GREEN), "maturity_shortfall": ("PAST DUE", RED),
            "funding_gap": ("CASH GAP", RED), "state_change": ("STATUS", GOLD)}


def date_label(start_year: int, month: int) -> str:
    return f"{MONTHS[month % 12]} {start_year + month // 12}"


def danger(row) -> int:
    d = {"DISTRESSED": 3, "WATCHLIST": 2, "PERFORMING": 1}[row["state"]]
    d += int(row["net_leverage"] > 6) + int(row["runway_months"] < 6) + int(row["headroom"] < 0.10)
    return max(1, min(5, d))


LEVELS = ["Intern", "Analyst", "Associate", "Vice President", "Principal", "Partner", "Managing Partner"]


def level_of(xp: int) -> tuple[int, str, float]:
    lvl = xp // 100
    title = LEVELS[min(lvl, len(LEVELS) - 1)]
    return lvl + 1, title, (xp % 100) / 100


def analyst_note(co, h: pd.DataFrame) -> str:
    """A short plain-English read on the company, built from its real numbers. Returns HTML."""
    m = metrics(co)
    parts = []
    lev_cov = next(c for c in co.covenants if c.kind == "max_net_leverage")
    icr_cov = next(c for c in co.covenants if c.kind == "min_interest_coverage")
    hl, hi = headroom(lev_cov, m), headroom(icr_cov, m)
    parts.append(f"Net leverage is **{m['net_leverage']:.1f}x** against a covenant limit of {lev_cov.threshold:.1f}x "
                 f"({'**breached**' if hl < 0 else f'{hl:.0%} of cushion left'}). "
                 f"Interest coverage is **{m['coverage']:.1f}x** against a floor of {icr_cov.threshold:.1f}x "
                 f"({'**breached**' if hi < 0 else f'{hi:.0%} of cushion left'}).")
    rows = h[h["company_id"] == co.id].sort_values("month")
    if len(rows) > 13:
        e_now, e_then = rows.iloc[-1]["ltm_ebitda"], rows.iloc[-13]["ltm_ebitda"]
        ch = e_now / e_then - 1
        parts.append(f"Earnings are {'up' if ch >= 0 else 'down'} **{abs(ch):.0%}** over the last 12 months.")
    liq = co.cash + co.cs.revolver_availability()
    parts.append(f"Liquidity is **${liq:,.0f}M** (cash ${co.cash:,.0f}M plus ${co.cs.revolver_availability():,.0f}M undrawn on the revolver).")
    nxt = sorted([d for d in co.cs.instruments if (d.balance + d.past_due) > 1e-6 and d.maturity_month > 0], key=lambda d: d.maturity_month)
    past = [d for d in co.cs.instruments if d.past_due > 0.5]
    if past:
        parts.append(f"**{past[0].label} is past due.** This company has missed a repayment.")
    elif nxt:
        d = nxt[0]
        parts.append(f"The next maturity is the {d.label}: ${d.balance:,.0f}M due in month {d.maturity_month}.")
    text = " ".join(parts)
    return re.sub(r"\*\*(.+?)\*\*", r"<b>\1</b>", text)


def debt_tower(co, value: float, title: str | None = None) -> go.Figure:
    """Stacked bar of the debt by seniority, with a line at the value available to creditors."""
    fig = go.Figure()
    for d in co.cs.by_rank():
        amt = d.balance + d.past_due
        if amt < 1e-6:
            continue
        fig.add_bar(x=["Debt"], y=[amt], name=d.label, marker_color=RANK_COLOR[d.rank], width=0.6,
                    text=[f"{d.label}  ${amt:,.0f}M"], textposition="inside", insidetextanchor="middle",
                    textangle=0, constraintext="none", insidetextfont=dict(size=11),
                    hovertemplate=f"{d.label}<br>${amt:,.1f}M<extra></extra>")
    fig.add_hline(y=value, line_color=GOLD, line_width=3, line_dash="dash")
    fig.update_layout(barmode="stack", height=440, showlegend=False, margin=dict(l=10, r=10, t=62, b=10),
                      template="plotly_dark", paper_bgcolor="rgba(0,0,0,0)", plot_bgcolor="rgba(0,0,0,0)",
                      yaxis=dict(title="$M", gridcolor=LINE), xaxis=dict(visible=False, range=[-0.55, 0.55]),
                      title=dict(text=(f"{title}<br>" if title else "")
                                 + f'<span style="color:{GOLD};font-size:12px">╌╌ gold line = value available to creditors, ${value:,.0f}M</span>',
                                 font=dict(size=14), x=0, xanchor="left"))
    return fig


PLOT = {"displayModeBar": False}


def line_chart(df: pd.DataFrame, x: str, ys: list[tuple[str, str, str]], title: str, hline: float | None = None,
               hline_label: str = "", height: int = 260) -> go.Figure:
    fig = go.Figure()
    for col, name, color in ys:
        fig.add_scatter(x=df[x], y=df[col], name=name, mode="lines", line=dict(color=color, width=2.4))
    if hline is not None:
        fig.add_hline(y=hline, line_color=RED, line_dash="dot", annotation_text=hline_label, annotation_font_color=RED)
    fig.update_layout(height=height, margin=dict(l=10, r=10, t=40, b=10), title=dict(text=title, font=dict(size=14)),
                      template="plotly_dark", paper_bgcolor="rgba(0,0,0,0)", plot_bgcolor="rgba(0,0,0,0)",
                      xaxis=dict(title="Month", gridcolor=LINE), yaxis=dict(gridcolor=LINE), legend=dict(orientation="h", y=-0.25))
    return fig


def recovery_chart(wf: pd.DataFrame) -> go.Figure:
    body = wf[wf["claim"] != "Equity"]
    colors = [RED if f else (GREEN if r > 99.9 else AMBER) for f, r in zip(body["fulcrum"], body["recovery_pct"])]
    fig = go.Figure(go.Bar(x=body["recovery_pct"], y=body["claim"], orientation="h", marker_color=colors,
                           text=[f"{r:.0f}%" for r in body["recovery_pct"]], textposition="outside",
                           hovertemplate="%{y}: %{x:.1f}% recovery<extra></extra>"))
    fig.update_layout(height=60 + 48 * len(body), margin=dict(l=10, r=30, t=10, b=10), template="plotly_dark",
                      paper_bgcolor="rgba(0,0,0,0)", plot_bgcolor="rgba(0,0,0,0)",
                      xaxis=dict(range=[0, 118], title="Recovery, % of claim", gridcolor=LINE),
                      yaxis=dict(autorange="reversed"))
    return fig


def run_waterfall(co, ev: float, admin_pct: float = 0.04) -> pd.DataFrame:
    return waterfall(ev, max(co.cash, 0.0), claims_from_structure(co.cs), admin_costs=admin_pct * ev)


CODEX = [
    ("Capital structure", "The list of everything a company owes, ranked by who gets paid first. Secured lenders sit on top, then unsecured, then subordinated, then shareholders."),
    ("Covenant", "A promise to lenders, for example 'net leverage stays under 5.5x'. Breaking it gives lenders leverage over the company, even if every payment is on time."),
    ("Headroom", "How far a company is from breaking a covenant. 20% headroom means EBITDA could fall about 20% before the test fails."),
    ("Net leverage", "(Debt minus cash) divided by EBITDA. The most-watched credit number. Above 6x is usually considered stressed."),
    ("Interest coverage", "EBITDA divided by interest. Below 1.5x there is little cushion. Below 1.0x the company cannot pay its interest from earnings."),
    ("Revolver", "A credit line, like a company credit card. Drawing it to the limit is a classic warning sign because it is the last easy source of cash."),
    ("PIK", "Payment in kind: interest that is added to the debt balance instead of paid in cash. It saves cash today and makes the claim bigger tomorrow."),
    ("Maturity wall", "A large amount of debt falling due in a short window. If markets are shut when it arrives, even a decent business can fail."),
    ("Fulcrum security", "The most senior tranche that is not paid in full. It usually receives the new equity in a restructuring, so it is where distressed investors look first."),
    ("Deficiency claim", "When collateral is worth less than a secured loan, the shortfall becomes an unsecured claim that shares with the other unsecured creditors."),
    ("Distressed is not defaulted", "A company can be distressed for years while still paying. Default is the event. Distress is the condition that makes it likely."),
]
