"""The Situation Room: Gatto's seven steps, worked on one case."""
from __future__ import annotations

import pandas as pd
import plotly.graph_objects as go
import streamlit as st

from analysis import metrics as M
from analysis.steps import STEPS, STEP_BY_KEY
from credit.lme import available_structures, exposure_note, vulnerability_score
from dashboard import state as S
from dashboard import theme as th
from dashboard.helpers import PLOT
from dashboard import charts, ui
from situations.library import CASES, get_case


def _hint_box(step_key: str, case_id: str, hints: list[str]) -> None:
    w = S.work(case_id)
    key = f"hints_{case_id}_{step_key}"
    shown = st.session_state.get(key, 0)
    with st.expander(f"Stuck? Hints ({shown}/{len(hints)} used — each costs 2 points)"):
        for i in range(shown):
            st.info(hints[i])
        if shown < len(hints):
            if st.button("Show the next hint", key=f"hb_{case_id}_{step_key}"):
                st.session_state[key] = shown + 1
                w.hints_used += 1
                st.rerun()


def _done_toggle(step_key: str, case_id: str) -> None:
    w = S.work(case_id)
    done = step_key in w.steps_done
    if st.checkbox("Mark this step complete", value=done, key=f"dn_{case_id}_{step_key}"):
        w.steps_done.add(step_key)
    else:
        w.steps_done.discard(step_key)


def _note(step_key: str, case_id: str, label: str) -> None:
    w = S.work(case_id)
    v = st.text_area(label, value=w.notes.get(step_key, ""), key=f"nt_{case_id}_{step_key}", height=90)
    w.notes[step_key] = v


# ----------------------------------------------------------------- per-step bodies
def _s1(s, w):
    df = pd.DataFrame(s.sources_uses, columns=["Item", "Source $M", "Use $M"])
    st.dataframe(df, hide_index=True)
    a, b = df["Source $M"].sum(), df["Use $M"].sum()
    st.caption(f"Sources ${a:,.0f}M · Uses ${b:,.0f}M"
               + ("" if abs(a - b) < 1 else "  ·  these do not tie, which is itself worth a question"))
    st.markdown(f'<div class="card">{s.why_capital.replace(chr(10) + chr(10), "<br><br>")}</div>',
                unsafe_allow_html=True)


def _s2(s, w):
    left, right = st.columns([2, 3], gap="large")
    with left:
        rows = []
        for k, v in s.risk_flags.items():
            colour = th.GREEN if v <= 2 else th.AMBER if v == 3 else th.RED
            rows.append(
                f'<tr><td style="padding:5px 12px 5px 0;font-size:.9rem;white-space:nowrap">{k}</td>'
                f'<td style="width:100%;padding:5px 0">'
                f'<div style="height:11px;background:#0b121b;border:1px solid {th.LINE};border-radius:2px">'
                f'<div style="height:100%;width:{v / 5 * 100:.0f}%;background:{colour}"></div></div></td>'
                f'<td class="mono" style="padding:5px 0 5px 10px;color:{colour};font-size:.85rem">{v}</td></tr>')
        st.markdown('<span class="lbl">The eight business risks</span>'
                    '<table style="width:100%;border-collapse:collapse">' + "".join(rows) + '</table>',
                    unsafe_allow_html=True)
        st.caption("Gatto's Step 2 scorecard, scored 1 to 5. Five is severe.")
    with right:
        t1, t2, t3 = st.tabs(["Industry", "The business", "Management"])
        t1.markdown(f'<div class="story">{s.industry.replace(chr(10)+chr(10), "<br><br>")}</div>',
                    unsafe_allow_html=True)
        t2.markdown(f'<div class="story">{s.business.replace(chr(10)+chr(10), "<br><br>")}</div>',
                    unsafe_allow_html=True)
        t3.markdown(f'<div class="story">{s.management.replace(chr(10)+chr(10), "<br><br>")}</div>',
                    unsafe_allow_html=True)


def _s3a(s, w):
    st.dataframe(M.income_statement(s.years).style.format("{:,.1f}"))
    st.dataframe(M.margin_table(s.years).style.format("{:.1%}"))
    st.markdown('<span class="lbl">Management\'s bridge to adjusted EBITDA</span>', unsafe_allow_html=True)
    st.caption("Tick the add-backs you accept. Everything downstream is divided by the number you build here.")
    y = s.ltm
    rows = [{"Add-back": lbl, "Amount $M": amt,
             "Accept": st.session_state.get(f"ab_{s.id}_{lbl}", True)} for lbl, amt, _ in y.addbacks]
    accepted = {}
    for lbl, amt, _ in y.addbacks:
        k = f"ab_{s.id}_{lbl}"
        accepted[lbl] = st.checkbox(f"{lbl} — ${amt:,.0f}M", value=st.session_state.get(k, True), key=k)
    mine = M.adjusted_ebitda(y, accepted)
    c1, c2, c3 = st.columns(3)
    c1.metric("As reported", f"${y.ebitda:,.0f}M")
    c2.metric("Management adjusted", f"${y.adjusted_ebitda:,.0f}M")
    c3.metric("Yours", f"${mine:,.0f}M", delta=f"{mine - y.adjusted_ebitda:,.0f} vs management")
    w.ebitda_call = mine
    st.caption("Your number is saved and scored at the end against what a careful analyst could defend.")


def _s3b(s, w):
    c1, c2 = st.columns(2, gap="large")
    with c1:
        st.markdown('<span class="lbl">Free cash flow</span>', unsafe_allow_html=True)
        st.dataframe(M.fcf_build(s.ltm).style.format("{:,.1f}"))
        st.markdown('<span class="lbl">Cash conversion</span>', unsafe_allow_html=True)
        st.dataframe(M.cash_conversion(s.ltm).style.format("{:,.0f}"))
    with c2:
        st.markdown('<span class="lbl">Liquidity</span>', unsafe_allow_html=True)
        st.dataframe(M.liquidity_table(s).style.format("{:,.1f}"))
        st.markdown('<span class="lbl">Maturity ladder</span>', unsafe_allow_html=True)
        ml = M.maturity_ladder(s)
        st.dataframe(ml, hide_index=True)
        fig = go.Figure(go.Bar(x=ml["Months"], y=ml["Amount $M"], text=ml["Instrument"],
                               marker_color=th.GOLD, orientation="v"))
        fig.update_layout(height=200, margin=dict(l=8, r=8, t=8, b=8), template="plotly_dark",
                          paper_bgcolor="rgba(0,0,0,0)", plot_bgcolor="rgba(0,0,0,0)",
                          xaxis=dict(title="Months away", gridcolor=th.LINE),
                          yaxis=dict(title="$M", gridcolor=th.LINE))
        st.plotly_chart(fig, config=PLOT)
    for n in s.docs.notes:
        if "spring" in n.lower() or "maturity" in n.lower() or "redetermin" in n.lower():
            st.warning(n)


def _s3c(s, w):
    c1, c2 = st.columns([1, 2], gap="large")
    with c1:
        lease = st.checkbox("Capitalise operating leases at 8x rent", value=bool(s.ltm.rent > 40),
                            key=f"lz_{s.id}")
        fact = st.checkbox("Add receivables sold to a factor", value=bool(s.ltm.factoring),
                           key=f"fc_{s.id}", disabled=not s.ltm.factoring)
        ebitda = w.ebitda_call or s.ltm.adjusted_ebitda
        st.caption(f"Using your EBITDA of ${ebitda:,.0f}M from Step 3(a).")
    cs = M.capital_structure(s, ebitda=ebitda, capitalise_leases=lease, include_factoring=fact)
    with c2:
        st.dataframe(cs.style.format({"Amount $M": "{:,.0f}", "Cumulative $M": "{:,.0f}", "Price": "{:,.1f}",
                                      "Market value $M": "{:,.0f}", "Leverage through": "{:,.2f}x"}),
                     hide_index=True)
    r = M.credit_ratios(s, ebitda=ebitda)
    cols = st.columns(len(r))
    for col, (k, v) in zip(cols, r.items()):
        col.metric(k, f"{v:,.2f}x" if "leverage" in k.lower() or "coverage" in k.lower() else f"{v:,.1%}")

    ui.section("The balance sheet", eyebrow="Where the capital came from and where it went")
    fig, note = charts.balance_sheet(s)
    st.plotly_chart(fig, config=ui.PLOT)
    st.markdown(f'<div class="sec-note">{note}</div>', unsafe_allow_html=True)
    if s.ltm.factoring:
        ui.callout(f"${s.ltm.factoring:,.0f}M of receivables have been sold to a factor. That is "
                   f"borrowing, and it is not in the debt column above or in reported debt.",
                   kind="warn", title="Off balance sheet")
    if s.ltm.rent > 40:
        ui.callout(f"Annual rent of ${s.ltm.rent:,.0f}M capitalises at 8x to "
                   f"${8 * s.ltm.rent:,.0f}M of lease debt, against ${s.total_debt + s.abl_drawn:,.0f}M "
                   f"of funded debt. For a business this lease-heavy, leaving it out gives the wrong "
                   f"answer.", kind="warn", title="Leases")


def _s4(s, w):
    st.caption("Two cases. The downside is the one that matters: in credit your upside is capped at par.")
    base_col, down_col = st.columns(2, gap="large")
    out = {}
    for name, col, g0, m0 in [("Base", base_col, 0.0, 0.0), ("Downside", down_col, -0.06, -0.015)]:
        with col:
            st.markdown(f'<span class="lbl">{name} case</span>', unsafe_allow_html=True)
            g = st.slider("Revenue growth", -0.20, 0.15, g0, 0.01, key=f"g_{s.id}_{name}", format="%.0f%%")
            m = st.slider("Margin change per year", -0.05, 0.03, m0, 0.005, key=f"m_{s.id}_{name}",
                          format="%.1f%%")
            a = M.ForecastAssumptions(revenue_growth=g, margin_change=m,
                                      capex_pct=max(0.01, s.ltm.capex / s.ltm.revenue))
            df = M.forecast(s, a, ebitda=w.ebitda_call)
            out[name] = df
            st.dataframe(df[["Year", "Revenue", "EBITDA", "Free cash flow", "Cash", "Net leverage",
                             "Coverage"]].style.format({"Revenue": "{:,.0f}", "EBITDA": "{:,.0f}",
                                                        "Free cash flow": "{:,.0f}", "Cash": "{:,.0f}",
                                                        "Net leverage": "{:,.1f}x", "Coverage": "{:,.2f}x"}),
                         hide_index=True)
            end_cash = df["Cash"].iloc[-1]
            if end_cash < 0:
                yr = df[df["Cash"] < 0]["Year"].iloc[0]
                st.error(f"Liquidity runs out in {yr}.")
            else:
                st.success(f"Cash of ${end_cash:,.0f}M at the end of year 3.")
    fig = go.Figure()
    for name, df in out.items():
        fig.add_scatter(x=df["Year"], y=df["EBITDA"], name=f"{name} EBITDA",
                        line=dict(width=2.6, color=th.GREEN if name == "Base" else th.RED))
    fig.update_layout(height=240, margin=dict(l=8, r=8, t=30, b=8), template="plotly_dark",
                      title=dict(text="EBITDA, base against downside", font=dict(size=13)),
                      paper_bgcolor="rgba(0,0,0,0)", plot_bgcolor="rgba(0,0,0,0)",
                      xaxis=dict(gridcolor=th.LINE), yaxis=dict(title="$M", gridcolor=th.LINE),
                      legend=dict(orientation="h", y=-0.25))
    st.plotly_chart(fig, config=PLOT)


def _s5(s, w):
    ebitda = w.ebitda_call or s.ltm.adjusted_ebitda
    c1, c2 = st.columns([3, 2], gap="large")
    with c1:
        st.markdown('<span class="lbl">Comparable companies and precedents</span>', unsafe_allow_html=True)
        st.dataframe(pd.DataFrame([{"Comparable": c.name,
                                    "EV/EBITDA": c.ev_ebitda if c.ev_ebitda else None,
                                    "Note": c.note} for c in s.comps]), hide_index=True)
        st.markdown('<span class="lbl">Asset values for a liquidation</span>', unsafe_allow_html=True)
        st.dataframe(pd.DataFrame(s.asset_values, columns=["Asset", "Low $M", "High $M"]), hide_index=True)
    ff = M.football_field(s, ebitda=ebitda)
    with c2:
        fig = go.Figure()
        for i, r in ff.iterrows():
            fig.add_scatter(x=[r["Low $M"], r["High $M"]], y=[r["Method"], r["Method"]], mode="lines+markers",
                            line=dict(width=12, color=th.GOLD if i < 2 else "#4f8fe8"),
                            marker=dict(size=4), showlegend=False,
                            hovertemplate=f"{r['Method']}: %{{x:,.0f}}M<extra></extra>")
        cum = 0.0
        for t in ([("ABL", s.abl_drawn)] if s.abl_drawn else []) + [(t.name, t.amount) for t in s.tranches]:
            cum += t[1]
            fig.add_vline(x=cum, line_color=th.RED, line_dash="dot", line_width=1)
        fig.update_layout(height=300, margin=dict(l=8, r=8, t=34, b=8), template="plotly_dark",
                          title=dict(text="Football field — red lines are the debt layers", font=dict(size=13)),
                          paper_bgcolor="rgba(0,0,0,0)", plot_bgcolor="rgba(0,0,0,0)",
                          xaxis=dict(title="Enterprise value $M", gridcolor=th.LINE),
                          yaxis=dict(gridcolor=th.LINE))
        st.plotly_chart(fig, config=PLOT)
    st.markdown('<span class="lbl">Where does value break?</span>', unsafe_allow_html=True)
    lo, hi = float(ff["Low $M"].min()), float(ff["High $M"].max())
    ev = st.slider("Enterprise value $M", lo * 0.6, hi * 1.2, float(ff["Low $M"].median()),
                   step=10.0, key=f"ev_{s.id}")
    wf = M.recovery_at(s, ev, admin_pct=0.05)
    body = wf[wf["claim"] != "Equity"]
    fig2 = go.Figure(go.Bar(x=body["recovery_pct"], y=body["claim"], orientation="h",
                            marker_color=[th.RED if f else (th.GREEN if r > 99.5 else th.AMBER)
                                          for f, r in zip(body["fulcrum"], body["recovery_pct"])],
                            text=[f"{r:.0f}%" for r in body["recovery_pct"]], textposition="outside"))
    fig2.update_layout(height=50 + 44 * len(body), margin=dict(l=8, r=30, t=8, b=8), template="plotly_dark",
                       paper_bgcolor="rgba(0,0,0,0)", plot_bgcolor="rgba(0,0,0,0)",
                       xaxis=dict(range=[0, 118], title="Recovery, % of claim", gridcolor=th.LINE),
                       yaxis=dict(autorange="reversed"))
    st.plotly_chart(fig2, config=PLOT)
    f = wf[wf["fulcrum"]]
    opts = ["NONE"] + [t.id for t in s.tranches]
    labels = {"NONE": "Nothing is impaired"} | {t.id: t.name for t in s.tranches}
    cur = w.fulcrum_call or (opts[1] if len(opts) > 1 else "NONE")
    w.fulcrum_call = st.radio("Which tranche is the fulcrum at your valuation?", opts,
                              index=opts.index(cur) if cur in opts else 0,
                              format_func=lambda k: labels[k], key=f"fk_{s.id}", horizontal=True)
    if not f.empty:
        st.caption(f"At ${ev:,.0f}M the waterfall puts the fulcrum at the **{f.iloc[0]['claim']}**. "
                   f"Your call is scored at the end against the actual outcome, not against this slider.")


def _s6(s, w):
    score, label = vulnerability_score(s.docs)
    colour = th.GREEN if score < 40 else th.AMBER if score < 60 else th.RED
    st.markdown(f'<div class="card"><h4>Document strength: {label}</h4>{th.bar(score / 100, colour)}'
                f'<span class="muted mono" style="font-size:.8rem">{score}/100 vulnerability · '
                f'forum: {s.docs.forum}</span></div>', unsafe_allow_html=True)
    c1, c2 = st.columns(2, gap="large")
    with c1:
        st.markdown('<span class="lbl">The provisions that matter</span>', unsafe_allow_html=True)
        d = s.docs
        st.markdown(f"**Maintenance covenant** · {d.maintenance_covenant or 'None. This is covenant-lite.'}")
        st.markdown("**Repurchase exception**")
        st.markdown(f'<div class="docq">{d.repurchase_quote}</div>', unsafe_allow_html=True)
        st.markdown("**Sacred rights**")
        st.markdown(f'<div class="docq">{d.sacred_rights_quote}</div>', unsafe_allow_html=True)
        st.markdown(f"**Required Lenders** · {d.required_lenders:.1%}  \n"
                    f"**Trapdoor** · {'open' if d.trapdoor else 'closed'}  \n"
                    f"**Unrestricted subsidiary basket** · ${d.unrestricted_basket:,.0f}M  \n"
                    f"**Incremental capacity** · ${d.incremental_capacity:,.0f}M  \n"
                    f"**Secured intercompany debt** · {'capped' if d.intercompany_debt_capped else 'uncapped'}")
        if d.blockers:
            st.success("Blockers present:\n\n" + "\n".join(f"- {b}" for b in d.blockers))
        else:
            st.error("No liability management blockers in this document.")
        for n in d.notes:
            st.info(n)
    with c2:
        st.markdown('<span class="lbl">Which structures are available?</span>', unsafe_allow_html=True)
        st.caption("Tick the ones you think the sponsor can do. This is scored.")
        for x in available_structures(s.docs):
            k = f"lme_{s.id}_{x.key}"
            picked = st.checkbox(x.name, value=(x.key in w.lme_calls), key=k)
            if picked:
                w.lme_calls.add(x.key)
            else:
                w.lme_calls.discard(x.key)
        with st.expander("Reference: how each structure works"):
            for x in available_structures(s.docs):
                st.markdown(f"**{x.name}** — needs a vote: {'yes' if x.needs_vote else 'no'} · "
                            f"litigation risk: {x.litigation_risk}")
                st.caption(x.litigation_note)
                st.caption(f"Defence: {x.defence}")
                st.divider()


def _s7(s, w):
    ebitda = w.ebitda_call or s.ltm.adjusted_ebitda
    st.markdown('<span class="lbl">Your memo</span>', unsafe_allow_html=True)
    c1, c2 = st.columns([2, 3], gap="large")
    with c1:
        st.metric("Your EBITDA", f"${ebitda:,.0f}M")
        st.metric("Your fulcrum call", {t.id: t.name for t in s.tranches}.get(w.fulcrum_call or "", "Not set"))
        st.metric("Steps completed", f"{len(w.steps_done)}/{len(STEPS)}")
        st.metric("Hints used", w.hints_used)
    with c2:
        for field, label in [("thesis", "Thesis and edge: what do you believe that the market does not?"),
                             ("risks", "The two or three risks that would break it"),
                             ("exit", "What would make you exit?")]:
            w.notes[f"memo_{field}"] = st.text_area(label, value=w.notes.get(f"memo_{field}", ""),
                                                    key=f"memo_{s.id}_{field}", height=80)
    st.caption("Commit the recommendation itself on the Trading Floor, which also starts the tape.")


BODIES = {"s1": _s1, "s2": _s2, "s3a": _s3a, "s3b": _s3b, "s3c": _s3c,
          "s4": _s4, "s5": _s5, "s6": _s6, "s7": _s7}


# ----------------------------------------------------------------- page
def render() -> None:
    ss = st.session_state
    st.title("Situation Room")
    from dashboard.career_state import playable
    _all = playable()
    ids = [s.id for s in _all]
    names = {s.id: s.name for s in _all}
    ss.case = st.selectbox("Case", ids, index=ids.index(ss.case), format_func=lambda i: names[i],
                           key="room_case")
    s = get_case(ss.case)
    w = S.work(s.id)

    done = len(w.steps_done)
    st.progress(done / len(STEPS), text=f"{done} of {len(STEPS)} steps complete")
    st.caption("The seven-step process from Michael Gatto's *The Credit Investor's Handbook*. "
               "Work them in order. Each one feeds the next.")

    short = {"s1": "Sources & Uses", "s2": "Qualitative", "s3a": "Profitability",
             "s3b": "Cash & Liquidity", "s3c": "Capital Structure", "s4": "Forecasting",
             "s5": "Valuation", "s6": "Documents", "s7": "The Memo"}
    labels = [f"{st_.number}. {short[st_.key]}" for st_ in STEPS]
    tabs = st.tabs(labels)
    for tab, step in zip(tabs, STEPS):
        with tab:
            st.markdown(f"### Step {step.number} · {step.title}")
            st.markdown(f'<div class="card story">{step.plain}</div>', unsafe_allow_html=True)
            with st.expander("The questions this step answers"):
                for q in step.questions:
                    st.markdown(f"- {q}")
                st.caption(f"**Deliverable:** {step.deliverable}")
            st.divider()
            BODIES[step.key](s, w)
            st.divider()
            _note(step.key, s.id, "Your conclusion for this step")
            c1, c2 = st.columns([1, 2])
            with c1:
                _done_toggle(step.key, s.id)
            with c2:
                _hint_box(step.key, s.id, step.hints)
