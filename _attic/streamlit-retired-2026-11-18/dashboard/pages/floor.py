"""The trading floor: what is on the desk, what is on the tape, and the order ticket."""
from __future__ import annotations

import pandas as pd
import streamlit as st

from analysis.metrics import credit_ratios, market_implied_ev
from credit.bondmath import return_to_recovery, tranche_analytics, yield_is_meaningful
from dashboard import ui
from dashboard import state as S
from dashboard import theme as th
from dashboard.helpers import KIND_TAG
from dashboard.group import group_card
from situations.library import CASES, get_case

IMPACT_COLOR = {"bullish": th.GREEN, "bearish": th.RED, "neutral": th.MUTED}


def _tape_item(n, start_label: str) -> str:
    c = IMPACT_COLOR.get(n.impact, th.MUTED)
    when = "today" if n.day == 0 else (f"{abs(n.day)}d ago" if n.day < 0 else f"+{n.day}d")
    noise = '' if n.signal else ' <span class="tag" style="color:#e9b050">SINGLE SOURCE</span>'
    return (f'<div class="crier"><span class="tag" style="color:{c}">{n.source}</span>'
            f'<span class="muted mono" style="font-size:.74rem">{when}</span>{noise}<br>'
            f'<b>{n.headline}</b><br><span class="muted">{n.body}</span></div>')


@st.fragment(run_every=4)
def _live_tape(case_id: str) -> None:
    """Re-renders every four seconds. In research mode it just breathes; in run mode it advances."""
    ss = st.session_state
    ph = S.phase(case_id)
    if ph == S.RUNNING and ss.tape_live:
        done = S.advance_tape(case_id)
        if done:
            S.set_phase(case_id, S.RESOLVED)
            ss.book.resolve(case_id)
    items = S.revealed(case_id)[::-1]
    head = ("Live" if ph == S.RUNNING and ss.tape_live else
            "Resolved" if ph == S.RESOLVED else "Archive")
    dot = th.RED if head == "Live" else th.MUTED
    st.markdown(f'<span class="lbl" style="color:{dot}">● {head} tape</span>', unsafe_allow_html=True)
    if ph == S.RUNNING:
        fut = S.future(case_id)
        st.progress(min(1.0, ss.cursor.get(case_id, 0) / max(1, len(fut))),
                    text=f"{ss.cursor.get(case_id, 0)} of {len(fut)} events")
    st.markdown("".join(_tape_item(n, "") for n in items[:14]), unsafe_allow_html=True)


def render() -> None:
    ss = st.session_state
    st.title("Trading Floor")
    from dashboard.career_state import playable
    cases = playable()

    # ------------------------------------------------- the desk
    rows = []
    for s_ in cases:
        r = credit_ratios(s_)
        rows.append({"name": s_.name, "sector": s_.sector, "stage": s_.stage, "diff": s_.difficulty,
                     "ebitda": s_.ltm.adjusted_ebitda, "lev": r["Net leverage"],
                     "cov": r["Interest coverage"], "liq": s_.liquidity,
                     "status": S.phase(s_.id), "exp": ss.book.case_exposure(s_.id)})
    ui.section("The desk", eyebrow="Six live situations",
               note="Each one sits at a different point in a distress cycle. Pick one below and work it.")
    ui.table(rows, [
        {"key": "name", "label": "Case", "width": "19%", "nowrap": True},
        {"key": "stage", "label": "Stage", "nowrap": True,
         "fmt": lambda v: ui.chip(v, {"Early stress": "warn", "Deteriorating": "warn",
                                      "Cyclical trough": "neutral", "In Chapter 11": "bad",
                                      "Pre-LME": "bad", "Post-LME, re-defaulting": "bad"}.get(v, "neutral")),
         "html": True},
        {"key": "diff", "label": "Diff", "fmt": lambda v: "\u2605" * v + "\u2606" * (5 - v)},
        {"key": "ebitda", "label": "LTM EBITDA", "align": "r", "fmt": lambda v: f"${v:,.0f}M"},
        {"key": "lev", "label": "Net lev", "align": "r", "fmt": ",.1f",
         "colour": lambda v, r: th.RED if v > 7 else th.AMBER if v > 5 else th.GREEN},
        {"key": "cov", "label": "Coverage", "align": "r", "fmt": ",.2f",
         "colour": lambda v, r: th.RED if v < 1.2 else th.AMBER if v < 1.8 else th.GREEN},
        {"key": "liq", "label": "Liquidity", "align": "r", "fmt": lambda v: f"${v:,.0f}M"},
        {"key": "status", "label": "Status",
         "fmt": lambda v: ui.chip({"research": "Open", "running": "Running",
                                   "resolved": "Closed"}[v],
                                  {"research": "accent", "running": "warn", "resolved": "neutral"}[v]),
         "html": True},
        {"key": "exp", "label": "Exposure", "align": "r",
         "fmt": lambda v: f"${v:,.1f}M" if v else "\u2014"},
    ])
    picked = st.selectbox("Work on", [c.id for c in cases],
                          index=[c.id for c in cases].index(ss.case),
                          format_func=lambda i: next(c.name for c in cases if c.id == i),
                          key="floor_pick")
    ss.case = picked

    s = get_case(ss.case)
    st.divider()
    r = credit_ratios(s)
    st.markdown(f'### {s.name} <span class="muted" style="font-size:1rem">\u00b7 {s.sector} '
                f'\u00b7 as of {s.as_of}</span>', unsafe_allow_html=True)
    ui.kpi_band([
        {"label": "LTM EBITDA", "value": f"${s.ltm.adjusted_ebitda:,.0f}M",
         "note": f"${s.ltm.ebitda:,.0f}M as reported"},
        {"label": "Net leverage", "value": f"{r['Net leverage']:,.1f}x",
         "kind": "bad" if r["Net leverage"] > 7 else "warn" if r["Net leverage"] > 5 else "good",
         "note": f"{r['Secured leverage']:,.1f}x through the secured debt"},
        {"label": "Interest coverage", "value": f"{r['Interest coverage']:,.2f}x",
         "kind": "bad" if r["Interest coverage"] < 1.2 else "warn" if r["Interest coverage"] < 1.8 else "good",
         "note": f"${s.ltm.interest:,.0f}M of interest"},
        {"label": "Liquidity", "value": f"${s.liquidity:,.0f}M",
         "note": f"${s.ltm.cash:,.0f}M cash + ${max(0, s.abl_commitment - s.abl_drawn):,.0f}M undrawn"},
        {"label": "Free cash flow", "value": f"${s.ltm.fcf:,.0f}M",
         "kind": "bad" if s.ltm.fcf < 0 else "good",
         "note": "last twelve months"},
        {"label": "Market implied EV", "value": f"${market_implied_ev(s):,.0f}M",
         "note": f"against ${s.total_debt + s.abl_drawn:,.0f}M of debt at face"},
    ])
    st.markdown(f'<div class="card">{s.one_liner}<br><span class="muted">'
                f'{s.situation.splitlines()[0]}</span></div>', unsafe_allow_html=True)

    left, right = st.columns([3, 2], gap="large")

    # ------------------------------------------------- market and ticket
    with left:
        ui.section("Market", eyebrow="Quotes and analytics")
        wk = max(4, s.hidden.weeks_to_resolution)
        months_out = max(1, round(wk / 4.33))
        q = []
        for t in s.tranches:
            a = tranche_analytics(t)
            q.append({"name": t.name, "rank": t.seniority_label, "face": t.amount,
                      "cpn": t.coupon, "mat": t.maturity, "bid": t.bid, "ask": t.ask,
                      "ytm": a.ytm if yield_is_meaningful(a) else None,
                      "spread": a.spread_bp if yield_is_meaningful(a) else None,
                      "cy": a.current_yield, "flat": a.trades_flat, "a": a})
        ui.table(q, [
            {"key": "name", "label": "Instrument", "width": "34%", "nowrap": True},
            {"key": "cpn", "label": "Coupon", "nowrap": True},
            {"key": "mat", "label": "Matures", "nowrap": True},
            {"key": "face", "label": "Face", "align": "r", "fmt": lambda v: f"${v:,.0f}M"},
            {"key": "bid", "label": "Bid", "align": "r", "fmt": ",.2f"},
            {"key": "ask", "label": "Ask", "align": "r", "fmt": ",.2f"},
        ], compact=True)
        st.markdown('<div style="height:10px"></div>', unsafe_allow_html=True)
        ui.table(q, [
            {"key": "name", "label": "Analytics", "width": "34%", "nowrap": True},
            {"key": "rank", "label": "Ranks", "nowrap": True},
            {"key": "cy", "label": "Current yld", "align": "r", "fmt": lambda v: f"{v:,.1%}"},
            {"key": "ytm", "label": "Yield to mat", "align": "r",
             "fmt": lambda v: f"{v:,.1%}" if v is not None else "n.m.",
             "colour": lambda v, r: th.MUTED if v is None else th.INK},
            {"key": "spread", "label": "Spread", "align": "r",
             "fmt": lambda v: f"{v:,.0f}bp" if v is not None else "\u2014",
             "colour": lambda v, r: th.MUTED if v is None else th.INK},
        ], compact=True)
        if any(x["ytm"] is None and not x["flat"] for x in q):
            ui.callout(
                "Where the yield reads <b>n.m.</b>, the arithmetic still works but the answer is not "
                "meaningful. A loan at 61 with a year to run computes to a 68% yield to maturity, and "
                "nobody expects to be paid at par. Below about 70 cents the market has stopped pricing "
                "to maturity and started pricing to a recovery, so the number that matters is the one "
                "below: what you make between here and the resolution.",
                kind="warn", title="Why some yields say n.m.")
        if any(x["flat"] for x in q):
            ui.callout("Paper in default trades <b>flat</b>: the buyer pays no accrued interest. Before "
                       "default you pay principal plus accrued, which on $1mm of an 8.625% bond held 90 "
                       "days is an extra $21,562.50.", kind="neutral", title="Trading flat")

        with st.expander("Position sizing and what you make at different recoveries"):
            rr = []
            for t in s.tranches:
                for rec in (20, 40, 60, 80, 100):
                    pass
                rr.append({"name": t.name, "ask": t.ask,
                           "be": t.ask,
                           **{f"r{rec}": return_to_recovery(t.ask, rec, months_out).total_return
                              for rec in (20, 40, 60, 80, 100)}})
            ui.table(rr, [
                {"key": "name", "label": "If it resolves at", "width": "26%"},
                {"key": "ask", "label": "Ask", "align": "r", "fmt": ",.2f"},
                {"key": "be", "label": "Breakeven recovery", "align": "r", "fmt": lambda v: f"{v:,.0f}c"},
            ] + [{"key": f"r{rec}", "label": f"{rec}c", "align": "r",
                  "fmt": lambda v: f"{v:+,.0%}",
                  "colour": lambda v, r: th.GREEN if v > 0 else th.RED} for rec in (20, 40, 60, 80, 100)])
            st.caption(f"Total return from today's ask to each recovery, over roughly {months_out} months. "
                       "Your breakeven is simply the price you pay.")

        with st.expander("Who holds this paper, and how it trades"):
            for t in s.tranches:
                st.markdown(f"**{t.name}** \u2014 {t.note}")
            if s.equity.shares:
                st.markdown(f"**Common equity** \u2014 {s.equity.note}")
        if s.equity.shares:
            st.caption(f"Common equity: {s.equity.shares:,.0f}M shares at "
                       f"${s.equity.bid:,.2f} / ${s.equity.ask:,.2f}.")

        ph = S.phase(s.id)
        if ph == S.RESOLVED:
            st.success("This case is closed. Open **Positions** for the debrief.")
        elif ph == S.RUNNING:
            st.warning("You have committed. Trading is closed in this name and the tape is running.")
            w = S.work(s.id)
            held = [(tid, p) for (cid, tid), p in ss.book.positions.items()
                    if cid == s.id and p.face != 0]
            st.markdown('<span class="lbl">Your position going in</span>', unsafe_allow_html=True)
            if held:
                st.dataframe(pd.DataFrame([{
                    "Instrument": "Common equity" if tid == "EQUITY" else s.tranche(tid).name,
                    "Side": "Long" if p.face > 0 else "Short",
                    "Face $M": abs(p.face), "Entry": round(p.avg_price, 2)} for tid, p in held]),
                    hide_index=True)
            else:
                st.caption("Flat. You committed without a position, which is a legitimate call.")
            st.caption(f"Recommendation: **{(w.recommendation or 'none').title()}** · "
                       f"conviction {w.conviction}/5")
            group_card(s.id)
        else:
            st.markdown('<span class="lbl">Order ticket</span>', unsafe_allow_html=True)
            opts = {t.id: t.name for t in s.tranches}
            if s.equity.shares:
                opts["EQUITY"] = "Common equity"
            c1, c2, c3 = st.columns([3, 2, 2])
            tid = c1.selectbox("Instrument", list(opts), format_func=lambda k: opts[k], key=f"tk_{s.id}")
            side = c2.radio("Side", ["buy", "sell"], horizontal=True, key=f"sd_{s.id}",
                            format_func=lambda x: "Buy" if x == "buy" else "Sell / short")
            size = c3.number_input("Size $M", min_value=1.0, max_value=400.0, value=25.0, step=5.0,
                                   key=f"sz_{s.id}")
            px = ss.book.fill_price(s, tid, side, size)
            mid = (ss.book.quote(s, tid)[0] + ss.book.quote(s, tid)[1]) / 2
            slip = abs(px - mid)
            unit = "$" if tid == "EQUITY" else ""
            st.caption(f"Estimated fill {unit}{px:,.2f} · {slip:,.2f} away from mid · "
                       f"cash ${ss.book.cash:,.1f}M · gross "
                       f"{ss.book.gross() / max(ss.book.nav(), 1):.0%} of 150%")
            if st.button("Execute", type="primary", key=f"go_{s.id}"):
                ok, msg = ss.book.execute(s.id, tid, side, size)
                (st.success if ok else st.error)(msg)

            if ph == S.RESEARCH:
                st.divider()
                st.markdown('<span class="lbl">Commit and run the tape</span>', unsafe_allow_html=True)
                st.caption("When you are done analysing, commit a recommendation and the news runs forward "
                           "to the resolution. You cannot trade this case once it starts.")
                w = S.work(s.id)
                r1, r2 = st.columns([3, 2])
                rec = r1.radio("Recommendation", ["long", "short", "pass"], horizontal=True,
                               key=f"rec_{s.id}",
                               format_func=lambda x: {"long": "Long", "short": "Short",
                                                      "pass": "Pass"}[x])
                conv = r2.slider("Conviction", 1, 5, 3, key=f"cv_{s.id}")
                if st.button("Commit and run", key=f"run_{s.id}"):
                    w.recommendation = rec
                    w.conviction = conv
                    ss.book.committed[s.id] = True
                    S.set_phase(s.id, S.RUNNING)
                    st.rerun()

    # ------------------------------------------------- the tape
    with right:
        _live_tape(s.id)
        st.toggle("Tape running", key="tape_live",
                  help="Turn this off to stop the tape advancing while you read.")
