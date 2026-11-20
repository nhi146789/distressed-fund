"""Scorecard: returns on one axis, process on the other."""
from __future__ import annotations

import pandas as pd
import plotly.graph_objects as go
import streamlit as st

from analysis.portfolio import START_NAV
from analysis.scorecard import ebitda_band, fulcrum_truth, lme_truth, overall, score_case
from analysis.steps import STEPS
from dashboard import state as S
from dashboard import theme as th
from dashboard.helpers import PLOT
from situations.library import CASES, get_case


def _tick(v):
    return "—" if v is None else ("✓" if v else "✗")


def render() -> None:
    ss = st.session_state
    st.title("Scorecard")
    bk, works = ss.book, ss.works
    o = overall(bk, works)

    c = st.columns(5)
    c[0].metric("Desk grade", o.grade)
    c[1].metric("NAV", f"${o.nav:,.1f}M", delta=f"{o.total_return:+.1%}")
    c[2].metric("Cases closed", o.cases_closed)
    c[3].metric("Hit rate", f"{o.win_rate:.0%}" if o.cases_closed else "—")
    c[4].metric("Average points", f"{o.avg_points:.0f}/100" if o.cases_closed else "—")

    if not o.cases_closed:
        st.info("Nothing is scored yet. Work a case in the Situation Room, commit a recommendation on the "
                "Trading Floor, and let the tape run to the end.")
        st.markdown("### How the scoring works")
        st.markdown(
            "- **Returns, 28 points.** What the book made, measured against the capital you put at risk.\n"
            "- **Process, 22 points.** How many of the seven steps you actually completed.\n"
            "- **Fulcrum, 16 points.** Did you identify the security where value breaks?\n"
            "- **Earnings quality, 12 points.** Was your EBITDA inside the band a careful analyst could defend?\n"
            "- **Documents, 12 points.** Did you correctly identify which liability management structures "
            "were available?\n"
            "- **Direction, 10 points.** Did your recommendation make money?\n"
            "- **Hints, minus 2 each,** to a maximum of 8.")
        return

    st.markdown("### By case")
    rows = []
    for w in works.values():
        if w.case_id not in bk.closed:
            continue
        sc = score_case(bk, w)
        rows.append({"Case": sc.name, "P&L $M": sc.pnl, "Return on risk": sc.ret_on_risk,
                     "Steps": f"{int(sc.steps_pct * len(STEPS))}/{len(STEPS)}",
                     "Fulcrum": _tick(sc.fulcrum_ok), "EBITDA": _tick(sc.ebitda_ok),
                     "Documents": "—" if sc.lme_f1 is None else f"{sc.lme_f1:.0%}",
                     "Direction": _tick(sc.direction_ok), "Hints": sc.hints_used, "Points": sc.points})
    df = pd.DataFrame(rows)
    st.dataframe(df.style.format({"P&L $M": "{:,.2f}", "Return on risk": "{:+.1%}"}), hide_index=True)

    left, right = st.columns(2, gap="large")
    with left:
        fig = go.Figure(go.Bar(x=df["Case"], y=df["Points"],
                               marker_color=[th.GREEN if p >= 70 else th.AMBER if p >= 50 else th.RED
                                             for p in df["Points"]],
                               text=df["Points"], textposition="outside"))
        fig.update_layout(height=280, margin=dict(l=8, r=8, t=34, b=8), template="plotly_dark",
                          title=dict(text="Points by case", font=dict(size=13)),
                          paper_bgcolor="rgba(0,0,0,0)", plot_bgcolor="rgba(0,0,0,0)",
                          yaxis=dict(range=[0, 110], gridcolor=th.LINE), xaxis=dict(gridcolor=th.LINE))
        st.plotly_chart(fig, config=PLOT)
    with right:
        steps_done = df["Steps"].str.split("/").str[0].astype(int)
        fig2 = go.Figure(go.Scatter(x=steps_done, y=df["Return on risk"],
                                    mode="markers+text", text=df["Case"], textposition="middle right",
                                    textfont=dict(size=11), cliponaxis=False,
                                    marker=dict(size=14, color=th.GOLD)))
        fig2.update_layout(height=280, margin=dict(l=8, r=90, t=34, b=8), template="plotly_dark",
                           title=dict(text="Process against outcome", font=dict(size=13)),
                           paper_bgcolor="rgba(0,0,0,0)", plot_bgcolor="rgba(0,0,0,0)",
                           xaxis=dict(title="Steps completed", gridcolor=th.LINE, range=[-0.5, 9.5]),
                           yaxis=dict(title="Return on capital at risk", gridcolor=th.LINE, tickformat=".0%"))
        st.plotly_chart(fig2, config=PLOT)

    a, b = st.columns(2, gap="large")
    with a:
        st.markdown("### What you are doing well")
        if o.strengths:
            for s_ in o.strengths:
                st.success(s_)
        else:
            st.caption("Nothing stands out yet.")
    with b:
        st.markdown("### What to work on")
        if o.weaknesses:
            for s_ in o.weaknesses:
                st.warning(s_)
        else:
            st.caption("Nothing stands out yet.")

    st.markdown("### The answer key for the cases you have closed")
    for cid in bk.closed:
        s = get_case(cid)
        w = works.get(cid)
        truth = fulcrum_truth(cid)
        lo, hi = ebitda_band(cid)
        with st.expander(s.name):
            k = st.columns(3)
            k[0].markdown(f"**Fulcrum**  \nActual: {s.tranche(truth).name if truth else 'nothing impaired'}  \n"
                          f"You said: {(s.tranche(w.fulcrum_call).name if w and w.fulcrum_call and w.fulcrum_call != 'NONE' else 'nothing impaired') if w and w.fulcrum_call else 'not answered'}")
            k[1].markdown(f"**Defensible EBITDA**  \n${lo:,.0f}M – ${hi:,.0f}M  \n"
                          f"You said: {f'${w.ebitda_call:,.0f}M' if w and w.ebitda_call else 'not answered'}")
            t = lme_truth(cid)
            k[2].markdown(f"**LME structures available**  \n{', '.join(sorted(t)) if t else 'none'}  \n"
                          f"You said: {', '.join(sorted(w.lme_calls)) if w and w.lme_calls else 'none'}")
            st.caption(s.hidden.lesson.split("\n\n")[0])
