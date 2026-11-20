"""The workbook: editable templates that compute as you type, and an Excel export."""
from __future__ import annotations

import io

import pandas as pd
import streamlit as st

from analysis import metrics as M
from dashboard import state as S
from dashboard import theme as th
from situations.library import CASES, get_case


def _template(s):
    """Starting rows for the analyst's own build."""
    y = s.ltm
    rows = [{"Line": "EBITDA as reported", "Input $M": round(y.ebitda, 1), "Include": True,
             "Note": "From the income statement"}]
    for lbl, amt, _ in y.addbacks:
        rows.append({"Line": f"Add back: {lbl}", "Input $M": round(amt, 1), "Include": True,
                     "Note": "Decide whether this is genuinely non-recurring"})
    rows += [
        {"Line": "Your own adjustment", "Input $M": 0.0, "Include": True, "Note": "Anything you want to add or take out"},
    ]
    return pd.DataFrame(rows)


def _cashflow_template(s):
    y = s.ltm
    return pd.DataFrame([
        {"Line": "EBITDA (from your build)", "Input $M": 0.0, "Note": "Filled from the bridge above"},
        {"Line": "Cash interest", "Input $M": round(-y.interest, 1), "Note": "From the income statement"},
        {"Line": "Tax", "Input $M": round(-y.tax, 1), "Note": ""},
        {"Line": "Capital expenditure", "Input $M": round(-y.capex, 1), "Note": "Maintenance or total?"},
        {"Line": "Change in working capital", "Input $M": round(-y.delta_nwc, 1),
         "Note": "A release is positive. Is it sustainable?"},
        {"Line": "Other", "Input $M": 0.0, "Note": ""},
    ])


def _to_excel(frames: dict[str, pd.DataFrame]) -> bytes:
    buf = io.BytesIO()
    with pd.ExcelWriter(buf, engine="openpyxl") as xl:
        for name, df in frames.items():
            df.to_excel(xl, sheet_name=name[:31], index=False)
    return buf.getvalue()


def render() -> None:
    ss = st.session_state
    st.title("Workbook")
    from dashboard.career_state import playable
    _all = playable()
    ids = [c.id for c in _all]
    names = {c.id: c.name for c in _all}
    ss.case = st.selectbox("Case", ids, index=ids.index(ss.case), format_func=lambda i: names[i], key="wb_case")
    s = get_case(ss.case)
    w = S.work(s.id)
    st.caption("Type over any white cell. Everything recomputes immediately. "
               "This is the same arithmetic the Situation Room uses, laid out so you can do it yourself.")

    store = ss.wb.setdefault(s.id, {})

    # ------------------------------------------------- 1. EBITDA bridge
    st.markdown("### 1 · Adjusted EBITDA bridge")
    st.caption("Step 3(a). Untick an add-back to reject it. The result flows into everything below.")
    base = store.get("ebitda", _template(s))
    ed = st.data_editor(base, hide_index=True, key=f"ed_eb_{s.id}", width="stretch",
                        column_config={
                            "Line": st.column_config.TextColumn(disabled=True, width="large"),
                            "Input $M": st.column_config.NumberColumn(format="%.1f"),
                            "Include": st.column_config.CheckboxColumn(),
                            "Note": st.column_config.TextColumn(disabled=True, width="large")})
    store["ebitda"] = ed
    my_ebitda = float(ed.loc[ed["Include"], "Input $M"].sum())
    w.ebitda_call = my_ebitda
    c = st.columns(4)
    c[0].metric("Your EBITDA", f"${my_ebitda:,.1f}M")
    c[1].metric("As reported", f"${s.ltm.ebitda:,.1f}M")
    c[2].metric("Management", f"${s.ltm.adjusted_ebitda:,.1f}M")
    c[3].metric("Gap to management", f"${my_ebitda - s.ltm.adjusted_ebitda:,.1f}M")

    # ------------------------------------------------- 2. Free cash flow
    st.markdown("### 2 · Free cash flow")
    st.caption("Step 3(b). The EBITDA line is taken from your build above.")
    cf = store.get("cf", _cashflow_template(s)).copy()
    cf.loc[cf["Line"].str.startswith("EBITDA"), "Input $M"] = round(my_ebitda, 1)
    ed2 = st.data_editor(cf, hide_index=True, key=f"ed_cf_{s.id}", width="stretch",
                         column_config={"Line": st.column_config.TextColumn(disabled=True, width="large"),
                                        "Input $M": st.column_config.NumberColumn(format="%.1f"),
                                        "Note": st.column_config.TextColumn(disabled=True, width="large")})
    store["cf"] = ed2
    fcf = float(ed2["Input $M"].sum())
    liq = s.liquidity
    c = st.columns(4)
    c[0].metric("Free cash flow", f"${fcf:,.1f}M")
    c[1].metric("Liquidity", f"${liq:,.1f}M")
    c[2].metric("Quarters of runway", "No burn" if fcf >= 0 else f"{liq / (-fcf / 4):,.1f}")
    c[3].metric("FCF / debt", f"{fcf / max(s.total_debt, 1):.1%}")

    # ------------------------------------------------- 3. Capital structure
    st.markdown("### 3 · Capital structure and leverage")
    st.caption("Step 3(c). Leverage through each layer, on your EBITDA.")
    c1, c2 = st.columns([1, 3])
    lease = c1.checkbox("Capitalise leases at 8x rent", value=s.ltm.rent > 40, key=f"wb_lz_{s.id}")
    fact = c1.checkbox("Add factored receivables", value=bool(s.ltm.factoring),
                       key=f"wb_fc_{s.id}", disabled=not s.ltm.factoring)
    cs = M.capital_structure(s, ebitda=my_ebitda, capitalise_leases=lease, include_factoring=fact)
    c2.dataframe(cs.style.format({"Amount $M": "{:,.0f}", "Cumulative $M": "{:,.0f}", "Price": "{:,.1f}",
                                  "Market value $M": "{:,.0f}", "Leverage through": "{:,.2f}x"}),
                 hide_index=True)

    # ------------------------------------------------- 4. Valuation and recovery
    st.markdown("### 4 · Valuation and recovery")
    st.caption("Steps 5. Set a multiple or a value and see where the money runs out.")
    c1, c2, c3, c4 = st.columns(4)
    mult = c1.number_input("EV / EBITDA", 1.0, 20.0, 6.0, 0.25, key=f"wb_mult_{s.id}")
    admin = c2.number_input("Admin and fees, % of EV", 0.0, 15.0, 5.0, 0.5, key=f"wb_adm_{s.id}")
    dip = c3.number_input("New money ahead $M", 0.0, 600.0, 0.0, 25.0, key=f"wb_dip_{s.id}")
    ev = mult * my_ebitda
    c4.metric("Implied EV", f"${ev:,.0f}M")
    wf = M.recovery_at(s, ev, admin_pct=admin / 100, dip=dip)
    st.dataframe(wf.rename(columns={"claim": "Claim", "amount": "Amount $M", "paid": "Paid $M",
                                    "recovery_pct": "Recovery %", "note": "Note", "fulcrum": "Fulcrum"})
                 .style.format({"Amount $M": "{:,.0f}", "Paid $M": "{:,.0f}", "Recovery %": "{:,.1f}"}),
                 hide_index=True)

    st.markdown("### 5 · Breakeven")
    st.caption("The enterprise value at which each tranche is just paid in full.")
    be = pd.DataFrame([{"Tranche": t.name, "Current price": t.mid,
                        "Breakeven EV $M": M.breakeven_ev(s, t.id, admin_pct=admin / 100, dip=dip),
                        "Implied multiple": M.breakeven_ev(s, t.id, admin_pct=admin / 100,
                                                           dip=dip) / max(my_ebitda, 1)}
                       for t in s.tranches])
    st.dataframe(be.style.format({"Current price": "{:,.1f}", "Breakeven EV $M": "{:,.0f}",
                                  "Implied multiple": "{:,.1f}x"}), hide_index=True)

    st.download_button(
        "Download this workbook as Excel",
        data=_to_excel({"EBITDA bridge": ed, "Cash flow": ed2, "Capital structure": cs,
                        "Recovery": wf, "Breakeven": be,
                        "Income statement": M.income_statement(s.years).reset_index()}),
        file_name=f"{s.id}_workbook.xlsx",
        mime="application/vnd.openxmlformats-officedocument.spreadsheetml.sheet")

    if st.button("Reset this workbook", key=f"wb_reset_{s.id}"):
        ss.wb[s.id] = {}
        st.rerun()
