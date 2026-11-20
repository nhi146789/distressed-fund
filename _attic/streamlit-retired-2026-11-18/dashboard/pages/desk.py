"""The Desk: the day loop.

This is the page the career is played on. It answers three questions, in order:

1. What happened while I was away? — the inbox, with decisions that waited for you first.
2. What is on the screen? — every name that has arrived, with how much work you have done
   on each, which is the only column that matters when you are choosing.
3. What am I doing with today's eight hours? — the action list for the selected name.

The day ends when you say so. Nothing on this page resolves a situation: committing a
recommendation and running the tape still happens on the Trading Floor, which is the right
separation, because a decision should be taken deliberately and not as a side effect of
the clock.
"""
from __future__ import annotations

import streamlit as st

from career.actions import RESEARCH, do, offers

from dashboard import career_state as CS
from dashboard import theme as th
from dashboard import ui

STAGE_KIND = {"Early stress": "warn", "Deteriorating": "bad", "Cyclical trough": "accent",
              "Post-LME": "bad", "In Chapter 11": "bad"}


# --------------------------------------------------------------------------- callbacks
def _act(case_id: str, case_name: str, key: str, stage: str) -> None:
    c = CS.career()
    res = do(c, case_id, case_name, key, stage)
    st.session_state.last_result = res
    # Going restricted is a fact about the book as well as the career: the Trading Floor
    # has to know you cannot trade this name any more.
    if res.ok and key == "join_group":
        from dashboard import state as S
        S.book().joined_group[case_id] = True
    CS.save()


def _select(case_id: str) -> None:
    st.session_state.desk_case = case_id
    st.session_state.case = case_id          # the Situation Room and Workbook follow along
    st.session_state.last_result = None


def _read_all() -> None:
    c = CS.career()
    for m in c.inbox:
        if not m.parked:
            m.unread = False
    CS.save()


def _resolve(idx: int) -> None:
    c = CS.career()
    c.resolve_parked(c.inbox[idx])
    CS.save()


# --------------------------------------------------------------------------- pieces
def _banner(c) -> None:
    ch = c.character
    nxt = ch.next_rank
    ui.kpi_band([
        {"label": "Date", "value": c.clock.world_date().strftime("%d %b %Y"),
         "note": f"Day {c.clock.world_day} on the desk"},
        {"label": "Hours left today", "value": f"{c.clock.hours_left:g}",
         "note": f"of {ch.hours_per_day:g}",
         "kind": "bad" if c.clock.hours_left < 1 else "good"},
        {"label": "Rank", "value": ch.rank,
         "note": f"{ch.xp:,} XP" + (f" · {nxt[1] - ch.xp:,} to {nxt[0]}" if nxt else " · top of the house")},
        {"label": "Risk budget", "value": f"${ch.capital:,.0f}M",
         "note": "the most the committee will let you run"},
        {"label": "Covering", "value": f"{len(c.covered)}",
         "note": f"{len(c.unread())} unread" if c.unread() else "inbox clear"},
    ])
    bars = "".join(
        f'<div class="statline"><span class="statname">{name}</span>'
        f'{ui.meter(val / 100, colour, 8)}<span class="statval">{val}</span></div>'
        for name, val, colour in [("Standing", ch.standing, th.ACCENT),
                                  ("Street", ch.street, th.GREEN),
                                  ("Credibility", ch.credibility, th.GOLD)])
    st.markdown(
        '<style>.statline{display:flex;align-items:center;gap:10px;margin:3px 0}'
        '.statname{width:92px;font-size:11px;letter-spacing:.06em;text-transform:uppercase;'
        'opacity:.66}.statline .meter{flex:1}.statval{width:28px;text-align:right;'
        'font-variant-numeric:tabular-nums;font-size:12px;opacity:.8}</style>' + bars,
        unsafe_allow_html=True)
    st.caption("Standing opens lender groups and gets counsel to call back. Street is who tells "
               "you where the paper is. Credibility is how much size the committee approves. "
               "None of them makes your analysis right.")


def _inbox(c) -> None:
    parked = [(i, m) for i, m in enumerate(c.inbox) if m.parked]
    if parked:
        ui.section("Waiting for you", "decisions",
                   note="These do not expire. Nothing was decided while you were away.")
        for i, m in parked:
            with st.container(border=True):
                st.markdown(f"**{m.subject}** · {m.sender} · day {m.day}")
                st.markdown(m.body)
                st.button("Handled", key=f"park_{i}", on_click=_resolve, args=(i,))

    unread = [m for m in c.inbox if m.unread and not m.parked]
    ui.section("Inbox", f"{len(unread)} unread" if unread else "clear",
               note="The most recent eight. Older mail is in the news tape on each name."
               if len(unread) > 8 else None)
    if unread:
        st.button("Mark all read", on_click=_read_all)
    for m in reversed((unread or [m for m in c.inbox if not m.parked])[-8:]):
        with st.expander(f"{'● ' if m.unread else ''}{m.subject} — {m.sender}, day {m.day}",
                         expanded=False):
            st.markdown(m.body)
            if m.case_id:
                st.button("Open this name", key=f"open_{id(m)}", on_click=_select,
                          args=(m.case_id,))


def _screen(c, w) -> None:
    live = w.live(c.clock.world_day)
    ui.section("The screen", f"{len(live)} name{'s' if len(live) != 1 else ''}",
               note="Work done is the only column that matters when you are choosing. You "
                    "cannot cover all of these, and deciding which to drop is the job.")
    rows = []
    for l in live:
        s = w.case(l.case_id)
        done = sum(1 for k in RESEARCH if c.knowledge.has(s.id, k))
        cheap = min(t.mid for t in s.tranches)
        rows.append({
            "id": s.id, "name": s.name, "sector": s.sector, "stage": s.stage,
            "px": cheap, "done": done,
            "size": c.ic_approved.get(s.id),
            "deep": "authored" if l.authored else "",
            "screened": c.knowledge.has(s.id, "screened")})
    rows.sort(key=lambda r: (-r["done"], r["px"]))

    ui.table(rows, [
        {"key": "id", "label": "", "width": "52px", "nowrap": True,
         "fmt": lambda v, r: f'<b>{v}</b>', "html": True},
        {"key": "name", "label": "Name", "nowrap": True, "html": True,
         "fmt": lambda v, r: ((ui.esc(v) if r["screened"] else
                               f'<span style="opacity:.55">{ui.esc(v)}</span>')
                              + (f' <span style="color:{th.ACCENT};font-size:10px;'
                                 f'letter-spacing:.08em">DEEP</span>' if r["deep"] else ''))},
        {"key": "sector", "label": "Sector", "nowrap": True,
         "fmt": lambda v, r: f'<span style="opacity:.7">{ui.esc(v)}</span>', "html": True},
        {"key": "stage", "label": "Stage", "nowrap": True,
         "fmt": lambda v, r: ui.chip(v, STAGE_KIND.get(v, "neutral")), "html": True},
        {"key": "px", "label": "Cheapest", "align": "r", "fmt": ",.1f",
         "colour": lambda v, r: th.RED if v < 55 else (th.AMBER if v < 80 else th.GREEN)},
        {"key": "done", "label": "Work done", "align": "c", "nowrap": True,
         "fmt": lambda v, r: ('<span style="letter-spacing:2px">'
                              + "●" * v + f'<span style="opacity:.25">{"○" * (6 - v)}</span></span>'),
         "html": True},
        {"key": "size", "label": "Approved", "align": "r",
         "fmt": lambda v, r: f"${v:,.0f}M" if v else "—"},
    ], zebra=True, compact=True)

    labels = {r["id"]: f'{r["id"]} — {r["name"]}' for r in rows}
    current = st.session_state.get("desk_case") or rows[0]["id"]
    pick = st.selectbox("Work on", list(labels), format_func=lambda k: labels[k],
                        index=list(labels).index(current) if current in labels else 0,
                        key="desk_pick")
    if pick != st.session_state.get("desk_case"):
        _select(pick)


def _today(c, w) -> None:
    cid = st.session_state.get("desk_case")
    if not cid:
        return
    s = w.case(cid)
    ui.section(s.name, f"{s.sector} · {s.stage} · as of {s.as_of}", note=s.one_liner)

    short = {"filings": "Filings", "capstruct": "Capital structure", "industry": "Industry",
             "model": "Your forecast", "comps": "Valuation", "docs": "Credit agreement"}
    chips = "".join(ui.chip(short[k], "good" if c.knowledge.has(cid, k) else "neutral")
                    for k in RESEARCH)
    st.markdown(f'<div style="margin:2px 0 10px">{chips}</div>', unsafe_allow_html=True)
    if cid in c.ic_approved:
        ui.callout(f"The committee has approved ${c.ic_approved[cid]:,.1f}M of risk in this name. "
                   f"Trade it on the Trading Floor.", "good", "Approved")

    res = st.session_state.get("last_result")
    if res is not None:
        ui.callout(res.detail + ("\n\n" + " · ".join(res.notes) if res.notes else ""),
                   "good" if res.ok else "warn", res.headline)

    st.markdown("###### Today")
    all_offers = offers(c, cid, s.stage)
    if not all_offers:
        st.caption("Nothing left to do on this name. Trade it, or pick another.")
    for o in all_offers:
        a = o.action
        col1, col2 = st.columns([5, 2])
        with col1:
            dim = "" if o.available else "opacity:.45;"
            st.markdown(f"<div style='{dim}'><b>{ui.esc(a.label)}</b> · {a.hours:g}h<br>"
                        f"<span style='opacity:.7;font-size:13px'>{ui.esc(a.blurb)}</span></div>",
                        unsafe_allow_html=True)
        with col2:
            if o.available:
                st.button("Do it", key=f"do_{cid}_{a.key}", width="stretch",
                          on_click=_act, args=(cid, s.name, a.key, s.stage))
            else:
                # A reason reads better as a line of text than as a truncated button label.
                st.markdown(f"<div style='font-size:12px;opacity:.55;padding-top:6px'>"
                            f"{ui.esc(o.reason)}</div>", unsafe_allow_html=True)


# --------------------------------------------------------------------------- the page
def render() -> None:
    c, w = CS.career(), CS.world()

    caught = st.session_state.get("caught_up")
    if caught:
        ui.callout("While you were away: " + "; ".join(caught) + ".",
                   "accent", "The world moved, your desk did not")

    _banner(c)
    st.divider()

    _screen(c, w)
    st.divider()

    left, right = st.columns([5, 4], gap="large")
    with left:
        _today(c, w)
    with right:
        _inbox(c)
        st.divider()
        nxt = w.next_arrival(c.clock.world_day)
        if nxt:
            days = nxt.arrival_day - c.clock.world_day
            st.caption(f"The next name is being shown in {days} day{'s' if days != 1 else ''}.")
        st.button("End the day", width="stretch", type="primary", on_click=CS.end_day)
        st.caption("A day passes, the news runs, and your hours reset. You can also just come "
                   "back tomorrow: the world keeps the real calendar either way.")
        with st.expander("Start a new career"):
            st.caption("This deletes the save file. The world is the same; your record is not.")
            st.button("Delete and start again", on_click=CS.restart)
