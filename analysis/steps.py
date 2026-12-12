"""The seven-step credit process.

The sequence and the step titles follow Michael Gatto, *The Credit Investor's
Handbook* (Wiley, 2024), Part Two, "The Seven-Step Process of Evaluating a Debt
Investment". Step 3 is split into 3(a), 3(b) and 3(c) as it is in the book.

Each step here carries four things: what Gatto's chapter is about, a plain-English
explanation for someone meeting it for the first time, the questions to answer,
and the deliverable the step is supposed to produce. The app walks the player
through them in order and keeps what they record.
"""
from __future__ import annotations

from dataclasses import dataclass, field


@dataclass
class Step:
    key: str
    number: str                 # "1", "3(a)", "7"
    title: str                  # Gatto's chapter title
    chapter: int
    plain: str                  # what this means, for a beginner
    purpose: str
    questions: list[str]
    deliverable: str
    hints: list[str] = field(default_factory=list)
    record: list[str] = field(default_factory=list)   # what the player writes down
    reading: str = ""           # Gatto: chapter, pages, and what those pages cover (READING)
    try_this: tuple[str, ...] = ()   # screen codes and drills that practise it (TRY_THIS)


STEPS: list[Step] = [
    Step(
        key="s1", number="1", title="Sources and Uses", chapter=5,
        plain=(
            "Where did the money come from, and what was it spent on? For a new loan this is literally a "
            "table of sources and uses. For a company whose debt is already trading, the same question "
            "becomes: why is this paper available at this price, and who is selling it? A forced seller and "
            "a well-informed seller look identical on a screen and mean opposite things."),
        purpose="Establish why the capital structure exists and who is on the other side of your trade.",
        questions=[
            "Why did the company raise this debt, and what did the money actually fund?",
            "Was the original deal struck at a sensible multiple, or at the top of a cycle?",
            "Who is selling this paper today, and are they selling because of the credit or because of "
            "something about themselves?",
            "Did the sponsor take money out, and if so when and how much?",
        ],
        deliverable="A sources and uses table, and one paragraph on who is selling and why.",
        hints=[
            "A dividend recapitalisation in the uses column tells you the sponsor has already taken its "
            "money off the table. That changes how it will behave in a restructuring.",
            "CLOs selling against their CCC buckets, and index funds selling on a downgrade, are forced "
            "sellers. They are the sellers you want.",
            "If the largest holders have stopped selling a distressed loan, they are usually organising.",
        ],
        record=["Why the debt exists", "Who is selling and why", "Does the original deal look sensible"],
    ),
    Step(
        key="s2", number="2", title="Qualitative Analysis", chapter=6,
        plain=(
            "Before any numbers: is this a business worth owning at the right price? Gatto scores eight "
            "specific business risks, then looks at strategy, management and governance. A business in "
            "secular decline cannot be fixed by a balance sheet, and that is the single most important "
            "distinction in credit."),
        purpose="Decide whether the business has a future, separately from whether the balance sheet does.",
        questions=[
            "Is the industry in secular decline, or is this a cyclical trough?",
            "How competitive is the industry, and does this company have a durable advantage?",
            "What kind of cyclicality does the business have?",
            "What regulatory exposure is there?",
            "How concentrated are customers and products?",
            "Is there fad or fashion risk? Is there commodity exposure?",
            "Can management execute, and has it been straight with the market?",
        ],
        deliverable="A qualitative risk scorecard across the eight risks, and a view on management.",
        hints=[
            "Secular decline and cyclicality look the same in trailing numbers and are completely different "
            "credits. The test is the supply side: in a cycle, high-cost capacity shuts and the spread recovers.",
            "A sponsor that has already done liability management transactions elsewhere will do one here if "
            "the documents permit it. Track record is information.",
            "Management that withdraws guidance rather than cutting it twice is usually being straight with you.",
        ],
        record=["Secular decline or cyclical", "The durable advantage, if any", "View on management"],
    ),
    Step(
        key="s3a", number="3(a)", title="Financial Statement Analysis — Profitability", chapter=7,
        plain=(
            "Work out what the company actually earns. Companies report 'adjusted EBITDA' with add-backs for "
            "things they say will not recur. Some are legitimate. Many are not. Your job is to build the "
            "number you are willing to defend, because everything downstream, leverage, valuation, recovery, "
            "is divided by it."),
        purpose="Establish a defensible EBITDA, and test whether sales and costs are what they appear.",
        questions=[
            "Which add-backs are genuinely non-recurring, and which have appeared three years running?",
            "Are there run-rate savings in the number that have not been achieved yet?",
            "Is development spending being capitalised instead of expensed?",
            "Is revenue growth organic, and is it real?",
            "How does the margin compare with peers?",
        ],
        deliverable="An adjusted income statement and a bridge from reported to your own EBITDA.",
        hints=[
            "A 'transformation programme' in its third consecutive year is a cost of doing business, not a "
            "one-off. Reject it.",
            "Run-rate savings that have not been realised are a forecast, not an add-back. Reject them.",
            "Stock compensation is a real cost of retaining engineers. Most credit investors reject it entirely.",
            "Capitalised development rising while engineering headcount is flat is an EBITDA decision, not an "
            "accounting one.",
        ],
        record=["My defensible EBITDA", "Add-backs I rejected and why"],
    ),
    Step(
        key="s3b", number="3(b)", title="Financial Statement Analysis — Cash Flow and Liquidity", chapter=8,
        plain=(
            "Earnings are an opinion; cash is a fact. This step asks whether the company can pay its bills "
            "between here and its next maturity. Most distressed companies do not fail because of a ratio. "
            "They fail because they run out of money on a particular Tuesday."),
        purpose="Build free cash flow, map the maturities, and work out how long the company can survive.",
        questions=[
            "What is free cash flow after interest, tax, capex and working capital?",
            "How much liquidity is there, and how fast is it being consumed?",
            "When is the next maturity, and is there a springing maturity that pulls it forward?",
            "Is working capital flattering the cash flow, and is that sustainable?",
            "Are receivables growing faster than revenue?",
        ],
        deliverable="A free cash flow build, a maturity ladder and a liquidity runway in quarters.",
        hints=[
            "Check for a springing maturity. A loan due in 2028 can become due in 2027 if the notes ahead of "
            "it are not refinanced. The real deadline is often earlier than the stated one.",
            "Working capital releases cash when a business shrinks. That is a one-time benefit that reverses "
            "the moment it stops shrinking.",
            "Days sales outstanding rising by twenty days is either a collection problem or revenue that was "
            "never real.",
        ],
        record=["Free cash flow", "Liquidity runway", "The real deadline"],
    ),
    Step(
        key="s3c", number="3(c)", title="Financial Statement Analysis — Capital Structure", chapter=9,
        plain=(
            "Lay out everything the company owes, ranked by who gets paid first, and work out the leverage "
            "through each layer. This table is the input to every recovery calculation you will do. It also "
            "has to include the debt that is not labelled debt: leases, pensions, and receivables sold to a "
            "factor."),
        purpose="Build the capital structure table and the leverage and coverage ratios through each tranche.",
        questions=[
            "What is the leverage through each tranche, measured at face value and at market?",
            "What off balance sheet or debt-like obligations exist?",
            "Should operating leases be capitalised, and at what multiple?",
            "What does the rating say, and is it stale?",
        ],
        deliverable="A capital structure table with cumulative leverage through each layer.",
        hints=[
            "For a lease-heavy business, add eight times annual rent to debt and add the rent back to EBITDA. "
            "That is the EBITDAR comparison, and it changes retail credit completely.",
            "Receivables sold under a factoring programme are borrowing. They sit in a footnote and not in the "
            "debt table.",
            "Leverage through a tranche at market prices tells you what the market thinks. Leverage at face "
            "value tells you what you owe. Compare them.",
        ],
        record=["Leverage through my tranche", "Off balance sheet items I added"],
    ),
    Step(
        key="s4", number="4", title="Forecasting", chapter=10,
        plain=(
            "Turn the qualitative work into numbers. Gatto insists on two cases: a base case and a downside. "
            "The downside is the one that matters in credit, because your upside is capped at par. You are "
            "not trying to be right about the future. You are trying to find out what has to happen before "
            "you lose money."),
        purpose="Project the base and downside cases, and the credit ratios under each.",
        questions=[
            "What does the base case assume about revenue and margin, and is it consistent with Step 2?",
            "In the downside, when does liquidity run out?",
            "What has to be true for the company to service its debt?",
            "How much can EBITDA fall before my tranche is impaired?",
        ],
        deliverable="A base case and a downside case, with projected leverage, coverage and liquidity.",
        hints=[
            "The downside case is the real deliverable. Credit is an asymmetric payoff: you get par back at "
            "best, and you lose everything at worst.",
            "A good downside case asks what happens if the thing management is relying on does not happen.",
            "If the base case requires a margin the company has never achieved, it is not a base case.",
        ],
        record=["Base case EBITDA", "Downside case EBITDA", "When liquidity runs out in the downside"],
    ),
    Step(
        key="s5", number="5", title="Corporate Valuation", chapter=11,
        plain=(
            "What is the whole business worth? Four techniques: comparable companies, precedent transactions, "
            "a discounted cash flow, and liquidation value. In distress the fourth one matters more than "
            "people expect, because it sets the floor under every negotiation. Put the ranges on one chart, "
            "a football field, and see where value breaks against the capital structure."),
        purpose="Establish a value range and find where it cuts the capital structure.",
        questions=[
            "What do comparable companies and precedent transactions say?",
            "What are the assets worth broken up?",
            "Do different segments deserve different multiples?",
            "At my value range, which tranche is the fulcrum?",
            "What enterprise value is the market pricing in today?",
        ],
        deliverable="A football field and an identified fulcrum security.",
        hints=[
            "The fulcrum is the most senior claim that is not paid in full. In a restructuring it usually "
            "receives the new equity, which is why distressed investors look there first.",
            "If one segment deserves eleven times and another deserves four, a blended multiple on "
            "consolidated EBITDA will give you the wrong answer and the wrong fulcrum.",
            "For an asset-heavy business, liquidation value is not a worst case. It is the floor that one "
            "side will point to in every negotiation.",
            "Compare your valuation to the market implied value. If they differ a lot, work out why before "
            "assuming you are right.",
        ],
        record=["My enterprise value range", "The fulcrum security", "Why the market disagrees"],
    ),
    Step(
        key="s6", number="6", title="Structuring and Documentation", chapter=12,
        plain=(
            "Read the credit agreement. This is the step people skip and the one that decides modern "
            "distressed outcomes. The question is not only what you are owed, but what a majority of your "
            "fellow lenders, acting with the sponsor, can do to you without asking. If subordination is not "
            "a sacred right, a bare majority can put new debt ahead of you. If the trapdoor is open, the "
            "best asset can walk out of the collateral pool with no vote at all."),
        purpose="Establish what the documents permit, and therefore what can be done to your position.",
        questions=[
            "What collateral and guarantees actually back this debt?",
            "What are the maintenance and incurrence covenants, if any?",
            "What can Required Lenders amend, and what are the sacred rights?",
            "Does the repurchase exception say 'open market' or 'any purchase'?",
            "Is there a trapdoor, and how much unrestricted subsidiary capacity exists?",
            "Is secured intercompany debt capped?",
            "Which blockers are present, and which court would hear a dispute?",
            "Does each blocker carry a carve-out that lets the deal through, and is it a sacred right?",
        ],
        deliverable="A terms, collateral, covenants and amendments sheet, and a list of available LME structures.",
        hints=[
            "Subordination not being a sacred right is the single most dangerous provision in a modern credit "
            "agreement. It means 50.1% can put new money ahead of you.",
            "The trapdoor lets a non-loan-party subsidiary pass assets onward into an unrestricted subsidiary. "
            "It needs no lender vote, which is why cooperation agreements do not defend against it.",
            "'Open market purchase' and 'purchase at any time' look similar and are worth tens of points. The "
            "Fifth Circuit read the first narrowly in Serta. New York upheld the second in Mitel.",
            "Uncapped secured intercompany debt is what permits a double dip: one advance, two claims.",
            "A named blocker is only as good as its carve-outs. A J.Crew blocker limited to intellectual "
            "property lets every other asset walk; one with an arm's-length exception invites an argument "
            "about what arm's length means. Read the exceptions before you count the blocker.",
            "A blocker that is not itself a sacred right can be waived by the same majority that wants the "
            "deal, so it only stops a transaction done with outsiders (Banking Law Journal, March 2026, p. 122).",
            "J.Crew stops an unrestricted subsidiary holding the assets; it does not stop a non-guarantor "
            "restricted one. That gap is Pluralsight, and only a Pluralsight blocker closes it.",
        ],
        record=["Document vulnerability", "Structures available to the sponsor", "What I would do about it"],
    ),
    Step(
        key="s7", number="7", title="Preparing an Investment Recommendation and Credit Committee Memo",
        chapter=13,
        plain=(
            "Write it down and commit. The memo forces you to state a recommendation, the thesis behind it, "
            "the risks you are accepting and the price at which you are accepting them. Relative value lives "
            "here: not 'is this cheap' but 'is this the cheapest way to express this view across the capital "
            "structure'."),
        purpose="State a recommendation with a thesis, the risks, a target and a size.",
        questions=[
            "What is the recommendation, and at what price?",
            "What is the edge? What do you believe that the market does not?",
            "What are the two or three risks that would break the thesis?",
            "What is the expected recovery in the base, downside and upside cases?",
            "Is this the right tranche, or is another one a better expression of the same view?",
            "What would make you exit?",
        ],
        deliverable="A credit memo: thesis, recommendation, risks, return profile and size.",
        hints=[
            "Relative value means comparing tranches. A view that the company is worth more than the market "
            "thinks is usually best expressed in the fulcrum, not the safest paper.",
            "State the exit before you enter. 'I would sell if the sponsor announces an exchange' is a plan. "
            "'I would reassess' is not.",
            "If you cannot name what would make you wrong, you do not have a thesis yet.",
        ],
        record=["Recommendation", "Thesis and edge", "Key risks", "Exit trigger"],
    ),
]

STEP_BY_KEY = {s.key: s for s in STEPS}




# --------------------------------------------------------------------------- the book
# Where each step, and each stop of the guided case outside the seven, is in Gatto.
# Page numbers are the PDF's, as `tools/gatto.py toc` prints them. This is the one copy:
# `career.guided` reads its `gatto` lines from here. Cite only; the prose stays in the book.
READING: dict[str, str] = {
    "screen": "ch. 14, pp. 416-423 (what distressed investing is)",
    "s1": "ch. 5, pp. 142-154 (the memo's sources and uses section at p. 152)",
    "s2": "ch. 6, pp. 155-186 (the eight business risks at pp. 157-172; management at p. 178, the JCPenney example at p. 185)",
    "s3a": "ch. 7, pp. 187-223 (misleading expenses at p. 211, the JCPenney adjusted income at pp. 217-218)",
    "s3b": "ch. 8, pp. 224-254 (the JCPenney cash flow and liquidity at p. 233; the last word on liquidity at p. 252)",
    "s3c": "ch. 9, pp. 255-282 (the table at p. 260, ratios at p. 262, off-balance-sheet at p. 266, the JCPenney capital structure at p. 277)",
    "s4": "ch. 10, pp. 283-318 (the downside case at p. 309, the JCPenney forecast at p. 312)",
    "s5": "ch. 11, pp. 319-336 (comps at p. 321, precedents at p. 324, liquidation at p. 330, the JCPenney valuation at p. 333)",
    "s6": ("ch. 12, pp. 337-365 (collateral at p. 348, covenants at p. 349, amendments at "
           "p. 358, the JCPenney documents at p. 360); ch. 18, pp. 498-513 (asset-stripping at p. 499, uptiering at p. 502)"),
    "s7": "ch. 13, pp. 366-414 (the two specimen memos, VCC at p. 377 and HCA at p. 399)",
    "trade": "ch. 19, pp. 514-572 (fundamental value plays at p. 529); IRR and MOIC, ch. 3, pp. 109-111",
    "resolve": "ch. 15, pp. 424-442 (how long these take)",
    "debrief": "ch. 18, pp. 498-513",
}

# The screens and drills that practise each step, in the order to open them. A drill is
# `XL n`, numbered as the XL screen numbers `drills.ALL`: the tabs of the model, in step
# order (`drills.model.TABS`).
TRY_THIS: dict[str, tuple[str, ...]] = {
    "s1": ("FIL", "SU"),
    "s2": ("QA", "MGMT"),
    "s3a": ("FA", "QTR", "XL 1", "XL 2"),
    "s3b": ("CF", "XL 2"),
    "s3c": ("CAP", "MAT", "XL 3"),
    "s4": ("FCST", "XL 4"),
    "s5": ("VAL", "WF", "XL 5", "XL 6"),
    "s6": ("DOCS", "COV"),
    "s7": ("MEMO",),
}

for _s in STEPS:
    _s.reading, _s.try_this = READING[_s.key], TRY_THIS[_s.key]

# The book's chapters the game cites: (chapter, short title, first page, last page).
CHAPTERS: tuple[tuple[int, str, int, int], ...] = (
    (3, "A primer on leveraged credit trading terminology", 103, 122),
    (5, "Step 1: Sources and uses", 142, 154),
    (6, "Step 2: Qualitative analysis", 155, 186),
    (7, "Step 3(a): Profitability", 187, 223),
    (8, "Step 3(b): Cash flow and liquidity", 224, 254),
    (9, "Step 3(c): Capital structure", 255, 282),
    (10, "Step 4: Forecasting", 283, 318),
    (11, "Step 5: Corporate valuation", 319, 336),
    (12, "Step 6: Structuring and documentation", 337, 365),
    (13, "Step 7: The investment recommendation and credit committee memo", 366, 414),
    (14, "Introduction to distressed debt investing", 416, 423),
    (15, "Bankruptcy 101", 424, 442),
    (18, "Liability management and creditor-on-creditor violence", 498, 513),
    (19, "Making money in distressed situations", 514, 572),
)

_GUIDED_STOPS = {"screen": "Screening a name", "trade": "Trading and committing",
                 "resolve": "Waiting for resolution", "debrief": "The debrief"}


def cited_chapters(reading: str) -> list[int]:
    """The chapters a reading line cites, in order: 'ch. 12, ...; ch. 18, ...' -> [12, 18]."""
    import re
    return [int(n) for n in re.findall(r"ch\. (\d+)", reading)]


def book_index() -> list[dict]:
    """Chapter by chapter, the part of the book the game uses and where it uses it.

    Each row: chapter, title, pages ("142-154"), and `used_by`, a list of
    {"key", "label", "try_this"} for each step or guided-case stop that cites it.
    """
    out = []
    for ch, title, first, last in CHAPTERS:
        used = []
        for key, reading in READING.items():
            if ch not in cited_chapters(reading):
                continue
            st = STEP_BY_KEY.get(key)
            label = f"Step {st.number}: {st.title}" if st else _GUIDED_STOPS[key]
            used.append({"key": key, "label": label, "try_this": TRY_THIS.get(key, ())})
        out.append({"chapter": ch, "title": title, "pages": f"{first}-{last}", "used_by": used})
    return out
