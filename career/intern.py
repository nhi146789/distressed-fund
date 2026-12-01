"""The intern: somebody who asks you the questions you were asking six months ago.

An intern sits on the corner of your desk in the two intern seasons (January and
February for the winter analysts, June to August for the summer class) and asks one
question a day. You answer; they repeat it back. Get it right and they have learnt
something. Get it wrong and they repeat the wrong thing, and Ade, from across the aisle,
puts it right.

These are concept questions, never a question about a live name, so the right answer is
general credit knowledge and gives nothing away about any case. Every figure in them is
one already cited in CLAUDE.md section 7, and every mechanic is one the game itself
teaches. Being right earns a little XP and a mentoring record; it never touches a price.
"""
from __future__ import annotations

import random
from dataclasses import dataclass

NAME = "Priya"
SEASONS = {1: "Winter analyst", 2: "Winter analyst",
           6: "Summer analyst", 7: "Summer analyst", 8: "Summer analyst"}
XP_RIGHT = 5


@dataclass(frozen=True)
class Question:
    key: str
    ask: str
    right: str
    wrong: tuple[str, str]
    why: str                 # what Ade says when you get it wrong, and the intern after


QUESTIONS: tuple[Question, ...] = (
    Question("lien",
             "Why does a first lien loan usually recover more than unsecured notes?",
             "It is paid first out of the collateral.",
             ("It has a higher coupon.", "It is usually the bigger tranche."),
             "Priority. The first lien is paid out of the collateral before anyone "
             "unsecured sees a cent. Size and coupon have nothing to do with it."),
    Question("fulcrum",
             "What is the fulcrum security?",
             "The most senior claim that is not paid in full.",
             ("The largest tranche in the structure.", "The cheapest bond on the screen."),
             "The fulcrum is the most senior claim the value runs out in. Everything above "
             "it is paid in full, everything below it gets little, and it usually ends up "
             "owning the company."),
    Question("yield",
             "A bond yields forty per cent. Why might it still be a bad buy?",
             "The yield assumes it is repaid at par. In a default what matters is recovery.",
             ("Forty per cent is too low for the risk.", "High yields mean high fees."),
             "A yield is only a return if the bond is repaid. Once default is likely, the "
             "number that matters is what it recovers, and the yield stops meaning much."),
    Question("runrate",
             "Adjusted EBITDA includes run-rate savings that have not happened yet. What do "
             "you do with them?",
             "Strip them out until they show up in the reported numbers.",
             ("Take them at face value, management knows the business.",
              "Annualise them, since they are run-rate."),
             "Savings that have not been realised are a forecast dressed as a result. Leave "
             "them out until they turn up in the numbers."),
    Question("dropdown",
             "What is a drop-down?",
             "Moving valuable assets into an unrestricted subsidiary that borrows against "
             "them outside the lenders' collateral.",
             ("Selling the company in pieces through an auction.",
              "A lender dropping out of the syndicate."),
             "A drop-down moves assets out of the lenders' collateral into an unrestricted "
             "subsidiary, which then raises new money against them."),
    Question("jcrew",
             "What does a J.Crew blocker do?",
             "Stops material intellectual property being moved to an unrestricted "
             "subsidiary.",
             ("Caps how much the company can borrow in total.",
              "Gives lenders a seat on the board."),
             "It blocks the move J.Crew made: putting valuable IP out of the lenders' reach "
             "in an unrestricted subsidiary."),
    Question("uptier",
             "What does an uptier need?",
             "A majority of lenders willing to put new debt ahead of the rest.",
             ("Every lender's consent.", "A bankruptcy judge's approval."),
             "Only a majority, if subordination is not a sacred right. The majority puts new "
             "debt ahead of everyone left outside the deal."),
    Question("serta",
             "What did the Fifth Circuit decide in Serta, in 2024?",
             "That the uptier was not an open market purchase, so the exception did not "
             "allow it.",
             ("That every uptier is permitted.", "That uptiers need unanimous consent."),
             "Serta turned on three words. The court read 'open market purchase' narrowly "
             "and held the transaction outside it."),
    Question("dip",
             "Why is a DIP loan paid ahead of almost everyone?",
             "The court gives it super-priority so the company can fund itself through "
             "Chapter 11.",
             ("Because it is the oldest debt.", "Because it carries the lowest rate."),
             "Nobody lends to a bankrupt company without being first in line. The court "
             "grants the DIP that priority so the company can keep running."),
    Question("leases",
             "How does this desk treat operating leases when it measures leverage?",
             "Capitalise them at eight times rent and count them as debt.",
             ("Ignore them, they are not borrowings.", "Count one year of rent as debt."),
             "A lease you cannot walk away from is debt in all but name. The house rule "
             "is eight times annual rent."),
    Question("cover",
             "Interest cover is 1.1 times. What does that tell you?",
             "EBITDA barely covers interest, before capex or tax.",
             ("The company is comfortably solvent.", "It has 1.1 years of cash left."),
             "At 1.1 times, almost every dollar of EBITDA goes to interest, and that is "
             "before capex, tax and working capital."),
    Question("prepack",
             "Roughly how long does a prepackaged Chapter 11 take, against a traditional "
             "one?",
             "About two months, against about eleven.",
             ("About the same, roughly a year each.", "About two weeks, against three years."),
             "Fitch's figures: a prepack takes about two months, a traditional case about "
             "eleven."),
    Question("postlme",
             "After a liability management deal, how often does the company file within "
             "two years?",
             "More often than not. About 58 per cent.",
             ("Almost never, that is the point of the deal.", "About one in ten."),
             "Roe and Rotaru found 58 per cent file within two years. LMEs mostly buy "
             "time."),
    Question("covlite",
             "What does covenant-lite mean?",
             "No maintenance covenants, only tests when the company takes an action.",
             ("No covenants at all.", "Covenants that only apply to the equity."),
             "Covenant-lite drops the quarterly maintenance tests. Incurrence tests remain, "
             "but they only bite when the company does something."),
    Question("maint",
             "What is the difference between a maintenance and an incurrence covenant?",
             "Maintenance is tested every quarter. Incurrence only when the company acts.",
             ("Maintenance applies to loans and incurrence to bonds, nothing else.",
              "There is none, they are two names for the same test."),
             "A maintenance covenant is tested each quarter whatever happens. An incurrence "
             "covenant is tested only when the company borrows, pays out or acquires."),
    Question("npr",
             "In a non-pro-rata exchange, what happens to lenders outside the group?",
             "They are left with worse paper, often ten to fifteen points worse.",
             ("They are paid out at par.", "They get the same deal a week later."),
             "The group swaps into better paper and the rest are left behind. The gap in "
             "real deals has run about eleven to fifteen points."),
    Question("doubledip",
             "What is a double dip?",
             "A lender with two claims against the same value, a direct one and a "
             "guarantee.",
             ("Buying the same bond twice.", "A second default after a restructuring."),
             "A double dip gives one lender two claims on the same pool of value, which "
             "comes out of everyone else's recovery."),
    Question("clo",
             "Why do CLOs sometimes sell a loan regardless of price?",
             "They can only hold a small bucket of CCC paper, so a downgrade forces sales.",
             ("CLOs never sell loans.", "Because they are paid to trade often."),
             "CLOs have a limit on CCC-rated loans. A downgrade can push a loan over it, and "
             "then they sell whatever the price."),
    Question("inventory",
             "Inventory goes up by fifty million. What does that do to operating cash flow?",
             "It reduces it by fifty million.",
             ("It increases it by fifty million.", "Nothing, inventory is on the balance "
                                                    "sheet."),
             "Building inventory uses cash. A fifty million build is fifty million less "
             "operating cash flow."),
    Question("factoring",
             "A company sells its receivables to a bank, off balance sheet. How do you treat "
             "it?",
             "As debt in substance. Add it back when you measure leverage.",
             ("As a sign of strong collections.", "Ignore it, the receivables are gone."),
             "Factoring is borrowing against receivables. Off balance sheet or not, it is "
             "debt in substance."),
    Question("capdev",
             "Development costs are capitalised rather than expensed. What does that do to "
             "EBITDA?",
             "Flatters it. The cash still goes out, just below EBITDA.",
             ("Nothing, it is an accounting choice.", "Lowers it."),
             "Capitalising development moves real spending below the EBITDA line. Expense it "
             "to compare like for like."),
    Question("admin",
             "In a contested Chapter 11, how much of enterprise value can go on "
             "administrative costs?",
             "Roughly five to eight per cent, ahead of every creditor.",
             ("Under one per cent.", "Nothing, the debtor pays its own advisers."),
             "Advisers are paid first. In a contested case it runs five to eight per cent of "
             "enterprise value."),
    Question("moic",
             "What does MOIC miss that IRR captures?",
             "Time. Two times in one year and two times in five are the same MOIC.",
             ("Risk.", "Fees."),
             "MOIC is the multiple on what you put in and ignores how long it took. IRR "
             "puts the time back."),
    Question("range",
             "You give eighty per cent confidence ranges. How often should you be wrong?",
             "About one time in five.",
             ("Never, or the range is too narrow.", "About half the time."),
             "An eighty per cent range should miss about one time in five. Never missing "
             "means the ranges are too wide to be useful."),
    Question("short",
             "What does it cost to hold a short in a bond?",
             "You pay the coupon and a borrow fee.",
             ("Nothing until you close it.", "Only the borrow fee."),
             "Short a bond and you owe its coupon to the lender of the bond, plus the fee "
             "to borrow it. Carry runs against you."),
    Question("distressed",
             "A bond trades at seventy. Is the company going to default?",
             "Not necessarily. Distressed is a price, defaulted is an event.",
             ("Yes, anything under eighty defaults.", "No, defaults only happen below "
                                                       "thirty."),
             "A price under par says the market is worried, not that a default is coming. "
             "Plenty of cheap paper is repaid in full."),
)
BY_KEY = {q.key: q for q in QUESTIONS}


def season(c) -> str | None:
    """'Winter analyst', 'Summer analyst', or None when there is no intern."""
    return SEASONS.get(c.clock.world_date().month)


def record(c) -> dict:
    f = c.floor.setdefault("intern", {})
    f.setdefault("asked", 0)
    f.setdefault("right", 0)
    f.setdefault("learnt", [])
    return f


def question(c) -> Question:
    """Today's question: one they have not yet learnt, fixed for the day."""
    learnt = set(record(c)["learnt"])
    pool = [q for q in QUESTIONS if q.key not in learnt] or list(QUESTIONS)
    return random.Random(f"{c.seed}:{c.clock.world_day}:intern").choice(pool)


def order(c, q: Question) -> list[tuple[str, bool]]:
    """The three answers, shuffled for the day so the right one is not always first."""
    opts = [(q.right, True), (q.wrong[0], False), (q.wrong[1], False)]
    random.Random(f"{c.seed}:{c.clock.world_day}:{q.key}").shuffle(opts)
    return opts
