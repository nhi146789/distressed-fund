"""The guided case: one name, the seven steps in order, and the MD at your shoulder.

The main campaign drops a new analyst into fifty-four names under an eight-hour day, and
that is the job. It is a poor first contact with the process. This is the on-ramp: a
separate practice campaign on Calderon Stores alone, in which Martin Ferrance says at each
step what to open, what to look for and what a good answer looks like, and then lets you
do it.

Four rules, each one tested in `tests/test_guided.py`:

1. **A separate save.** `data/practice.json` with its own lock, and workbooks in
   `data/practice-models/`. Nothing here reads, writes, renames or archives the real
   campaign or anything in `models/`. `PracticeCareer.save` refuses the main path outright.
2. **One name, and the hours are never the constraint.** No deal flow, no other names, no
   solicitation. Every gate is still there; `top_up` only guarantees the day always holds
   the next piece of work. Standing still decides whether counsel returns your call.
3. **The script is data.** `SCRIPT` below is the whole of the coaching; screens read it.
   Progress is read from the save — what you have unlocked, the calls on the memo, the
   committee, the book — and never from a counter the coaching keeps for itself. The
   only thing it records is which screens you have opened, because reading a screen is
   the work of a reading step and there is nothing else that would show it.
4. **Teach what to look for, never what the answer is.** Every line a player can see
   before committing is checked against Calderon's resolution. The `debrief` lines say
   what each step should have found, and they are shown only once the case has resolved.
   Feedback on the calls is the committee's own `judgement.review` before the outcome and
   `judgement.mark` after it. There is no second grader here.

Chapter and page citations are to Michael Gatto, *The Credit Investor's Handbook*
(Wiley, 2024), page numbers as the PDF numbers them; see `tools/gatto.py`.
"""
from __future__ import annotations

from dataclasses import dataclass, field
from datetime import date
from pathlib import Path
from typing import Any

from analysis.steps import READING
from career.model import Career
from career.world import Listing, World, _signed_money

CASE_ID = "CALD"
MENTOR = "Martin Ferrance"
MENTOR_ROLE = "Managing Director"


# --------------------------------------------------------------------------- where it lives
def practice_path() -> Path:
    """`practice.json` beside the real save. Resolved at call time, so the test sandbox,
    which redirects `career.model.SAVE_PATH`, redirects this with it."""
    from career import model
    return model.SAVE_PATH.with_name("practice.json")


def practice_models_dir() -> Path:
    """Practice workbooks, kept out of `models/` so a reset of either campaign cannot
    touch the other's, and a practice model can never grade in the real one."""
    from career import model
    return model.SAVE_PATH.parent / "practice-models"


class PracticeSaveRefused(RuntimeError):
    """A practice campaign was asked to write over the real one."""


@dataclass
class PracticeCareer(Career):
    """A `Career` that saves to the practice file and carries the guide's one record."""
    guide: dict[str, Any] = field(default_factory=lambda: {"seen": [], "called": []})

    def save(self, path: Path | None = None) -> Path:
        from career import model
        path = Path(path) if path else practice_path()
        if path.resolve() == Path(model.SAVE_PATH).resolve():
            raise PracticeSaveRefused(
                f"The practice campaign will not write to {path.name}: that is the real "
                f"campaign. Practice saves to {practice_path().name}.")
        return Career.save(self, path)

    def to_dict(self) -> dict[str, Any]:
        d = Career.to_dict(self)
        d["practice"] = True
        d["guide"] = {"seen": list(self.guide.get("seen", [])),
                      "called": list(self.guide.get("called", [])),
                      "toured": list(self.guide.get("toured", [])),
                      "active": bool(self.guide.get("active", False))}
        return d

    @classmethod
    def from_dict(cls, d: dict[str, Any]) -> "PracticeCareer":
        c = super().from_dict(d)
        g = d.get("guide") or {}
        c.guide = {"seen": list(g.get("seen", [])), "called": list(g.get("called", [])),
                   "toured": list(g.get("toured", [])),
                   # In the guided case when the game last stopped: a reload or a restart
                   # of the server opens it again until it is finished or skipped.
                   "active": bool(g.get("active", False))}
        return c


class PracticeWorld(World):
    """Calderon and nothing else. The macro cycle still runs, because the mark is the
    mark everywhere; there is simply no other name to arrive."""

    def schedule(self) -> tuple[Listing, ...]:
        return (Listing(CASE_ID, 0, True),)

    def open_campaign(self, c: Career) -> None:
        s = self.case(CASE_ID)
        c.post("system", MENTOR, "Practice: one name, start to finish",
               f"This is not the desk. It is one name, {s.name}, and I will walk you through "
               "it the way I would walk a new analyst through their first credit.\n\n"
               "We take Gatto's seven steps in order. At each one I will tell you which "
               "screen to open, what to look for, and what a good answer looks like. Then "
               "you do the work and make the call yourself. I will not tell you the answer; "
               "the case tells you that when it resolves, and then we go through it "
               "together.\n\n"
               "Hours are not the constraint here: you will always have enough for the next "
               "piece of work. On the real desk they are the whole game.\n\n"
               "Type GUIDE at any point for the full brief on the step you are on. "
               "PRACTICE EXIT takes you back to your own campaign, untouched.",
               case_id=CASE_ID)
        c.post("desk", "Trading desk", f"{s.name} — paper being shown",
               f"{s.one_liner}\n\n{s.sector}. {s.stage}. As of {s.as_of}.", case_id=CASE_ID)


def new_practice(name: str = "New analyst", today: date | None = None) -> PracticeCareer:
    c = PracticeCareer()
    c.character.name = name
    c.clock.ensure_started(today or date.today())
    PracticeWorld().open_campaign(c)
    top_up(c)
    return c


def load_practice() -> PracticeCareer | None:
    return PracticeCareer.load(practice_path())


def top_up(c: Career) -> None:
    """The day always holds the next piece of work, and the week never wears you out.

    The longest action is four hours, so a full day is always enough. The week's hours
    are refunded rather than the allowance raised, so burnout, which is computed from
    hours used, never accrues in practice. Gates are untouched: what you need first, and
    the standing counsel asks for, are exactly what they are on the desk.
    """
    from career.week import HOURS_PER_DAY
    c.week.hours_used = 0.0
    c.week.burnout = 0.0
    c.week.on_leave = False
    c.week.penalty_hours = 0.0
    c.clock.hours_left = max(c.clock.hours_left, HOURS_PER_DAY)


def act(c: Career, key: str):
    """Do one piece of work on Calderon, through the same `actions.do` the desk uses."""
    from career.actions import do
    from situations.library import get_case
    s = get_case(CASE_ID)
    top_up(c)
    r = do(c, CASE_ID, s.name, key, s.stage)
    top_up(c)
    return r


# --------------------------------------------------------------------------- the script
@dataclass(frozen=True)
class Step:
    key: str
    number: str                 # Gatto's step number, or "" outside the seven
    title: str
    gatto: str                  # chapter and pages, for the reader who wants the source
    brief: str                  # what this step is for, in plain English
    opens: tuple[str, ...]      # the screens to open, in order
    commands: tuple[str, ...]   # what to type or press
    look_for: tuple[str, ...]
    good: str                   # what a good answer looks like
    needs: tuple[str, ...]      # what must be true of the save for the step to be done
    done: str                   # what he says when it is
    debrief: str = ""           # what the step should have found; shown only after resolution


SCRIPT: tuple[Step, ...] = (
    Step(
        key="screen", number="", title="Screen the name",
        gatto=READING["screen"],
        brief=("Before any of the seven steps, decide whether the name is worth an hour. "
               "Screening is half an hour: the one-page summary, the quotes and the dated "
               "news. You are asking one question, which is whether the price is telling "
               "you something you do not yet understand."),
        opens=("ACT", "DES"),
        commands=("ACT, then the number beside 'Screen the name'", "DES"),
        look_for=("Where each piece of debt trades. A loan in the eighties and a bond in the "
                  "forties on the same company is the market saying the loan is covered and "
                  "the bond is not. Hold that thought; you will test it.",
                  "The dated tape. Which items come from more than one source, and which "
                  "come from one? A single-source story is a lead, not a fact.",
                  "The stage: early stress. Nothing has defaulted. Ask what would have to "
                  "happen for that to change."),
        good=("A sentence you could say to me: what the company is, why its debt trades "
              "where it does, and the one thing you would want to find out first."),
        needs=("k:screened", "seen:DES"),
        done=("Good. Now we do it properly, in the order the book does it."),
        debrief=("The screen was right to price the bonds as impaired and wrong to price the "
                 "loan as safe. Nothing on the one-page summary could tell you which, and "
                 "that is the point of doing the work."),
    ),
    Step(
        key="s1", number="1", title="Sources and Uses",
        gatto=READING["s1"],
        brief=("Where did the money come from, and what was it spent on? For a company "
               "whose debt is already trading the question becomes: why does this capital "
               "structure exist, and who is selling it to you today?"),
        opens=("FIL", "SU"),
        commands=("ACT, then 'Read the filings'", "FIL", "SU"),
        look_for=("The uses column. How much of the money went into the business, and how "
                  "much went to refinancing and to the owner? A dividend to the sponsor "
                  "tells you how it will behave when things go wrong.",
                  "Who is selling now. Forced sellers — a CLO managing its CCC bucket, a "
                  "fund meeting redemptions — are the ones you want across the table.",
                  "The 10-K footnotes as well as the face of the statements. Read FIL first: "
                  "it is public and costs nothing."),
        good=("One paragraph: why the debt exists, whether the original deal looks sensible, "
              "and who is on the other side of your trade and why."),
        needs=("k:filings", "seen:SU"),
        done=("That is the history. Next, whether this is a business worth lending to at "
              "any price."),
        debrief=("The 2021 refinancing paid the sponsor a dividend. A sponsor "
                 "that has had its money back has little reason to protect lenders, and "
                 "every reason to keep the brand for itself. That is a motive, and Step 6 "
                 "showed it had the means."),
    ),
    Step(
        key="s2", number="2", title="Qualitative Analysis",
        gatto=READING["s2"],
        brief=("Before the numbers: is the problem the industry's or the company's? Gatto "
               "scores eight business risks. A credit can survive a bad year in a good "
               "business; it rarely survives a good year in a dying one."),
        opens=("QA",),
        commands=("ACT, then 'Work the industry'", "QA"),
        look_for=("Which of the eight risks score highest, and whether they are structural "
                  "(secular decline, competition) or cyclical (they come back).",
                  "Management's record: what they promised before and what they delivered. "
                  "A new hire from a competitor is a plan, not a result.",
                  "What the most valuable thing the company owns actually is. For a "
                  "retailer it is often not the stores."),
        good=("A scorecard you can defend and one sentence on whether you would lend to "
              "this business if it had no debt at all."),
        needs=("k:industry", "seen:QA"),
        done=("Hold on to what you said the most valuable asset was. It matters later."),
        debrief=("Secular decline and competition scored highest: the national chains "
                 "have been losing share to online marketplaces for years. The asset that "
                 "mattered was the brand and "
                 "the private-label IP, not the leases. Step 6 decided whose it was."),
    ),
    Step(
        key="s3a", number="3(a)", title="Profitability",
        gatto=READING["s3a"],
        brief=("What does this business really earn? Management prints an adjusted EBITDA "
               "with add-backs. Your job is to decide which of them you would defend in a "
               "room, line by line. Every multiple you apply later is applied to this number."),
        opens=("FA", "QTR", "XL"),
        commands=("FA", "QTR", "XL 1, then XL 1 SUBMIT: the LTM tab",
                  "XL 2, then XL 2 SUBMIT: the Three statement tab (your add-back bridge)",
                  "CALL EBITDA: takes the figure on your Three statement tab"),
        look_for=("Add-backs that recur every year. A 'one-off' that appears in all three "
                  "years is a cost of doing business.",
                  "Savings that have not happened yet. A run-rate saving is a promise.",
                  "The quarters on QTR. Run-rate is like for like, never the fourth quarter "
                  "times four."),
        good=("An EBITDA you can walk from reported to your figure, line by line, with a "
              "reason for every add-back you keep. The committee checks it sits inside the "
              "band a careful analyst could argue for."),
        # Gatto builds the adjusted income statement before he states the figure (ch. 7,
        # pp. 191, 200): the tabs come first, and the call is the number they hand on.
        needs=("k:filings", "seen:FA", "xl:ltm", "xl:fin", "call:ebitda"),
        done=("Noted. Every leverage figure and every valuation from here uses your number, "
              "not theirs."),
        debrief=("The transformation programme recurs and the sourcing savings are a promise; "
                 "a careful analyst keeps little of either. The house view on the bridge is "
                 "the defensible figure; management's total is the one that flatters."),
    ),
    Step(
        key="s3b", number="3(b)", title="Cash Flow and Liquidity",
        gatto=READING["s3b"],
        brief=("Can the company pay its bills until the debt matures? Profit is an opinion; "
               "cash is a fact. Liquidity is cash plus what the revolver will still lend you, "
               "measured against what you burn."),
        opens=("CF",),
        commands=("CF",),
        look_for=("Free cash flow after interest and capital spending, not before.",
                  "Working capital. If receivables fell while sales held, ask whether they "
                  "were collected or sold. Selling receivables turns a loan into an "
                  "operating cash inflow.",
                  "The revolver: drawn, available, and what the borrowing base allows."),
        good=("A runway in months, and one sentence on whether the cash flow statement "
              "is telling you the truth."),
        needs=("k:filings", "seen:CF"),
        done=("Now the debt itself, all of it, including what is not called debt."),
        debrief=("Liquidity was not what broke. Cash and the undrawn ABL gave a long "
                 "runway; the pressure was the 2028 maturities and the loan's springing "
                 "maturity ahead of the notes. A drop-down is one way a company buys time, "
                 "and it buys it at its lenders' expense."),
    ),
    Step(
        key="s3c", number="3(c)", title="Capital Structure",
        gatto=READING["s3c"],
        brief=("Who gets paid first, and how much debt sits ahead of you? Leverage is "
               "cumulative: what matters is the multiple of EBITDA through the instrument "
               "you own, counting everything ranked ahead of it."),
        opens=("CAP", "MAT"),
        commands=("ACT, then 'Map the capital structure'", "CAP", "MAT",
                  "XL 3, then XL 3 SUBMIT: the Covenant tab"),
        look_for=("Leverage through each tranche, using your EBITDA from Step 3(a).",
                  "Debt that is not called debt: leases, which Gatto capitalises at a "
                  "multiple of rent, and receivables that have been sold.",
                  "The maturity ladder on MAT. When is the first wall, and is anything "
                  "springing ahead of it?",
                  "What each tranche is secured on. A lien is only worth the assets it "
                  "actually reaches."),
        good=("Leverage through the loan and through the notes, the figure you would print "
              "in a memo, with the debt-like items counted and said so."),
        needs=("k:capstruct", "seen:CAP", "seen:MAT", "xl:cov"),
        done=("You know the claims. Next you decide what the business will earn, in the "
              "case where things go badly."),
        debrief=("On the reported figures the loan looked comfortably covered. The question "
                 "the capital structure table cannot answer is which assets the liens "
                 "reach, and on Calderon the most valuable one sat outside them."),
    ),
    Step(
        key="s4", number="4", title="Forecasting",
        gatto=READING["s4"],
        brief=("Your forecast, not management's. The base case is what you expect; the "
               "downside is the one that matters to a lender, because it is the case in "
               "which you have to be right."),
        opens=("FCST",),
        commands=("ACT, then 'Build the model'", "FCST",
                  "XL 4, then XL 4 SUBMIT: the Debt schedule tab"),
        look_for=("In the downside, when does liquidity run out, and does it run out before "
                  "the first maturity?",
                  "Whether the company could refinance at today's prices, or whether the "
                  "only way out is to restructure.",
                  "How much of the base case depends on management's savings arriving."),
        good=("Base and downside leverage and liquidity for each year, and one sentence on "
              "what would have to go wrong for you to lose money."),
        needs=("k:model", "seen:FCST", "xl:debt"),
        done=("Now what the whole business is worth, which decides who is covered."),
        debrief=("A forecast models the business. Whatever your downside said, it could not "
                 "see where the assets were allowed to go, and that is where the loss came "
                 "from: the uncomfortable half of Calderon's lesson."),
    ),
    Step(
        key="s5", number="5", title="Corporate Valuation",
        gatto=READING["s5"],
        brief=("What is the whole enterprise worth, and so where does value run out? Value "
               "the business, then pour it down the capital structure. The tranche where it "
               "runs out is the fulcrum: the one that is partly covered and will own the "
               "company if it restructures."),
        opens=("VAL", "WF"),
        commands=("ACT, then 'Pull comparables'", "VAL", "EX <n> to drop a comparable that "
                  "does not belong", "XL 5, then XL 5 SUBMIT: the Valuation tab", "WF",
                  "CALL EV <confidence>: takes your Valuation tab's range",
                  "XL 6, then XL 6 SUBMIT: the Waterfall tab",
                  "CALL FULCRUM <line>"),
        look_for=("The note under each comparable. At least one is not a fair comparison; "
                  "throw it out with EX and watch the field move.",
                  "A precedent struck at the top of a cycle. It tells you what a buyer paid "
                  "then, not what one would pay now.",
                  "Apply the multiple to your EBITDA, not management's.",
                  "On WF, slide the value and find where the money runs out."),
        good=("A range whose width matches the confidence you put on it (at 80% the "
              "committee allows about twice as wide at the top as at the bottom), and a "
              "fulcrum that your own midpoint actually produces. The committee checks both."),
        needs=("k:comps", "seen:VAL", "xl:val", "call:ev", "xl:wf", "call:fulcrum"),
        done=("That is your view of the pie. Now find out who is allowed to take slices "
              "of it. On some credits this next step changes everything you have just done."),
        debrief=("Before the transaction the enterprise covered the loan. After the brand "
                 "left the collateral pool, the value the legacy lenders could reach fell "
                 "below their claim, and the loan became the fulcrum. A valuation of the "
                 "whole business can be right and still miss this: what a lender owns is "
                 "the value its lien keeps."),
    ),
    Step(
        key="s6", number="6", title="Structuring and Documentation",
        gatto=READING["s6"],
        brief=("What can the company, or a majority of your fellow lenders, do to you without "
               "asking? Your waterfall says how big the pie is. The credit agreement says "
               "who may take a slice of it before you are paid. This is the step most "
               "analysts skip, and the one this case was built to teach."),
        opens=("DOCS", "COV"),
        commands=("ACT, then 'Read the credit agreement' (counsel will not take your call "
                  "at your standing; read it yourself)", "DOCS", "COV",
                  "CALL LME <structures>, or CALL LME NONE"),
        look_for=("Where the valuable assets sit. Inside the guarantor group, or in a "
                  "subsidiary that is not a loan party?",
                  "Whether value can move out: can a restricted subsidiary invest onward into "
                  "an unrestricted one, and is that basket capped? Is there a J.Crew blocker?",
                  "Whether subordination is a sacred right, or something a bare majority "
                  "can amend away.",
                  "The repurchase exception, word for word. 'Open market purchase' was read "
                  "narrowly in Serta; 'at any time' was upheld in Mitel.",
                  "Whether secured intercompany debt is capped."),
        good=("Every structure the document permits, not only the one you think most likely, "
              "and each resting on a clause you could quote from DOCS. If the document lets "
              "value leave the collateral, your Step 5 coverage is no longer your coverage, "
              "and your view should say so."),
        needs=("k:docs", "seen:DOCS", "call:lme"),
        done=("Now put it together. If what you just read changes your view, change it; that "
              "is what the step is for."),
        debrief=("This was the case. The brand sat in a restricted subsidiary that was not a "
                 "guarantor, the investment baskets let it pass to a newly designated "
                 "unrestricted subsidiary, and nothing in the document blocked that. The drop-down needed no lender vote, so a "
                 "cooperation agreement could not have stopped it. The repurchase language "
                 "then allowed the exchange to be offered to the group alone. Everything "
                 "was disclosed and readable before the trade."),
    ),
    Step(
        key="s7", number="7", title="Investment Recommendation and Credit Committee Memo",
        gatto=READING["s7"],
        brief=("Write it down and defend it. The committee cannot know the answer yet, so it "
               "judges what it can: whether your memo argues with itself, and whether your "
               "conviction is supported by the work you did."),
        opens=("MEMO",),
        commands=("CALL VIEW long|short|pair|pass <conviction 1-5>",
                  "CALL LONG <line> <target>, CALL SHORT <line> <target> for the legs",
                  "MEMO",
                  "ACT, then 'Write the memo'", "ACT, then 'Take it to the investment "
                  "committee'"),
        look_for=("The readout on MEMO. A red card means two of your calls disagree. Fix it "
                  "before the committee sees it.",
                  "Whether your view survives Step 6. A long thesis built on coverage the "
                  "document does not protect is not a thesis.",
                  "Conviction: the committee caps it by how much of the work you have done.",
                  "The trade, if you name one: a long, a short, or a pair of the two, each "
                  "with a target. A target your own value cannot pay is the memo arguing "
                  "with itself; the committee marks each target when the case resolves."),
        good=("A memo in which the EBITDA, the range, the fulcrum and the liability "
              "management view agree with each other, and the view follows from them. The "
              "committee approves a size; how much tells you how coherent it was."),
        needs=("call:view", "k:memo", "ic"),
        done=("Approved. The size is yours to use, or not."),
        debrief=("A coherent memo could be long or short here. The one that lost money was "
                 "long the loan on the strength of Steps 3 to 5, with Step 6 skipped or "
                 "read and ignored."),
    ),
    Step(
        key="trade", number="", title="Trade, then commit",
        gatto=READING["trade"],
        brief=("Put the view on, at the size the committee gave you, or decide not to. Then "
               "commit: trading in the name closes and the resolution clock starts. This is "
               "the one thing that completes without you, because you already decided it."),
        opens=("TRAD",),
        commands=("TRAD", "B <line> <$M> to buy, S <line> <$M> to sell or short", "COMMIT"),
        look_for=("The price you pay is the ask, and the mark is what the book is worth now. "
                  "The spread is a cost.",
                  "A long earns its coupon while you hold it; a short pays it, plus borrow.",
                  "Size within what was approved. A pass is a legitimate view: commit anyway, "
                  "so your calls can be marked."),
        good=("A position that matches your memo, or none if your view was pass, and then "
              "COMMIT."),
        needs=("committed",),
        done=("Committed. Now we wait for the answer."),
        debrief=("Excluded lenders, which is what a new account outside the group is, "
                 "recovered less than the group on the same loan. Standing decides whether "
                 "you are in the room; it never decides what the room is worth."),
    ),
    Step(
        key="resolve", number="", title="Wait for the answer",
        gatto=READING["resolve"],
        brief=("Situations take months. Run the world forward until it resolves. Nothing "
               "else is asked of you."),
        opens=(),
        commands=("ADV 30, repeated until it resolves",),
        look_for=("The tape on NEWS as the weeks pass. You will see the situation develop "
                  "and you can no longer trade it, which is the discipline of committing.",),
        good="Patience. The answer arrives in your messages.",
        needs=("resolved",),
        done=("It has resolved. Open DBRF and we will go through it."),
    ),
    Step(
        key="debrief", number="", title="The debrief",
        gatto=READING["debrief"],
        brief=("Now everything can be said. DBRF shows what happened and what you made or "
               "lost; your calls have been marked against the answer. Below, step by step, "
               "is what each piece of work should have found."),
        opens=("DBRF",),
        commands=("DBRF", "PERF", "PRACTICE EXIT to return to your campaign"),
        look_for=("Which of your calls were wrong, and whether you were wrong for a reason "
                  "you could have found before the trade.",),
        good="Knowing which step you would do differently on the desk.",
        needs=("seen:DBRF",),
        done=("Good. You read it back against what happened, which is the habit that "
              "makes the next one better."),
    ),
)

BY_KEY = {s.key: s for s in SCRIPT}


# --------------------------------------------------------------------------- progress
def _calls(c: Career):
    from career.judgement import Calls
    return Calls.from_dict(c.calls.get(CASE_ID))


def met(c: Career, token: str) -> bool:
    """One requirement, read from the save."""
    kind, _, arg = token.partition(":")
    if kind == "k":
        return c.knowledge.has(CASE_ID, arg)
    if kind == "seen":
        return arg in _guide(c).get("seen", [])
    if kind == "xl":
        # The tab has been submitted (XL n SUBMIT), passed or not: it is the player's
        # model the call stands on, and correctness waits for resolution.
        return arg in ((getattr(c, "drills", None) or {}).get(CASE_ID) or {})
    if kind == "call":
        calls = _calls(c)
        if arg == "ebitda":
            return calls.ebitda is not None
        if arg == "ev":
            return calls.ev_low is not None and calls.ev_high is not None
        if arg == "fulcrum":
            return calls.fulcrum is not None
        if arg == "view":
            # A pair is a view only once both legs are named.
            return (calls.direction is not None and calls.conviction is not None
                    and "trade" not in calls.missing())
        if arg == "lme":
            # `Calls.lme` is an empty list both before the call and after CALL LME NONE,
            # so the save cannot tell them apart. The guide notes that the call was made.
            return "lme" in _guide(c).get("called", [])
    if token == "ic":
        return CASE_ID in c.ic_approved
    if token == "committed":
        return bool(c.book.committed.get(CASE_ID)) or CASE_ID in c.book.closed
    if token == "resolved":
        return CASE_ID in c.book.closed
    raise ValueError(f"unknown requirement {token!r}")


def done(c: Career, step: Step) -> bool:
    return all(met(c, t) for t in step.needs)


def current(c: Career) -> Step | None:
    """The first step not yet done; None when the whole case has been walked."""
    return next((s for s in SCRIPT if not done(c, s)), None)


def position(c: Career) -> int:
    st = current(c)
    return len(SCRIPT) if st is None else SCRIPT.index(st)


def resolved(c: Career) -> bool:
    return CASE_ID in c.book.closed


def committed(c: Career) -> bool:
    return met(c, "committed")


def _guide(c: Career) -> dict:
    g = getattr(c, "guide", None)
    if g is None:
        g = {"seen": [], "called": []}
        try:
            c.guide = g
        except AttributeError:
            pass
    return g


def note_seen(c: Career, fn: str) -> bool:
    """Record that a screen was opened, unlocked. True if this is new."""
    fn = (fn or "").upper()
    if not introduced(c, fn):
        return False
    seen = _guide(c).setdefault("seen", [])
    if fn in seen:
        return False
    seen.append(fn)
    return True


def note_call(c: Career, field_: str) -> None:
    f = (field_ or "").lower()
    called = _guide(c).setdefault("called", [])
    if f and f not in called:
        called.append(f)


# The tab each drill builds, as the MD names it when he asks for it.
# Named as the tab is named in the workbook, so what he says is what the player sees.
XL_TAB = {"ltm": "LTM build", "fin": "Three statement", "cov": "Covenant",
          "debt": "Debt schedule", "val": "Valuation", "wf": "Waterfall"}


# How each step ends, as Gatto's chapters do: the figure on the tab just built, and the step
# it carries into. (drill, tab name, the CELLS it reads, the sentence with {0}, {1}...)
HANDOFF: dict[str, tuple[tuple[str, str, tuple[str, ...], str], ...]] = {
    "s3a": (("fin", "Three statement", ("ebitda",),
             "Your Three statement tab says {0}. That is the EBITDA you carry into 3(c)."),
            ("ltm", "LTM build", ("run_rate",),
             "Your LTM build tab carries the run-rate at {0}; hold it against the headline.")),
    "s3b": (("fin", "Three statement", ("fcf",),
             "The cash flow on your Three statement tab says free cash flow of {0}. That "
             "is what the runway rests on, and what the forecast in Step 4 starts from."),),
    "s3c": (("cov", "Covenant", ("tested", "cushion"),
             "Your Covenant tab tests at {0}, with {1} of EBITDA before a breach. That "
             "cushion is what the downside in Step 4 has to eat through."),),
    "s4": (("debt", "Debt schedule", ("exit_lev",),
            "Your Debt schedule tab ends at {0} net leverage. That is the debt your valuation "
            "in Step 5 has to cover."),),
    "s5": (("val", "Valuation", ("ev_low", "ev_high"),
            "Your Valuation tab says {0} to {1}. That is the pie the documents in Step 6 "
            "decide how to slice."),
           ("wf", "Waterfall", ("fulcrum",),
            "Your Waterfall tab names {0} as the fulcrum.")),
}


def handoff_lines(c: Career, step: Step) -> list[str]:
    """What the player's own graded tabs hand on from this step.

    Read only from a tab the player has submitted, and only what they built in it. With no
    graded tab he says so and prints nothing: the answer is never shown in its place.
    """
    rows = HANDOFF.get(step.key)
    if not rows:
        return []
    from drills import handoff
    from situations.library import get_case
    s = get_case(CASE_ID)
    graded = (getattr(c, "drills", None) or {}).get(CASE_ID, {})
    out, missing = [], []
    for key, tab, names, line in rows:
        if key not in graded:
            missing.append(f"{tab} (XL {handoff.drill_no(key)})")
            continue
        got = [handoff.read(n, s, practice_models_dir()) for n in names]
        if any(g is None for g in got):
            out.append(f"Your {tab} tab is graded, but I cannot read the figure it hands "
                       f"on. Fill the cell and save it in Excel.")
        else:
            out.append(line.format(*got))
    if missing and not out:
        out.append("There is no graded tab behind this step yet, so I have nothing of yours "
                   "to point at: " + ", ".join(missing) + ".")
    return out


def done_line(c: Career, step: Step) -> str:
    """What he says when a step is done: the script's line, then what your tab hands on."""
    return " ".join([step.done, *handoff_lines(c, step)])


def advanced(before: Step | None, c: Career) -> str:
    """What he says when a piece of work moved the guide on, or '' if it did not."""
    after = current(c)
    if before is None or after is before:
        return ""
    line = f"{MENTOR.split()[-1]}: {done_line(c, before)}"
    if after is not None:
        label = f"Step {after.number}: {after.title}" if after.number else after.title
        line += f"  Next — {label}. Type GUIDE."
    return line


def send_off(c: Career) -> str:
    """What he says when the case is walked: well done, your run in a line, the desk.

    Only reached after the debrief has been read, so the outcome is open by then. The run
    is the player's own, from the save: the calls as the committee marked them at
    resolution and what the position made or lost (Vinh, 12 December 2026).
    """
    run = []
    v = c.verdicts.get(CASE_ID) or {}
    fs = v.get("findings") or []
    if fs:
        right = [f for f in fs if f.get("ok") is True]
        wrong = [f["label"].lower() for f in fs if f.get("ok") is False]
        run.append(f"Your calls scored {v.get('score', 0)}%: {len(right)} of {len(fs)} held"
                   + (f", and you were wrong on {_and(wrong)}." if wrong else "."))
    rec = c.book.closed.get(CASE_ID) or {}
    legs = rec.get("legs") or []
    if legs:
        run.append(f"The position made {_signed_money(rec.get('pnl') or 0.0)}."
                   if (rec.get("pnl") or 0.0) >= 0 else
                   f"The position lost {_signed_money(rec.get('pnl') or 0.0)[1:]}.")
    elif rec:
        run.append("You took no position, which is a call too.")
    weak = fs and (v.get("score") or 0) < 50
    return " ".join([
        "Well done. That is the whole process, start to finish: you screened the name, did "
        "the work, wrote it up, took it through committee and saw it out.",
        *run,
        ("The calls are what to work on; the order you work in, you have." if weak else
         "That is how it should go."),
        "You are ready for the desk: fifty names, eight hours a day, and nobody saying which "
        "step comes next. Take today's order with you."])


def _and(xs: list[str]) -> str:
    return xs[0] if len(xs) == 1 else ", ".join(xs[:-1]) + " and " + xs[-1]


# --------------------------------------------------------------------------- what is shown
def strip(c: Career) -> dict:
    """The one-line prompt shown at the top of every screen in practice."""
    st = current(c)
    if st is None:
        return {"who": MENTOR, "step": "DONE", "title": "The case is walked",
                "line": send_off(c),
                "next": "PRACTICE EXIT", "flag": "", "key": "done",
                "n": len(SCRIPT), "of": len(SCRIPT), "brief": "", "part": 1, "parts": 1,
                "prev": done_line(c, SCRIPT[-1]), "look": mentor_look()}
    todo = [t for t in st.needs if not met(c, t)]
    i = SCRIPT.index(st)
    return {"who": MENTOR,
            "step": (f"STEP {st.number}" if st.number
                     else f"{i + 1} OF {len(SCRIPT)}"),
            "title": st.title, "line": _next_line(st, todo),
            "next": next_command(c, st), "flag": flag(c),
            # What the corner card needs to hand the case over one piece at a time: which
            # step and which part of it, the step's brief for when it first arrives, and
            # what he said on finishing the one before. Nothing later than the current
            # step is in here, so nothing ahead can be shown.
            "key": st.key, "n": i + 1, "of": len(SCRIPT), "brief": st.brief,
            "part": len(st.needs) - len(todo) + 1, "parts": len(st.needs),
            "prev": done_line(c, SCRIPT[i - 1]) if i > 0 else "", "look": mentor_look()}


def mentor_look() -> dict:
    """Ferrance's portrait, from the floor's own record of him, so there is one face."""
    from career.floor import COLLEAGUES
    p = COLLEAGUES.get("ferrance")
    return dict(p.look) if p else {}


def flag(c: Career) -> str:
    """Kept up on every screen while the committee would argue with a call; '' when not.

    It does not hold the guide back: a call that fails a check still moves the step on.
    Blocking would turn the EBITDA band into a guessing game played until it goes green.
    """
    bad = arguing(c)
    if not bad:
        return ""
    names = [_lower_first(f.label) for f in bad]
    return ("The committee would argue with: " + "; ".join(names)
            + ". GUIDE says why; a call can be made again.")


def _next_line(st: Step, todo: list[str]) -> str:
    first = todo[0] if todo else ""
    kind, _, arg = first.partition(":")
    from career.actions import BY_KEY as A
    if kind == "k":
        a = A.get({"screened": "screen"}.get(arg, arg))
        return (f"Do the work: on ACT, '{a.label}'." if a else st.brief)
    if kind == "seen":
        return f"Open {arg} and read it with the questions in GUIDE."
    if kind == "xl":
        from drills import handoff
        n = handoff.drill_no(arg)
        return (f"Build your {XL_TAB[arg]} tab in Excel first: XL {n} opens it, and "
                f"XL {n} SUBMIT when it is saved. The call comes after, from your own tab.")
    if kind == "call":
        return {"ebitda": "Make the call: CALL EBITDA takes the figure your Three statement tab "
                          "hands on. Type a number after it only to overwrite your own model.",
                "ev": "Make the call: CALL EV and your confidence (CALL EV 80) takes the range "
                      "on your Valuation tab.",
                "fulcrum": "Make the call: CALL FULCRUM with the line your value breaks at.",
                "lme": "Make the call: CALL LME with every structure the document permits, "
                       "or NONE.",
                "view": "Make the call: CALL VIEW long, short, pair or pass, and a "
                        "conviction; for a pair, CALL LONG and CALL SHORT with a target "
                        "each."}[arg]
    if first == "ic":
        return "Take the memo to the committee: on ACT, 'Take it to the investment committee'."
    if first == "committed":
        return "Trade on TRAD if your view says so, then COMMIT."
    if first == "resolved":
        return "ADV 30 until it resolves."
    return st.brief


def next_command(c: Career, st: Step) -> str:
    todo = [t for t in st.needs if not met(c, t)]
    if not todo:
        return "GUIDE"
    kind, _, arg = todo[0].partition(":")
    if kind == "seen":
        return arg
    if kind == "xl":
        from drills import handoff
        return f"XL {handoff.drill_no(arg)}"
    if kind == "call":
        return f"CALL {arg.upper()}"
    if kind == "k" or todo[0] == "ic":
        return "ACT"
    return {"committed": "TRAD", "resolved": "ADV 30"}.get(todo[0], "GUIDE")


def coaching_text(c: Career) -> list[str]:
    """Every line of coaching a player can see in the save's present state.

    The leak test reads this. Debrief lines are in it only once the case has resolved.
    """
    out: list[str] = []
    s = strip(c)
    out += [s["title"], s["line"], s["next"], s.get("flag", "")]
    # What a CALL reply would say now, for every call: the same sentences `call_feedback`
    # returns, so the leak test reads them at every state of the walk.
    if committee_view(c)[1] is not None:
        out += [say(f) for f in committee_view(c)[0]]
    for st in SCRIPT:
        out += [st.title, st.gatto, st.brief, st.good, st.done, *st.opens, *st.commands,
                *st.look_for]
        if resolved(c):
            out.append(st.debrief)
    return [x for x in out if x]


def committee_view(c: Career):
    """The committee's own coherence check on the memo as it stands. Not a second grader:
    it is `judgement.review`, the function the committee itself calls."""
    from career.judgement import review
    from situations.library import get_case
    calls = _calls(c)
    if not any([calls.ebitda is not None, calls.ev_low is not None,
                calls.fulcrum is not None, calls.direction is not None]):
        return [], None
    from career import own_model
    s = get_case(CASE_ID)
    return review(s, calls, c.knowledge.has, own_model.figures(c, s))


# The call a player types, and the committee finding that reads it. `view` is read by the
# conviction check: the direction itself is not something a committee can mark yet.
FINDING_FOR = {"ebitda": "ebitda", "ev": "ev", "fulcrum": "fulcrum", "lme": "lme",
               "view": "conv", "long": "trade", "short": "trade"}


def _findings(c: Career):
    from career.judgement import review
    from situations.library import get_case
    from career import own_model
    s = get_case(CASE_ID)
    return review(s, _calls(c), c.knowledge.has, own_model.figures(c, s))[0]


def _lower_first(label: str) -> str:
    """'A defensible EBITDA' -> 'a defensible EBITDA'. Lowering the whole label would
    make 'ebitda' of the one word that has to stay as it is."""
    return label[:1].lower() + label[1:]


def say(f) -> str:
    """One committee finding, as a sentence. Words only around `review`'s own detail."""
    label = _lower_first(f.label)
    if f.ok is True:
        return f"Committee check, {label}: it holds ({f.detail})."
    if f.ok is False:
        return f"Committee check, {label}: they would argue — {f.detail}."
    return f"Committee check, {label}: {f.detail}."


def call_feedback(c: Career, field_: str) -> tuple[str, bool | None]:
    """What the committee would make of the call just typed, said at once, and whether it
    holds (True), would be argued (False) or cannot be judged yet (None).

    Practice only, and never a second grader: the sentence is `judgement.review`'s finding
    for that call, word for word. It cannot carry the answer because `review` does not
    know it (see its docstring); the leak test reads it at every state all the same.
    """
    key = FINDING_FOR.get((field_ or "").lower())
    f = next((x for x in _findings(c) if x.key == key), None) if key else None
    return (say(f), f.ok) if f else ("", None)


def arguing(c: Career) -> list:
    """The committee's objections to the memo as it stands. Empty once committed: by then
    the committee has spoken and the memo is closed."""
    if committed(c):
        return []
    return [f for f in committee_view(c)[0] if f.ok is False]


def debrief_facts(c: Career) -> list[tuple[str, str]]:
    """The answer, computed. Only ever called once the case has resolved."""
    if not resolved(c):
        return []
    from analysis.metrics import addback_bridge
    from analysis.scorecard import ebitda_band, fulcrum_truth, lme_truth
    from situations.library import get_case
    s = get_case(CASE_ID)
    h = s.hidden
    lo, hi = ebitda_band(CASE_ID)
    br = addback_bridge(s.years[-1])
    mgmt = float(br["Amount $M"].sum())
    house = float(br["House view $M"].sum())
    fid = fulcrum_truth(CASE_ID)
    fname = next((t.name for t in s.tranches if t.id == fid), "nothing")
    rows = [("EBITDA, management's", f"{mgmt:,.1f}"),
            ("EBITDA, the house view", f"{house:,.1f}"),
            ("Defensible band", f"{lo:,.0f}–{hi:,.0f}"),
            ("Enterprise value at resolution", f"{h.ev_at_resolution:,.0f}"),
            ("Fulcrum", fname),
            ("Structures the document permitted", ", ".join(sorted(lme_truth(CASE_ID)))
             or "none"),
            ("Path", h.path_label)]
    for t in s.tranches:
        final = h.final_prices.get(t.id)
        if final is None:
            continue
        line = f"{final:,.1f}"
        if t.id in h.participated_bonus:
            line += (f" in aggregate; {h.participated_bonus[t.id]:,.1f} in the group, "
                     f"{h.excluded_penalty.get(t.id, final):,.1f} outside it")
        rows.append((f"{t.name}, final", line))
    return rows



# ------------------------------------------------------------------ one thing at a time
# A new analyst is a blank page. In practice nothing is on the desk until the MD has put
# it there: a screen opens only once a step has reached it, the work list shows only the
# work of the steps reached, and the first time a screen opens he goes through it a
# section at a time, each one appearing as he explains it. What he says is general
# (what a section is and how to read it), never what this name's section shows.

ALWAYS = ("GUIDE", "HELP", "SCRN")


def _reached(c: Career) -> list[Step]:
    st = current(c)
    return list(SCRIPT) if st is None else list(SCRIPT[:SCRIPT.index(st) + 1])


def introduced(c: Career, fn: str) -> bool:
    """Whether the MD has brought this screen in yet. Everything is, once the case is done."""
    fn = (fn or "").upper()
    if fn in ALWAYS or current(c) is None:
        return True
    return any(fn in st.opens for st in _reached(c))


def screens_so_far(c: Career) -> list[str]:
    """The screens brought in so far, in the order he brought them."""
    out = ["GUIDE"]
    for st in _reached(c):
        for fn in st.opens:
            if fn not in out:
                out.append(fn)
    return out


def work_so_far(c: Career) -> set[str]:
    """What the work list may show: the knowledge the reached steps need, and the committee
    once the memo step is reached."""
    out: set[str] = set()
    for st in _reached(c):
        out |= {t[2:] for t in st.needs if t.startswith("k:")}
        if "ic" in st.needs:
            out.add("ic")
    return out


def toured(c: Career, fn: str) -> bool:
    return (fn or "").upper() in _guide(c).get("toured", [])


def note_toured(c: Career, fn: str) -> bool:
    """Record that he has been through this screen with you. True if this is new."""
    fn = (fn or "").upper()
    t = _guide(c).setdefault("toured", [])
    if not fn or fn in t:
        return False
    t.append(fn)
    return True


@dataclass(frozen=True)
class Lesson:
    at: str      # "HEAD TEXT" (start of a head's or a picture's title), "@type", or "tab:Name"
    title: str
    text: str


def _L(*rows):
    return tuple(Lesson(*r) for r in rows)


LESSONS: dict[str, tuple[Lesson, ...]] = {
    "SCRN": _L(
        ("@table", "THE NAMES ON THE DESK",
         "Every company on the desk is a row: who it is, what stage its trouble is at, and "
         "where its debt trades. Here there is one, Calderon. On the real desk there will be "
         "fifty, and choosing which ones to look at is half the job."),
    ),
    "GUIDE": _L(
        ("tab:This step", "YOUR NOTES FOR THIS STEP",
         "What this step is for, the screens to open, what to look for and what a good "
         "answer looks like. Come back here whenever you are unsure what to do next."),
        ("tab:The whole case", "WHERE YOU ARE",
         "The steps you have done, and how many are left. You get them one at a time."),
    ),
    "ACT": _L(
        ("@table", "THE WORK LIST",
         "Everything you can do on a name. Each line is a piece of work: what it is, the "
         "hours it costs, where on the floor it happens, and whether you can do it now. "
         "READY means you can: press its number. A day has eight hours, which is why on the "
         "real desk you will never do all of it on every name. Here you only see the work "
         "we have got to."),
    ),
    "DES": _L(
        ("@readout", "THE ANSWER FIRST",
         "The top of a screen is its verdict in one line. Every screen opens like this; "
         "the detail sits underneath for when you want it."),
        ("@kv", "THE KEY FIGURES",
         "A few public numbers. Leverage is debt divided by EBITDA: roughly how many years "
         "of earnings it would take to repay the debt. Above six times, lenders worry. The "
         "price is in cents on the dollar: 60 means the market pays 60 cents for every "
         "dollar the company owes."),
        ("HOW TO READ", "FOLDS",
         "Folded text is the explanation. Open it whenever a word is new to you."),
        ("tab:The one page", "THE ONE PAGE",
         "What a screener writes about a name: the business, the debt, the price. The "
         "question here is only whether this is worth hours of your day."),
        ("tab:The situation", "THE SITUATION",
         "What has gone wrong, and why someone is selling the debt. Distressed debt is "
         "cheap because somebody had to sell it, and a seller who has to sell is where "
         "your edge comes from."),
        ("tab:Business and industry", "THE BUSINESS",
         "What the company does, and the market it does it in."),
        ("tab:The tape", "THE TAPE",
         "The latest news on the name, newest first. The tape keeps running while you work."),
    ),
    "XL": _L(
        ("@table", "THE MODELS YOU BUILD",
         "Each row is a tab of the model, built in real Excel from the filings. XL and the "
         "row's number writes an empty sheet and opens it; when it is saved, XL, the number "
         "and SUBMIT hands it in. A call comes after the tab it stands on: the figure you "
         "type is the one your own sheet hands on, as an analyst builds the exhibit before "
         "writing the number in the memo."),
        ("HOW IT IS MARKED", "HOW IT IS MARKED",
         "The grader reads both the numbers and the formulas behind them. A sheet of typed "
         "numbers does not pass, however close they are."),
    ),
    "FIL": _L(
        ("ON FILE", "THE FILINGS",
         "What the company has told the world: an annual report (the 10-K) and three "
         "quarterly ones (the 10-Qs). Everything else you will see is built from these. "
         "Reading them costs nothing, and an analyst who skips them gets surprised."),
        ("WHAT TO DO WITH THEM", "WHAT TO DO WITH THEM",
         "Where to look first, and what to pull out of them."),
    ),
    "SU": _L(
        ("STEP 1", "A STEP SCREEN",
         "Every step opens like this: what the step is for in plain words, and the "
         "questions it answers. Read those questions; they are what the step is for."),
        ("@table", "SOURCES AND USES",
         "Where the money came from, and what it paid for. The two sides add up to the "
         "same number. If a buyer paid a lot for a business, mostly with borrowed money, "
         "that debt was always going to be heavy."),
        ("WHO IS SELLING", "WHO IS SELLING",
         "Why the debt is for sale now. A seller with a reason that has nothing to do "
         "with what the debt is worth is the opportunity."),
    ),
    "QA": _L(
        ("STEP 2", "STEP 2",
         "Before any numbers: is this a good business having a bad time, or a business "
         "that is going away? The two are priced very differently."),
        ("THE EIGHT BUSINESS RISKS", "THE EIGHT RISKS",
         "Eight ways a business gets into trouble, each scored one to five. Five is "
         "severe. Look for the fives."),
        ("INDUSTRY", "THE INDUSTRY",
         "The market the company sells into: growing, flat, or shrinking for good."),
        ("THE BUSINESS", "THE BUSINESS",
         "What this company does better or worse than its rivals."),
        ("MANAGEMENT", "MANAGEMENT",
         "Who runs it, and whether their record gives you a reason to believe them."),
    ),
    "FA": _L(
        ("INCOME STATEMENT", "THE INCOME STATEMENT",
         "Three years of what the company earned. Read across a row, not down a column: "
         "the direction is what matters. EBITDA is earnings before interest, tax and "
         "non-cash charges, roughly the cash the business makes before its lenders."),
        ("MARGINS", "MARGINS",
         "Each line as a share of revenue. A margin falling while revenue holds means "
         "costs are winning."),
        ("EBITDA, REPORTED", "TWO EBITDAS",
         "The EBITDA in the accounts, and management's adjusted one, which adds back "
         "costs they call one-off. The gap is where you earn your keep: decide which "
         "add-backs you believe, then call the number you would defend."),
        ("THREE YEARS", "AT A GLANCE",
         "The same figures as small lines, so you can see the shape at once."),
    ),
    "QTR": _L(
        ("THE YEAR, QUARTER BY QUARTER", "QUARTER BY QUARTER",
         "The same figures, one quarter at a time. A full year can hide a turn; the "
         "quarters show when it started."),
        ("EIGHT QUARTERS ·", "THE PICTURE",
         "Revenue as bars, the margin as a line. Watch whether the line bends before "
         "the bars do."),
        ("EIGHT QUARTERS AT A GLANCE", "AT A GLANCE",
         "Each line on its own, small, for the direction."),
        ("WHAT THE RUN-RATE SAYS", "THE RUN-RATE",
         "What the latest quarters say a full year looks like now. Never one quarter "
         "times four: most businesses sell more in some seasons than others."),
    ),
    "CF": _L(
        ("STEP 3(B)", "CASH",
         "Earnings are an opinion; cash is a fact. This step asks whether the company "
         "makes cash after paying everyone it has to."),
        ("FROM EBITDA TO FREE CASH FLOW", "FROM EBITDA TO CASH",
         "The walk from EBITDA down to free cash flow: less interest, tax, spending on "
         "equipment and stores, and cash tied up in stock. What is left can repay debt."),
        ("FREE CASH FLOW", "THE SAME, AS A TABLE",
         "The walk as figures, line by line."),
        ("THE RUNWAY", "THE RUNWAY",
         "How long cash and the undrawn revolver last at the current rate of burn. A "
         "revolver is a credit line the company can draw on, like an overdraft."),
        ("LIQUIDITY", "LIQUIDITY",
         "Cash plus what can still be borrowed. When it runs out the company defaults, "
         "whatever its earnings say."),
        ("CASH CONVERSION", "CASH CONVERSION",
         "Days of cash tied up in stock and in what customers owe, less the days the "
         "company takes to pay its suppliers. When suppliers want paying sooner, cash "
         "disappears fast."),
        ("NEAREST MATURITY", "THE NEXT MATURITY",
         "The next debt that must be repaid or refinanced. Its date is a clock."),
    ),
    "CAP": _L(
        ("THE STACK", "THE CAPITAL STRUCTURE",
         "All the company's debt, drawn as a stack: the most senior at the bottom, paid "
         "first if things go wrong; equity at the top, paid last. Each block's size is "
         "what is owed, and the figure on it is where it trades."),
        ("@table", "EACH LINE",
         "The same debt as a table: amount, interest rate, when it is due, what secures "
         "it and its price. The line number on the left is what you type to trade it."),
        ("ANALYTICS", "YIELDS",
         "What each line would pay you if it is repaid in full. Below about 70 cents a "
         "yield stops meaning much: the market is pricing what you get back in a "
         "restructuring, not the interest."),
        ("RATIOS", "RATIOS",
         "Leverage through each line: how many years of EBITDA of debt sit at or above it."),
    ),
    "MAT": _L(
        ("THE MATURITY WALL", "THE MATURITY WALL",
         "How much debt falls due each year. A tall bar soon is a wall the company must "
         "climb: refinance it, push it out, or default."),
        ("@table", "THE DETAIL",
         "Each bar's debt, line by line."),
    ),
    "FCST": _L(
        ("STEP 4", "FORECASTING",
         "Where leverage and cash go from here, in a base case and a bad one."),
        ("NET LEVERAGE", "THE TWO CASES",
         "Leverage each year in both cases. The downside matters most: it is the one "
         "the company has to survive."),
        ("BASE CASE", "THE BASE CASE",
         "The forecast if things go roughly as expected."),
        ("DOWNSIDE", "THE DOWNSIDE",
         "The same with sales and margins cut. If the downside runs out of cash or "
         "breaks a covenant, that is the case to price."),
    ),
    "VAL": _L(
        ("@readout", "THE ANSWER FIRST",
         "What the business might be worth, set against what the market is implying."),
        ("WHY THIS STEP MATTERS", "WHY VALUE",
         "In a restructuring, value is shared out in order of seniority, so what the "
         "whole business is worth decides who gets paid."),
        ("tab:Football field", "THE FOOTBALL FIELD",
         "Several ways of valuing the business, as bars side by side. Where they overlap "
         "is your range. It starts on management's EBITDA until you call your own."),
        ("tab:Comparables", "COMPARABLES",
         "Similar companies and the multiples of EBITDA they are valued at. If one does "
         "not belong, throw it out with EX and its number."),
        ("tab:Asset values", "ASSET VALUES",
         "What the assets would fetch if sold off. A floor, not a forecast."),
    ),
    "WF": _L(
        ("THE STACK, AND THE VALUE LINE", "THE WATERFALL",
         "Value pours in from the bottom: senior debt is paid in full before the next "
         "line gets anything. Where the value runs out is the fulcrum, the first line not "
         "paid in full. It usually ends up owning the company."),
        ("AT THE MARKET-IMPLIED", "AT TODAY'S PRICE",
         "What each line gets back if the business is worth what the market implies now."),
        ("BREAKEVEN", "BREAKEVEN",
         "The value at which each line is paid in full. Set it against your own range."),
    ),
    "DOCS": _L(
        ("@readout", "THE ANSWER FIRST",
         "What the credit agreement lets the company do to its lenders, in one line."),
        ("WHY THIS STEP MATTERS", "WHY DOCUMENTS",
         "The loan agreement is a contract. What it allows decides who can be pushed "
         "down the line, and who can be left behind."),
        ("tab:What can be done", "WHAT CAN BE DONE",
         "The moves the documents permit. A liability management exercise, or LME, is a "
         "company reshuffling its debt to buy time, often at some lenders' expense. "
         "Here is each move, and what it does to the waterfall."),
        ("tab:The document", "THE DOCUMENT",
         "Where the assets sit in the group, and what stops them being moved. A gap here "
         "is how collateral walks out of the door."),
        ("tab:Litigation", "LITIGATION",
         "Court fights over deals like these, and how they went."),
        ("tab:The exact wording", "THE WORDING",
         "The clauses themselves. Read them once: the whole fight is over a few sentences."),
    ),
    "COV": _L(
        ("@readout", "THE ANSWER FIRST",
         "Whether the company passes its tests, in one line."),
        ("tab:The test", "A COVENANT",
         "A covenant is a promise in the loan, such as keeping leverage under a level. "
         "Break it and lenders can call a default. The line shows where it is heading "
         "against the limit."),
        ("tab:Incurrence", "INCURRENCE",
         "A test that only matters when the company does something, such as borrowing more."),
        ("tab:How the EBITDA was built", "THE AGREEMENT'S EBITDA",
         "The agreement's own EBITDA, with the add-backs it allows. It is usually higher "
         "than the accounts', which is how covenants stay passed."),
    ),
    "MEMO": _L(
        ("STEP 7", "THE MEMO",
         "Your recommendation and the reasons for it, for the investment committee."),
        ("YOUR CALLS", "YOUR CALLS",
         "What you have called: EBITDA, value, the fulcrum, the documents and your view. "
         "The committee reads these first."),
        ("WHAT YOU HAVE SAID", "WHAT THEY ADD UP TO",
         "Your calls put together, as one position."),
        ("WHAT A COMMITTEE CAN SEE", "DO THEY AGREE",
         "Whether your calls agree with one another. A memo that values the bonds at 40 "
         "and recommends buying at 60 does not get money."),
    ),
    "TRAD": _L(
        ("@table", "THE TICKET",
         "Every line you can trade, at its price. B 1 5 buys $5M of line 1; S 1 5 sells "
         "it, or shorts it if you hold none."),
        ("@note", "THE COMMITTEE'S LIMIT",
         "What the committee lets you put at risk. Without its approval you cannot trade."),
    ),
    "DBRF": _L(
        ("@kv", "THE RESULT",
         "What the position made or lost, interest included."),
        ("YOUR CALLS ON THE STACK", "YOUR CALLS AGAINST WHAT HAPPENED",
         "Where you said the value would fall, against where it did."),
        ("AGAINST THE INDEX", "AGAINST THE MARKET",
         "The same money in a basket of distressed bonds. Beating that is the job."),
        ("YOUR LEGS", "EACH TRADE",
         "Every trade you made, and what it earned."),
        ("WHAT HAPPENED", "WHAT HAPPENED",
         "How the case ended, and why."),
        ("YOUR CALLS, MARKED", "YOUR CALLS, MARKED",
         "Each call marked right or wrong now the answer is known. Coherent and wrong "
         "happens; it is a different mistake from careless."),
    ),
}


def _matches(at: str, b: dict) -> bool:
    if at.startswith("@"):
        return b.get("type") == at[1:]
    if at.startswith("tab:"):
        return b.get("type") == "tabs" and any(p.get("name") == at[4:] for p in b["tabs"])
    lab = b.get("text") if b.get("type") == "head" else b.get("title")
    return isinstance(lab, str) and lab.upper().startswith(at.upper())


def lessons(fn: str, blocks: list[dict]) -> list[dict]:
    """Where each of his lessons on this screen goes: [{block, tab, title, text}], in order.

    `block` indexes `blocks`; `tab` is the tab to open for a lesson on one tab. A lesson
    whose section is not on the screen is left out."""
    out, at = [], 0
    for ls in LESSONS.get((fn or "").upper(), ()):
        for i in range(at, len(blocks)):
            if _matches(ls.at, blocks[i]):
                tab = None
                if ls.at.startswith("tab:"):
                    tab = next(j for j, p in enumerate(blocks[i]["tabs"])
                               if p.get("name") == ls.at[4:])
                out.append({"block": i, "tab": tab, "title": ls.title, "text": ls.text})
                at = i
                break
    return out
