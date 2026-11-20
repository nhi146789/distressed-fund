"""The campaign in session state, saved to disk after anything that changes it.

A career survives the browser being closed, so every action writes the save file. The
world is registered with the case library on first use, which is what lets the Situation
Room, the Workbook and the Scorecard work on a generated name without knowing it is one.
"""
from __future__ import annotations

from datetime import date

import streamlit as st

from career.model import Career
from career.world import World
from situations.library import register

N_PROCEDURAL = 48


def world() -> World:
    if "world" not in st.session_state:
        w = World(n_proc=N_PROCEDURAL)
        register(w.case(l.case_id) for l in w.schedule())
        st.session_state.world = w
    return st.session_state.world


def career() -> Career:
    """Load the save, or open a new campaign. Catches up on days passed since last played."""
    if "career" in st.session_state:
        return st.session_state.career
    w = world()
    c = Career.load()
    today = date.today()
    if c is None:
        c = Career()
        c.clock.ensure_started(today)
        w.open_campaign(c)
        st.session_state.caught_up = []
        c.save()
    else:
        days = c.clock.catch_up(today)
        st.session_state.caught_up = w.catch_up(c, days) if days else []
        if days:
            c.save()
    st.session_state.career = c
    return c


def save() -> None:
    if "career" in st.session_state:
        st.session_state.career.save()


def end_day() -> None:
    """One day passes. The world moves; nothing on your desk is decided without you."""
    c, w = career(), world()
    c.clock.advance(1, c.character.hours_per_day)
    st.session_state.caught_up = w.catch_up(c, 1)
    save()


def restart() -> None:
    from career.model import SAVE_PATH
    SAVE_PATH.unlink(missing_ok=True)
    for k in ("career", "caught_up"):
        st.session_state.pop(k, None)


def playable():
    """Every name the player can open: the authored cases plus whatever the career has
    put on the screen. The Trading Floor, the Situation Room and the Workbook all list
    this, so a generated name is a first-class case everywhere, not a second tier.
    """
    from situations.library import CASES
    w = world()
    try:
        c = career()
    except Exception:
        return list(CASES)
    live = [w.case(l.case_id) for l in w.live(c.clock.world_day)]
    seen, out = set(), []
    for s in list(CASES) + live:
        if s.id not in seen:
            seen.add(s.id)
            out.append(s)
    # Screened names first, then the rest: the floor should open on what you are working on.
    out.sort(key=lambda s: (not c.knowledge.has(s.id, "screened"), s.difficulty, s.name))
    return out
