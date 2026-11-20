"""Session state for the desk: one book, one piece of work per case, one tape per case."""
from __future__ import annotations

import streamlit as st

from analysis.portfolio import Book
from analysis.scorecard import CaseWork
from situations.library import CASES, get_case

RESEARCH, RUNNING, RESOLVED = "research", "running", "resolved"


def init() -> None:
    ss = st.session_state
    ss.setdefault("book", Book())
    ss.setdefault("works", {})
    ss.setdefault("phase", {})
    ss.setdefault("cursor", {})
    ss.setdefault("tape_live", True)
    ss.setdefault("case", CASES[0].id)
    ss.setdefault("analyst", "New analyst")
    ss.setdefault("page", "Desk")
    ss.setdefault("wb", {})            # workbook inputs per case
    for s in CASES:
        ss.phase.setdefault(s.id, RESEARCH)
        ss.cursor.setdefault(s.id, 0)


def book() -> Book:
    return st.session_state.book


def work(case_id: str) -> CaseWork:
    w = st.session_state.works.get(case_id)
    if w is None:
        w = CaseWork(case_id)
        st.session_state.works[case_id] = w
    return w


def phase(case_id: str) -> str:
    return st.session_state.phase.get(case_id, RESEARCH)


def set_phase(case_id: str, p: str) -> None:
    st.session_state.phase[case_id] = p


def history(case_id: str):
    """News up to and including the case date."""
    return [n for n in get_case(case_id).news if n.day <= 0]


def future(case_id: str):
    return [n for n in get_case(case_id).news if n.day > 0]


def revealed(case_id: str):
    """Everything the player is allowed to see right now."""
    return history(case_id) + future(case_id)[: st.session_state.cursor.get(case_id, 0)]


def advance_tape(case_id: str) -> bool:
    """Reveal one more future item. Returns True when the tape is finished."""
    fut = future(case_id)
    c = st.session_state.cursor.get(case_id, 0)
    if c < len(fut):
        st.session_state.cursor[case_id] = c + 1
        return c + 1 >= len(fut)
    return True


def reset_all() -> None:
    for k in ("book", "works", "phase", "cursor", "wb"):
        st.session_state.pop(k, None)
    init()
