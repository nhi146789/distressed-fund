"""Positions: the book, the group decision, and the debrief when a case resolves."""
from __future__ import annotations

import pandas as pd
import streamlit as st

from analysis.portfolio import START_NAV
from dashboard import state as S
from dashboard.group import group_card as _group_card
from dashboard import charts, theme as th, ui
from situations.library import CASES, get_case


def _debrief(rec: dict) -> None:
    s = get_case(rec["case_id"])
    good = rec["pnl"] >= 0
    st.markdown(f'<div class="{"reveal-good" if good else "reveal-bad"}">'
                f'<b>{s.name} — {rec["path_label"]}</b><br>'
                f'Your P&L on this case: <b>${rec["pnl"]:,.1f}M</b>'
                f'{" · you were in the lender group" if rec["joined"] else ""}</div>',
                unsafe_allow_html=True)
    if rec["legs"]:
        ui.table(rec["legs"], [
            {"key": "tranche", "label": "Tranche", "width": "30%"},
            {"key": "face", "label": "Face $M", "align": "r", "fmt": ",.1f"},
            {"key": "entry", "label": "Entry", "align": "r", "fmt": ",.2f"},
            {"key": "final", "label": "Final", "align": "r", "fmt": ",.2f"},
            {"key": "pnl", "label": "P&L $M", "align": "r", "fmt": "+,.2f",
             "colour": lambda v, r: th.GREEN if v >= 0 else th.RED},
        ])
    else:
        st.caption("You held no position in this case.")
    s_ = get_case(rec["case_id"])
    fig = charts.plan_of_reorganisation(s_)
    if fig is not None:
        ui.section("The plan of reorganisation", eyebrow="What each old claim actually received",
                   note="A recovery percentage tells you how much. This tells you in what form, which is "
                        "what a disclosure statement shows and what decides whether you end up holding "
                        "debt, equity, warrants or nothing.")
        st.plotly_chart(fig, config=ui.PLOT)
        ui.table(charts.plan_summary(s_), [
            {"key": "claim", "label": "Old claim", "width": "24%",
             "fmt": lambda v, r: f'{v} {ui.chip("fulcrum", "bad")}' if r["fulcrum"] else v, "html": True},
            {"key": "owed", "label": "Owed", "align": "r", "fmt": lambda v: f"${v:,.0f}M"},
            {"key": "received", "label": "Received", "align": "r", "fmt": lambda v: f"${v:,.0f}M"},
            {"key": "recovery", "label": "Recovery", "align": "r", "fmt": lambda v: f"{v:,.0f}%",
             "colour": lambda v, r: th.GREEN if v > 95 else th.AMBER if v > 40 else th.RED},
            {"key": "form", "label": "In what form", "width": "34%"},
        ])

    st.markdown("**What happened**")
    with st.expander("What this case was designed to teach"):
        for t in s.teaches:
            st.markdown(f"- {t}")


def render() -> None:
    ss = st.session_state
    st.title("Positions")
    bk = ss.book
    nav = bk.nav()

    ui.kpi_band([
        {"label": "NAV", "value": f"${nav:,.1f}M", "delta": f"{(nav / START_NAV - 1):+.1%}",
         "kind": "good" if nav >= START_NAV else "bad", "note": f"from ${START_NAV:,.0f}M"},
        {"label": "Cash", "value": f"${bk.cash:,.1f}M"},
        {"label": "Gross exposure", "value": f"{bk.gross() / max(nav, 1):.0%}", "note": "limit 150%"},
        {"label": "Short exposure", "value": f"{bk.short_exposure() / max(nav, 1):.0%}", "note": "limit 60%"},
        {"label": "Cases closed", "value": f"{len(bk.closed)}"},
    ])

    st.markdown("### Open positions")
    rows = []
    for (cid, tid), p in bk.positions.items():
        if p.face == 0:
            continue
        s = get_case(cid)
        bid, ask = bk.quote(s, tid)
        mid = (bid + ask) / 2
        name = "Common equity" if tid == "EQUITY" else s.tranche(tid).name
        mv = p.face * mid if tid == "EQUITY" else p.face * mid / 100
        pnl = (p.face * (mid - p.avg_price) if tid == "EQUITY"
               else p.face * (mid - p.avg_price) / 100) + p.realised
        rows.append({"Case": s.name, "Instrument": name, "Side": "Long" if p.face > 0 else "Short",
                     "Face $M": abs(p.face), "Entry": p.avg_price, "Mark": mid,
                     "Market value $M": mv, "Unrealised P&L $M": pnl,
                     "Status": S.phase(cid).title()})
    if rows:
        st.dataframe(pd.DataFrame(rows).style.format({
            "Face $M": "{:,.1f}", "Entry": "{:,.2f}", "Mark": "{:,.2f}",
            "Market value $M": "{:,.1f}", "Unrealised P&L $M": "{:,.2f}"}), hide_index=True)
    else:
        st.info("No positions yet. Go to the Trading Floor, pick a case and work it before you trade.")

    live = [cid for cid in {c for (c, _) in bk.positions} if S.phase(cid) == S.RUNNING]
    if live:
        st.markdown("### Live cases")
        for cid in live:
            _group_card(cid)
            fut = S.future(cid)
            cur = ss.cursor.get(cid, 0)
            cc1, cc2 = st.columns([3, 1])
            cc1.progress(min(1.0, cur / max(1, len(fut))),
                         text=f"{get_case(cid).name}: {cur} of {len(fut)} events")
            if cc2.button("Skip ahead", key=f"skip_{cid}"):
                while not S.advance_tape(cid):
                    pass
                S.set_phase(cid, S.RESOLVED)
                bk.resolve(cid)
                st.rerun()

    if bk.closed:
        st.markdown("### Closed cases")
        for cid, rec in bk.closed.items():
            with st.expander(f"{get_case(cid).name} — {rec['path_label']}  ·  "
                             f"P&L ${rec['pnl']:,.1f}M", expanded=False):
                _debrief(rec)

    st.markdown("### Blotter")
    if bk.fills:
        st.dataframe(pd.DataFrame([{"Case": get_case(f.case_id).name, "Action": f.note,
                                    "Cash $M": round(f.cash, 2)} for f in bk.fills[::-1]]),
                     hide_index=True)
    else:
        st.caption("No trades yet.")

    with st.expander("Start over"):
        st.caption("This clears the book, every piece of analysis and every case outcome.")
        if st.button("Reset everything", type="secondary"):
            S.reset_all()
            st.rerun()
