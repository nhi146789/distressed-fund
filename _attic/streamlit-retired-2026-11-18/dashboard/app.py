"""The game. Run with:  streamlit run app.py

Pages: Guild Hall, Quest Board, Case File, Recovery Lab, Codex.
Everything on screen comes from the simulation engine, so every number can be traced back to the books.
"""
from __future__ import annotations

import sys
from pathlib import Path

ROOT = Path(__file__).resolve().parents[1]
if str(ROOT) not in sys.path:
    sys.path.insert(0, str(ROOT))

import numpy as np  # noqa: E402
import pandas as pd  # noqa: E402
import streamlit as st  # noqa: E402

from core.simulation import Simulation, load_config  # noqa: E402
from dashboard import helpers as hp  # noqa: E402
from dashboard import theme as th  # noqa: E402
from economy.macro_model import SECTORS, weather  # noqa: E402

PAGES = ["Guild Hall", "Quest Board", "Case File", "Recovery Lab", "Codex"]


# ---------------------------------------------------------------- state
def new_campaign(seed: int, n_companies: int | None = None) -> None:
    cfg = load_config(ROOT / "config" / "simulation.yaml")
    cfg["seed"] = int(seed)
    if n_companies:
        cfg["n_companies"] = int(n_companies)
    st.session_state.sim = Simulation(cfg)
    st.session_state.selected = None
    st.session_state.challenge = None
    st.session_state.challenge_n = 0


def init_state() -> None:
    ss = st.session_state
    ss.setdefault("xp", 0)
    ss.setdefault("tries", 0)
    ss.setdefault("correct", 0)
    ss.setdefault("name", "Rookie Manager")


def ensure_sim():
    """The 100-company universe is only built when a page that needs it is opened."""
    if "sim" not in st.session_state:
        new_campaign(load_config(ROOT / "config" / "simulation.yaml")["seed"])
    return st.session_state.sim


def advance(n: int) -> None:
    sim = st.session_state.sim
    sim.run(n)


def goto(page: str, cid: str | None = None) -> None:
    st.session_state.page = page
    if cid:
        st.session_state.selected = cid


# ---------------------------------------------------------------- sidebar
def sidebar(sim: Simulation) -> None:
    ss = st.session_state
    with st.sidebar:
        st.markdown("## Distressed")
        st.caption("The credit hedge fund role-playing game")
        lvl, title, frac = hp.level_of(ss.xp)
        st.markdown(f'<div class="card"><h4>{ss.name}</h4><span class="muted">Level {lvl} · {title}</span>'
                    f'<div style="margin:8px 0 4px">{th.bar(frac, th.GOLD)}</div>'
                    f'<span class="muted mono" style="font-size:.8rem">{ss.xp} XP · {ss.correct}/{ss.tries} challenges won</span></div>',
                    unsafe_allow_html=True)
        ss.name = st.text_input("Your name", ss.name, label_visibility="collapsed")

        st.markdown("##### Time")
        st.markdown(f'**{hp.date_label(sim.cfg["start_year"], sim.month)}** · month {sim.month} of {sim.horizon}')
        c1, c2 = st.columns(2)
        c1.button("+1 month", on_click=advance, args=(1,), use_container_width=True, disabled=sim.month >= sim.horizon)
        c2.button("+3 months", on_click=advance, args=(3,), use_container_width=True, disabled=sim.month >= sim.horizon)
        c3, c4 = st.columns(2)
        c3.button("+1 year", on_click=advance, args=(12,), use_container_width=True, disabled=sim.month >= sim.horizon)
        c4.button("To the end", on_click=advance, args=(sim.horizon,), use_container_width=True, disabled=sim.month >= sim.horizon)

        st.markdown("##### Map")
        st.radio("Go to", PAGES, key="page", label_visibility="collapsed")

        st.markdown("##### Unlocks later")
        for t in ["Market and trading (milestone 3)", "Your fund and NAV (milestone 4)", "Restructuring room (milestone 5)"]:
            st.markdown(f'<div class="locked">🔒 {t}</div>', unsafe_allow_html=True)


# ---------------------------------------------------------------- pages
def page_guild_hall(sim: Simulation) -> None:
    st.title("Guild Hall")
    cycle = sim.macro_rows[sim.month]["cycle"]
    w, wtext = weather(cycle)
    st.markdown(f'<div class="weather"><b>{w}</b> · {wtext}<br><span class="muted">'
                f'Credit cycle {cycle:+.3f} · base rate {sim.macro_rows[sim.month]["base_rate"]:.2%}</span></div>', unsafe_allow_html=True)

    if sim.month == 0:
        st.markdown('<div class="story" style="margin-top:14px">You have just been appointed manager of a distressed credit fund. '
                    'The realm holds a hundred companies, each carrying debt that ranks from safe to risky. '
                    'Before you may trade, you must learn to read them. Scout the Quest Board, study a Case File, and prove '
                    'yourself in the Recovery Lab. Then let time pass, and watch who survives.</div>', unsafe_allow_html=True)

    cf = sim.companies_frame()
    counts = cf["state"].value_counts()
    a, b, c, d = st.columns(4)
    a.metric("Companies", len(cf))
    b.metric("Performing", int(counts.get("PERFORMING", 0)))
    c.metric("On the watchlist", int(counts.get("WATCHLIST", 0)))
    d.metric("Distressed", int(counts.get("DISTRESSED", 0)))

    left, right = st.columns([3, 2], gap="large")
    with left:
        st.subheader("State of the realm")
        h = sim.history()
        t = h.groupby(["month", "state"]).size().unstack(fill_value=0).reindex(columns=["PERFORMING", "WATCHLIST", "DISTRESSED"], fill_value=0)
        import plotly.graph_objects as go
        fig = go.Figure()
        for s in ["PERFORMING", "WATCHLIST", "DISTRESSED"]:
            fig.add_scatter(x=t.index, y=t[s], name=s.title(), stackgroup="one", line=dict(width=0.5, color=th.STATE_COLOR[s]),
                            fillcolor=th.STATE_COLOR[s] + "99")
        fig.update_layout(height=300, margin=dict(l=10, r=10, t=10, b=10), template="plotly_dark", paper_bgcolor="rgba(0,0,0,0)",
                          plot_bgcolor="rgba(0,0,0,0)", xaxis=dict(title="Month", gridcolor=th.LINE), yaxis=dict(title="Companies", gridcolor=th.LINE),
                          legend=dict(orientation="h", y=-0.3))
        st.plotly_chart(fig, config=hp.PLOT)
        st.subheader("Most endangered")
        top = cf.assign(danger=cf.apply(hp.danger, axis=1)).sort_values(["danger", "net_leverage"], ascending=False).head(3)
        cols = st.columns(3)
        for col, (_, r) in zip(cols, top.iterrows()):
            with col:
                st.markdown(f'<div class="card" style="min-height:132px"><h4>{r["name"]}</h4>{th.badge(r["state"])} {th.stars(int(r["danger"]))}'
                            f'<div class="muted" style="margin:6px 0">{r["sector"]} · {r["net_leverage"]:.1f}x levered</div></div>', unsafe_allow_html=True)
                st.button("Open case file", key=f"top_{r['id']}", on_click=goto, args=("Case File", r["id"]), use_container_width=True)
    with right:
        st.subheader("Town crier")
        ev = sim.events()
        ev = ev[ev["severity"] >= 3].tail(9).iloc[::-1]
        if ev.empty:
            st.caption("No trouble reported yet. Advance time to see who starts to struggle.")
        for r in ev.itertuples():
            tag, color = hp.KIND_TAG.get(r.kind, ("EVENT", th.MUTED))
            st.markdown(f'<div class="crier"><span class="tag" style="color:{color}">{tag}</span>'
                        f'<span class="muted mono" style="font-size:.78rem">{hp.date_label(sim.cfg["start_year"], r.month)}</span><br>{r.detail}</div>',
                        unsafe_allow_html=True)

    with st.expander("Start a new campaign"):
        st.caption("A campaign is one random world. The same number always gives the same world.")
        seed = st.number_input("World number (seed)", min_value=0, max_value=10_000_000, value=int(sim.cfg["seed"]), step=1)
        n = st.slider("Companies", 20, 200, int(sim.cfg["n_companies"]), step=10)
        st.button("Begin campaign", on_click=new_campaign, args=(seed, n))


def page_quest_board(sim: Simulation) -> None:
    st.title("Quest Board")
    st.caption("Each company is a quest. Pick one to study its books, its debt and its covenants.")
    cf = sim.companies_frame()
    cf["danger"] = cf.apply(hp.danger, axis=1)

    f1, f2, f3 = st.columns([2, 2, 1])
    states = f1.multiselect("Status", ["PERFORMING", "WATCHLIST", "DISTRESSED"], default=["WATCHLIST", "DISTRESSED"] if sim.month > 0 else ["PERFORMING", "WATCHLIST", "DISTRESSED"])
    sectors = f2.multiselect("Sector", sorted(cf["sector"].unique()), default=[])
    sort = f3.selectbox("Sort by", ["Danger", "Net leverage", "Liquidity", "Name"])
    view = cf[cf["state"].isin(states)]
    if sectors:
        view = view[view["sector"].isin(sectors)]
    view = view.sort_values({"Danger": "danger", "Net leverage": "net_leverage", "Liquidity": "liquidity", "Name": "name"}[sort],
                            ascending=(sort in ("Name", "Liquidity"))).reset_index(drop=True)
    if view.empty:
        st.info("No companies match these filters.")
        return
    table = pd.DataFrame({"Company": view["name"], "Sector": view["sector"], "Status": view["state"],
                          "Danger": view["danger"].map(lambda n: "★" * n + "☆" * (5 - n)),
                          "Net leverage": view["net_leverage"].round(2), "Coverage": view["coverage"].round(2),
                          "Liquidity $M": view["liquidity"].round(0), "Runway (mo)": view["runway_months"].round(0),
                          "Tranches": view["tranches"]})
    st.caption(f"{len(view)} companies. Click a row, then open its case file.")
    ev = st.dataframe(table, hide_index=True, on_select="rerun", selection_mode="single-row", key="quest_table", height=420)
    rows = ev.selection.rows if ev and ev.selection else []
    if rows:
        r = view.iloc[rows[0]]
        st.markdown(f'<div class="card"><h4>{r["name"]}</h4>{th.badge(r["state"])} {th.stars(int(r["danger"]))} '
                    f'<span class="muted">· {r["sector"]} · {r["tranches"]} tranches · debt ${r["debt"]:,.0f}M</span></div>', unsafe_allow_html=True)
        st.button(f"Open case file: {r['name']}", on_click=goto, args=("Case File", r["id"]))


def page_case_file(sim: Simulation) -> None:
    ss = st.session_state
    st.title("Case File")
    cf = sim.companies_frame()
    ids = cf["id"].tolist()
    names = dict(zip(cf["id"], cf["name"]))
    if ss.get("selected") not in ids:
        worst = cf.assign(d=cf.apply(hp.danger, axis=1)).sort_values("d", ascending=False)["id"].iloc[0]
        ss.selected = worst
    ss.selected = st.selectbox("Company", ids, index=ids.index(ss.selected), format_func=lambda i: f"{names[i]} ({i})")
    co = sim.company(ss.selected)
    row = cf[cf["id"] == co.id].iloc[0]
    h = sim.history()
    ch = h[h["company_id"] == co.id].sort_values("month")

    st.markdown(f'<h3 style="margin-bottom:4px">{co.name}</h3>{th.badge(co.state)} {th.stars(hp.danger(row))} '
                f'<span class="muted">· {SECTORS[co.sector].label} · {co.archetype.replace("_", " ")} · '
                f'driven by: {SECTORS[co.sector].drivers.lower()}</span>', unsafe_allow_html=True)
    st.markdown(f'<div class="card" style="margin:10px 0">{hp.analyst_note(co, h)}</div>', unsafe_allow_html=True)

    m = st.columns(5)
    m[0].metric("LTM EBITDA", f"${row['ltm_ebitda']:,.0f}M")
    m[1].metric("Net leverage", f"{row['net_leverage']:.1f}x")
    m[2].metric("Interest coverage", f"{row['coverage']:.1f}x")
    m[3].metric("Liquidity", f"${row['liquidity']:,.0f}M")
    m[4].metric("Runway", "No burn" if row["runway_months"] >= 99 else f"{row['runway_months']:.0f} mo")

    t1, t2, t3, t4 = st.tabs(["Capital structure", "Health bars", "Financials", "Events"])
    with t1:
        left, right = st.columns([2, 3], gap="large")
        with left:
            st.plotly_chart(hp.debt_tower(co, row["ev"] + max(co.cash, 0), "Debt tower"), config=hp.PLOT)
            st.caption("Bars are debt, senior at the bottom. The gold line is the value available to creditors. "
                       "Where the line cuts a bar, that tranche is the fulcrum.")
        with right:
            rows = []
            for d in co.cs.by_rank():
                rows.append({"Tranche": d.label, "Balance $M": round(d.balance + d.past_due, 1), "Coupon": f"{d.coupon(sim.macro_rows[sim.month]['base_rate']):.2%}"
                             + (" (floating)" if d.floating else "") + (" PIK" if d.pik else ""),
                             "Matures": f"month {d.maturity_month}", "Secured": "Yes" if d.secured else "No",
                             "Past due $M": round(d.past_due, 1)})
            st.dataframe(pd.DataFrame(rows), hide_index=True)
            wf = hp.run_waterfall(co, row["ev"])
            f = wf[wf["fulcrum"]]
            st.markdown(f"**If the company were wound up at today's value (${row['ev']:,.0f}M):** "
                        + (f"the fulcrum is the **{f.iloc[0]['claim']}**, recovering {f.iloc[0]['recovery_pct']:.0f}%." if not f.empty
                           else "every creditor is paid in full."))
            st.button("Try it in the Recovery Lab", on_click=goto, args=("Recovery Lab", co.id))
    with t2:
        st.caption("Covenants are promises to lenders. A full bar is lots of cushion. An empty bar means the company is about to break the promise.")
        from companies.covenants import headroom, metrics
        mt = metrics(co)
        labels = {"max_net_leverage": ("Net leverage must stay below", mt["net_leverage"], "x"),
                  "min_interest_coverage": ("Interest coverage must stay above", mt["coverage"], "x")}
        for cv in co.covenants:
            title, actual, unit = labels[cv.kind]
            hr = headroom(cv, mt)
            color = th.RED if hr < 0.05 else th.AMBER if hr < 0.15 else th.GREEN
            st.markdown(f'**{title} {cv.threshold:.2f}{unit}** · now {actual:.2f}{unit} · '
                        f'{"BREACHED" if cv.breached else f"{hr:.0%} headroom"}', unsafe_allow_html=True)
            st.markdown(th.bar(max(hr, 0) / 0.5, color), unsafe_allow_html=True)
        rw = row["runway_months"]
        runway_text = "cash flow is positive" if rw >= 99 else f"{rw:.0f} months at the current burn"
        st.markdown(f"**Liquidity runway** · {runway_text}")
        st.markdown(th.bar(min(row["runway_months"], 24) / 24, th.RED if row["runway_months"] < 6 else th.AMBER if row["runway_months"] < 12 else th.GREEN),
                    unsafe_allow_html=True)
    with t3:
        a, b = st.columns(2)
        lev_cov = next(c for c in co.covenants if c.kind == "max_net_leverage")
        icr_cov = next(c for c in co.covenants if c.kind == "min_interest_coverage")
        a.plotly_chart(hp.line_chart(ch, "month", [("ltm_ebitda", "LTM EBITDA $M", th.GOLD)], "Earnings power (LTM EBITDA, $M)"), config=hp.PLOT)
        b.plotly_chart(hp.line_chart(ch, "month", [("net_leverage", "Net leverage", th.RED)], "Net leverage vs covenant limit",
                                     hline=lev_cov.threshold, hline_label="covenant limit"), config=hp.PLOT)
        c, d = st.columns(2)
        c.plotly_chart(hp.line_chart(ch, "month", [("coverage", "Interest coverage", th.GREEN)], "Interest coverage vs covenant floor",
                                     hline=icr_cov.threshold, hline_label="covenant floor"), config=hp.PLOT)
        d.plotly_chart(hp.line_chart(ch, "month", [("liquidity", "Liquidity $M", "#4f8fe8"), ("cash", "Cash $M", th.MUTED)], "Liquidity ($M)"), config=hp.PLOT)
        with st.expander("Monthly statements"):
            show = ch[ch["month"] > 0][["month", "revenue", "ebitda", "interest", "tax", "capex", "d_nwc", "amort", "fcf", "net_income", "cash", "debt", "equity"]]
            st.dataframe(show.round(2).iloc[::-1], hide_index=True)
    with t4:
        ev = sim.events()
        ev = ev[ev["company_id"] == co.id].iloc[::-1]
        if ev.empty:
            st.caption("Nothing has happened to this company yet. Advance time.")
        for r in ev.itertuples():
            tag, color = hp.KIND_TAG.get(r.kind, ("EVENT", th.MUTED))
            st.markdown(f'<div class="crier"><span class="tag" style="color:{color}">{tag}</span>'
                        f'<span class="muted mono" style="font-size:.78rem">{hp.date_label(sim.cfg["start_year"], r.month)}</span> &nbsp; {r.detail}</div>',
                        unsafe_allow_html=True)


def _start_challenge(sim: Simulation) -> None:
    ss = st.session_state
    ss.challenge_n = ss.get("challenge_n", 0) + 1
    rng = np.random.default_rng([int(sim.cfg["seed"]), sim.month, ss.challenge_n])
    cf = sim.companies_frame()
    pool = cf[(cf["tranches"] >= 3) & (cf["debt"] > 50)]
    pool = pool[pool["state"] != "PERFORMING"] if (pool["state"] != "PERFORMING").sum() >= 3 else pool
    for _ in range(40):
        r = pool.iloc[int(rng.integers(len(pool)))]
        co = sim.company(r["id"])
        ev = float(r["ev"]) * float(rng.uniform(0.40, 0.95))
        wf = hp.run_waterfall(co, ev)
        f = wf[wf["fulcrum"]]
        if not f.empty and f.iloc[0]["recovery_pct"] > 0.5:
            ss.challenge = {"cid": co.id, "ev": ev, "answer": f.iloc[0]["claim"], "done": False, "pick": None}
            return
    ss.challenge = None


def _submit_challenge(pick: str) -> None:
    ss = st.session_state
    c = ss.challenge
    c["done"], c["pick"] = True, pick
    ss.tries += 1
    if pick == c["answer"]:
        ss.correct += 1
        ss.xp += 25
    else:
        ss.xp += 5


def page_recovery_lab(sim: Simulation) -> None:
    ss = st.session_state
    st.title("Recovery Lab")
    tab1, tab2 = st.tabs(["Fulcrum challenge", "Free play"])

    with tab1:
        st.markdown('<div class="story">The company has failed and its assets are worth a fixed amount. '
                    'Which tranche is the <b>fulcrum</b>: the most senior claim that is not paid in full? '
                    'Win +25 XP. A wrong guess still earns +5 XP, and shows you the full waterfall.</div>', unsafe_allow_html=True)
        c = ss.get("challenge")
        if c is None:
            st.button("Start a challenge", on_click=_start_challenge, args=(sim,), type="primary")
        else:
            co = sim.company(c["cid"])
            left, right = st.columns([2, 3], gap="large")
            with left:
                st.plotly_chart(hp.debt_tower(co, c["ev"] + max(co.cash, 0), co.name), config=hp.PLOT)
            with right:
                st.markdown(f"**{co.name}** · {SECTORS[co.sector].label}")
                st.markdown(f"Value available to creditors: **${c['ev'] + max(co.cash, 0):,.0f}M** (enterprise value ${c['ev']:,.0f}M plus ${max(co.cash, 0):,.0f}M of cash). "
                            f"Admin costs take 4% of the enterprise value first. Secured lenders have liens on 92% of the value.")
                options = [d.label for d in co.cs.by_rank() if d.balance + d.past_due > 1e-6]
                if not c["done"]:
                    pick = st.radio("Which tranche is the fulcrum?", options, index=None)
                    st.button("Lock in my answer", disabled=pick is None, on_click=_submit_challenge, args=(pick,), type="primary")
                else:
                    ok = c["pick"] == c["answer"]
                    wf = hp.run_waterfall(co, c["ev"])
                    cls = "reveal-good" if ok else "reveal-bad"
                    st.markdown(f'<div class="{cls}"><b>{"Correct! +25 XP" if ok else "Not quite. +5 XP"}</b><br>'
                                f'The fulcrum is the <b>{c["answer"]}</b>. Everything senior to it is paid in full, it is the first claim that is not, '
                                f'and everything junior to it gets nothing or very little.</div>', unsafe_allow_html=True)
                    st.plotly_chart(hp.recovery_chart(wf), config=hp.PLOT)
                    st.dataframe(wf[["claim", "amount", "paid", "recovery_pct", "note"]].round(1), hide_index=True)
                    st.button("Next challenge", on_click=_start_challenge, args=(sim,), type="primary")

    with tab2:
        cf = sim.companies_frame()
        ids = cf["id"].tolist()
        names = dict(zip(cf["id"], cf["name"]))
        if ss.get("selected") not in ids:
            ss.selected = ids[0]
        cid = st.selectbox("Company", ids, index=ids.index(ss.selected), format_func=lambda i: f"{names[i]} ({i})", key="lab_company")
        co = sim.company(cid)
        row = cf[cf["id"] == cid].iloc[0]
        cur = float(row["ev"])
        c1, c2, c3 = st.columns(3)
        pct = c1.slider("Enterprise value, % of today's estimate", 20, 150, 70, step=5)
        admin = c2.slider("Admin and legal costs, % of value", 0, 12, 4)
        coll = c3.slider("Share of value covered by secured liens", 60, 100, 92)
        ev = cur * pct / 100
        from credit.recovery import claims_from_structure, waterfall
        wf = waterfall(ev, max(co.cash, 0), claims_from_structure(co.cs), admin_costs=admin / 100 * ev, secured_collateral_share=coll / 100)
        left, right = st.columns([2, 3], gap="large")
        with left:
            st.plotly_chart(hp.debt_tower(co, ev + max(co.cash, 0), f"{co.name}"), config=hp.PLOT)
        with right:
            st.plotly_chart(hp.recovery_chart(wf), config=hp.PLOT)
            f = wf[wf["fulcrum"]]
            st.markdown(f"**Fulcrum:** {f.iloc[0]['claim']}" if not f.empty else "**Everyone is paid in full.** Equity keeps the rest.")
            eq = float(wf[wf["claim"] == "Equity"]["paid"].iloc[0])
            st.caption(f"Equity receives ${eq:,.0f}M. Total paid out ${wf['paid'].sum():,.0f}M equals value available after admin costs.")
        st.dataframe(wf[["claim", "amount", "paid", "recovery_pct", "note"]].round(1), hide_index=True)


def page_codex(sim: Simulation) -> None:
    st.title("Codex")
    st.caption("The rules of the realm, in plain English.")
    for term, text in hp.CODEX:
        st.markdown(f'<div class="card" style="margin-bottom:10px"><h4>{term}</h4><span class="muted">{text}</span></div>', unsafe_allow_html=True)


# ---------------------------------------------------------------- main
DESK_PAGES = ["Desk", "Trading Floor", "Situation Room", "Workbook", "Positions",
              "Scorecard", "Library"]
DRILL_PAGES = ["Market Map", "Recovery Lab"]


def _pick_desk() -> None:
    """Only a real click on the desk radio changes the page."""
    st.session_state.page = st.session_state.desk_nav


def _goto_drill(p: str) -> None:
    """Callbacks run before the widgets are built, which is the only place desk_nav can be cleared."""
    st.session_state.page = p
    st.session_state.desk_nav = None


def _desk_sidebar() -> None:
    from analysis.portfolio import START_NAV
    from analysis.steps import STEPS
    from dashboard import state as S
    from situations.library import CASES
    ss = st.session_state
    with st.sidebar:
        st.markdown("## Distressed")
        st.caption("Credit and distressed investing, practised")
        bk = ss.book
        nav = bk.nav()
        ret = nav / START_NAV - 1
        colour = th.GREEN if ret >= 0 else th.RED
        st.markdown(f'<div class="card"><h4>{ss.analyst}</h4>'
                    f'<span class="muted">NAV</span> '
                    f'<span class="mono" style="font-size:1.25rem">${nav:,.1f}M</span> '
                    f'<span class="mono" style="color:{colour}">{ret:+.1%}</span><br>'
                    f'<span class="muted mono" style="font-size:.78rem">'
                    f'cash ${bk.cash:,.0f}M · {len(bk.closed)}/{len(CASES)} cases closed</span></div>',
                    unsafe_allow_html=True)
        ss.analyst = st.text_input("Your name", ss.analyst, label_visibility="collapsed")

        st.markdown("##### Desk")
        cur = ss.get("page", DESK_PAGES[0])
        st.radio("Desk", DESK_PAGES, label_visibility="collapsed",
                 index=DESK_PAGES.index(cur) if cur in DESK_PAGES else None,
                 key="desk_nav", on_change=_pick_desk)

        s_id = ss.get("case")
        if s_id:
            from situations.library import get_case
            w = S.work(s_id)
            st.markdown("##### Current case")
            st.markdown(f"**{get_case(s_id).name}**")
            st.progress(len(w.steps_done) / len(STEPS),
                        text=f"{len(w.steps_done)}/{len(STEPS)} steps")

        st.markdown("##### Drills")
        for p in DRILL_PAGES:
            st.button(p, key=f"nav_{p}", width="stretch", on_click=_goto_drill, args=(p,))


def main() -> None:
    st.set_page_config(page_title="Distressed", page_icon="\u2694\ufe0f", layout="wide")
    th.inject()
    init_state()
    from dashboard import state as S
    S.init()
    page = st.session_state.get("page", "Desk")
    _desk_sidebar()
    page = st.session_state.get("page", "Desk")

    if page in DESK_PAGES:
        from dashboard.pages import (book_page, desk, floor, library_page, room, score_page,
                                     workbook)
        {"Desk": desk.render, "Trading Floor": floor.render, "Situation Room": room.render,
         "Workbook": workbook.render, "Positions": book_page.render,
         "Scorecard": score_page.render, "Library": library_page.render}[page]()
    else:
        sim = ensure_sim()
        if page == "Market Map":
            page_guild_hall(sim)
            st.divider()
            page_quest_board(sim)
        else:
            page_recovery_lab(sim)
