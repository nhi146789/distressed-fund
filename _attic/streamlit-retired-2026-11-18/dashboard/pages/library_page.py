"""The Library: the reference material, so you never have to guess."""
from __future__ import annotations

import pandas as pd
import streamlit as st

from analysis.steps import STEPS
from dashboard.helpers import CODEX
from dashboard import theme as th

GLOSSARY = CODEX + [
    ("Liability management exercise (LME)",
     "A transaction done outside bankruptcy that changes who ranks where. Uptiers, drop-downs and double "
     "dips are all LMEs. They became the dominant form of default: about two thirds of default activity by "
     "issuer count in 2025."),
    ("Uptier",
     "A majority of lenders amends the credit agreement to allow new debt ahead of the existing loan, funds "
     "that new money themselves, and exchanges their own paper into it. Lenders left out are subordinated. "
     "Named after Serta Simmons."),
    ("Drop-down",
     "Assets are moved to a subsidiary outside the lenders' collateral, which then borrows against them. "
     "Named after J.Crew, which moved its trademarks this way in 2016. Usually needs no lender vote at all."),
    ("Trapdoor",
     "The provision that makes a drop-down possible: a subsidiary that is not a loan party can pass assets "
     "onward into an unrestricted subsidiary, using investment capacity nobody thought was for that."),
    ("Double dip",
     "A new lender gets two claims for one advance: a guarantee from the operating companies, and a secured "
     "intercompany note that ranks alongside the existing debt. Total recovery is capped at being paid in "
     "full, but it can be collected from two places."),
    ("Pari-plus",
     "A double dip where the second claim comes from subsidiaries that do not guarantee the existing debt, "
     "so the new lender reaches value the old lenders cannot."),
    ("Sacred rights",
     "The handful of amendments that need every affected lender's consent rather than a majority: maturity, "
     "principal, interest rate, and sometimes release of collateral. Whether lien subordination is on that "
     "list is the single most important line in a modern credit agreement."),
    ("Required Lenders",
     "The threshold needed to amend, usually 50.1% of the loans. Everything not protected as a sacred right "
     "can be changed by this majority, including, in many documents, putting new debt ahead of you."),
    ("Cooperation agreement",
     "A contract among lenders not to deal with the borrower except as a group. Effective against uptiers, "
     "which need a majority vote. Useless against drop-downs, which need none. Open co-ops admit everyone; "
     "closed co-ops admit only enough holders to reach a majority, at the expense of the rest."),
    ("Covenant-lite",
     "A loan with no maintenance covenant, so nothing is tested quarterly and there is no trigger that forces "
     "a conversation. More than 90% of the senior loan market is now covenant-lite, which is why distress "
     "usually surfaces as a liquidity crunch or a maturity rather than a breach."),
    ("Springing maturity",
     "A clause that pulls a loan's maturity earlier if debt ahead of it has not been refinanced by a certain "
     "date. The stated maturity is often not the real deadline."),
    ("DIP financing",
     "A loan to a company in Chapter 11, ranking ahead of everything. Increasingly provided by the existing "
     "lenders and paired with a roll-up, which converts their old claims into super-priority ones. Roll-up "
     "ratios of 1:1 are typical and 2:1 to 3:1 are aggressive."),
    ("Roll-up",
     "The part of a DIP that converts prepetition claims into super-priority DIP claims. It transfers value "
     "from junior creditors to the DIP lenders, which is why creditors' committees fight it."),
    ("Absolute priority",
     "The rule that a dissenting class must be paid in full before anything junior receives value. It is what "
     "makes the fulcrum security matter."),
    ("Credit bid",
     "A secured creditor's right to bid its own debt, rather than cash, for the collateral in a sale."),
    ("PDP reserves",
     "Proved developed producing: the oil and gas reserves already flowing from existing wells. The only part "
     "of a reserve report worth much in distress, because proved undeveloped reserves need capital the "
     "company usually does not have."),
    ("Borrowing base redetermination",
     "The semi-annual reset of how much an energy company may borrow against its reserves. It falls when "
     "prices fall, which removes liquidity exactly when it is needed. It kills energy credits faster than "
     "any covenant."),
    ("EBITDAR",
     "Earnings before interest, tax, depreciation, amortisation and rent. The right frame for a lease-heavy "
     "business: add rent back to EBITDA and eight times rent to debt, then compare."),
]

RECOVERY_TABLE = pd.DataFrame([
    ("Revolvers", "83%", "87%", "Usually first out and well covered"),
    ("First lien term loans", "75%", "55–61%", "The fall is the story of the last decade"),
    ("Second lien term loans", "52%", "25–50%", "Highly sensitive to the valuation fight"),
    ("Senior secured bonds", "64%", "—", ""),
    ("Senior unsecured bonds", "49%", "10–49%", "Depends entirely on the debt cushion beneath"),
    ("Subordinated bonds", "32%", "0–32%", "Usually an option, not a claim"),
], columns=["Instrument", "Long-run average", "Recent", "Note"])

OUTCOME_TABLE = pd.DataFrame([
    ("Resolved out of court first", "55–65%", "Distressed exchanges and LMEs now dominate"),
    ("Bankrupt within 1 year of a coercive LME", "40%", "Roe and Rotaru, 89 transactions"),
    ("Bankrupt within 2 years", "58%", ""),
    ("Bankrupt within 3 years", "71%", "Only 7% of three-year-old deals avoided any further event"),
    ("Mean months from LME to filing", "17.5", "Median 15"),
], columns=["Outcome", "Frequency", "Note"])

DURATION_TABLE = pd.DataFrame([
    ("Prepackaged", "about 2 months", "Plan agreed before filing; Gatto gives 45–90 days"),
    ("Prearranged", "about 4 months", "Support agreement in place, terms still moving"),
    ("Traditional / free-fall", "about 11 months", "No deal on filing; over 20 months for the largest cases"),
], columns=["Case type", "Median petition to confirmation", "Note"])

SOURCES = [
    ("Michael Gatto, *The Credit Investor's Handbook* (Wiley, 2024)",
     "The seven-step process. Part Two, chapters 5 to 13."),
    ("Roe and Rotaru, *Liability Management's Limited Runway* (Harvard/ECGI, 2026)",
     "89 coercive non-pro-rata LMEs and what happened to them."),
    ("S&P Global LossStats; Moody's *Corporate Defaults and Recoveries* (2025)",
     "Recovery rates by seniority, and the decline in first lien recoveries."),
    ("Wachtell Lipton, *Liability Management 2026*", "Deal counts, co-op structures and blockers."),
    ("Serta Simmons (5th Cir. 2024) and Ocean Trails v. MLN Topco (N.Y. App. Div. 2024)",
     "The two cases that split on uptier language."),
]


def render() -> None:
    st.title("Library")
    st.caption("Everything the cases assume you can look up. Nothing here is hidden from you.")
    t1, t2, t3, t4, t5 = st.tabs(["The seven steps", "Glossary", "LME playbook",
                                  "Recovery statistics", "Sources"])

    with t1:
        st.markdown("Michael Gatto's seven-step process, as the book sets it out. The Situation Room "
                    "walks you through these in order on a real case.")
        for s in STEPS:
            with st.expander(f"Step {s.number} · {s.title}"):
                st.markdown(f'<div class="story">{s.plain}</div>', unsafe_allow_html=True)
                st.markdown(f"**Purpose.** {s.purpose}")
                st.markdown("**The questions**")
                for q in s.questions:
                    st.markdown(f"- {q}")
                st.markdown(f"**Deliverable.** {s.deliverable}")
                st.markdown("**Rules of thumb**")
                for h in s.hints:
                    st.markdown(f"- {h}")

    with t2:
        q = st.text_input("Search the glossary", "", key="gloss_q")
        for term, text in GLOSSARY:
            if q and q.lower() not in term.lower() and q.lower() not in text.lower():
                continue
            st.markdown(f'<div class="card" style="margin-bottom:10px"><h4>{term}</h4>'
                        f'<span class="muted">{text}</span></div>', unsafe_allow_html=True)

    with t3:
        st.markdown("### How each structure works, and what defends against it")
        rows = [
            ("Uptier / priming", "Subordination not a sacred right, plus incremental capacity",
             "Majority vote (50.1%)", "A blocking position, or a cooperation agreement",
             "High where the agreement says 'open market purchase' and the forum is the Fifth Circuit"),
            ("Drop-down", "Trapdoor plus unrestricted subsidiary basket", "Usually no vote at all",
             "Only a J.Crew blocker in the original document", "Medium; J.Crew settled, courts have split"),
            ("Double dip / pari-plus", "Uncapped secured intercompany debt and guarantee capacity",
             "No vote", "A cap on secured intercompany debt", "Low; the structure held in Hoonigan"),
            ("Non-pro-rata exchange", "A repurchase exception that is not limited to pro rata tenders",
             "Majority vote", "A blocking position", "Medium; exit consents are generally enforceable"),
        ]
        st.dataframe(pd.DataFrame(rows, columns=["Structure", "What permits it", "Vote needed",
                                                 "Defence", "Litigation risk"]), hide_index=True)
        st.markdown("### The two cases that matter")
        c1, c2 = st.columns(2)
        c1.markdown('<div class="card"><h4>Serta Simmons · Fifth Circuit, 2024</h4>'
                    '<span class="muted">The credit agreement permitted an "open market purchase". The court '
                    'held that means a purchase on the secondary market, not a privately negotiated exchange '
                    'with a hand-picked majority. On remand the excluded lenders were awarded damages '
                    'measured at the face value of the new debt.</span></div>', unsafe_allow_html=True)
        c2.markdown('<div class="card"><h4>Mitel · New York Appellate Division, 2024</h4>'
                    '<span class="muted">Decided the same day, the other way. The agreement allowed a '
                    '"purchase by way of assignment at any time", with no open-market qualifier, and the '
                    'uptier was upheld. The sacred rights were not violated because the subordination was '
                    'indirect.</span></div>', unsafe_allow_html=True)
        st.info("The practical lesson: read Section 2.18 and find out which court would hear the dispute. "
                "Those two facts are worth more than most of the financial analysis.")

    with t4:
        st.markdown("### Recovery by seniority")
        st.dataframe(RECOVERY_TABLE, hide_index=True)
        st.caption("Long-run averages are S&P LossStats discounted ultimate recoveries. The recent column "
                   "reflects the post-2023 decline, which agencies attribute to covenant-lite structures, "
                   "loan-only capital structures with thin cushions, and LME layering.")
        st.markdown("### What happens after a liability management exercise")
        st.dataframe(OUTCOME_TABLE, hide_index=True)
        st.markdown("### How long a Chapter 11 takes")
        st.dataframe(DURATION_TABLE, hide_index=True)
        st.warning("Administrative and professional costs run roughly 5 to 8% of enterprise value in a "
                   "contested case and come out ahead of every creditor. A case that settles in month four "
                   "leaves materially more for junior classes than the same case litigated to month fourteen.")

    with t5:
        for name, note in SOURCES:
            st.markdown(f"- {name} — {note}")
        st.caption("Every company in this app is fictional. The mechanics, the document language and the "
                   "statistics above are drawn from the sources listed here.")
