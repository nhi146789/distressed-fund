"""The one decision available while a case is running: join the lender group, or stay out."""
from __future__ import annotations

import streamlit as st

from situations.library import get_case


def group_card(case_id: str) -> None:
    """The one real decision during a live case: join the lender group or stay out."""
    s = get_case(case_id)
    ss = st.session_state
    from credit.lme import available_structures
    structs = [x for x in available_structures(s.docs) if x.available]
    if not structs:
        return
    needs_vote = any(x.needs_vote for x in structs)
    joined = ss.book.joined_group.get(case_id, False)
    with st.container(border=True):
        st.markdown(f"**{s.name} · lender group**")
        if joined:
            st.success("You are in the group. You will be included in anything it negotiates.")
        else:
            st.caption(
                "An ad hoc group is organising. Joining means you are inside any exchange it agrees, and "
                "restricted from trading while you hold private information. Staying out keeps you liquid "
                + ("and exposed, if a majority does a deal without you."
                   if needs_vote else
                   "— though note the structures available here may not need a lender vote at all."))
            if st.button("Join the lender group", key=f"jg_{case_id}"):
                ss.book.joined_group[case_id] = True
                st.rerun()


