"""Terminal screens, as blocks.

The front end knows how to draw five kinds of block and nothing else. Every screen is a
list of them, so adding a new screen is a function here and a line in `SCREENS` — no
front-end work. That is the point: the terminal has to grow to cover the seven steps, the
scorecard and the library, and it will only do that if each one is cheap.

Colour codes a cell may carry: '' plain, 'w' bright, 'm' muted, 'k' key (amber),
'g' good, 'r' bad, 'a' warning, 'b' reference.
"""
from __future__ import annotations

import pandas as pd

from analysis.metrics import (ForecastAssumptions, addback_bridge, capital_structure,
                              is_precedent,
                              credit_ratios, fcf_build, football_field,
                              forecast, income_statement, liquidity_table, margin_table,
                              market_implied_ev, maturity_ladder)
from analysis.benchmark import book_compare, case_compare
from analysis.paths import book_path, case_path, mark_history
from analysis.portfolio import (GROSS_LIMIT, SHORT_HOLD_DAYS, SHORT_LIMIT,
                                SINGLE_NAME_LIMIT, START_NAV, annualised)
from analysis.scorecard import fulcrum_truth, lme_truth
from analysis.steps import STEPS
from career import guided
from career.actions import ACTIONS, BY_KEY, RESEARCH, offers
from credit.bondmath import tranche_analytics, yield_is_meaningful
from credit.lme import available_structures, exposure_note, vulnerability_score

# ------------------------------------------------------------------ blocks
def head(t):            return {"type": "head", "text": t}
def rule():             return {"type": "rule"}
def text(lines):        return {"type": "text", "lines": lines if isinstance(lines, list) else [lines]}
def kv(rows, cols=2):   return {"type": "kv", "rows": rows, "cols": cols}
def table(cols, rows):  return {"type": "table", "cols": cols, "rows": rows}
def col(label, align="l", w=None, wrap=False):
    """A table column. Cells never wrap, because numbers are columns and have to align.
    `wrap=True` is for prose only: the cell wraps and `w` stops being a minimum, so a
    sentence gives way before the table runs past the screen."""
    c = {"label": label, "align": align, "w": w}
    if wrap:
        c["wrap"] = True
    return c
def note(t):            return {"type": "note", "text": t}
def bars(rows, mx=5):   return {"type": "bars", "rows": rows, "max": mx}


def readout(cards, title=""):
    """A row of small cards: a label, a figure, and what that figure means.

    The block the terminal most needed and did not have. A `kv` grid states values; this
    states a value and its consequence side by side, which is the difference between a
    screen you read and a screen that answers you. Each card is
    {label, value, colour, note}, and the note is the half-sentence that says why the
    number is the colour it is.
    """
    return {"type": "readout", "cards": cards, "title": title}


def card(label, value, colour="w", note_text=""):
    return {"label": label, "value": value, "c": colour, "note": note_text}


def tabs(tab_id, pages):
    """Several pages of blocks under one screen, one shown at a time.

    For a screen that had become one long scroll. `pages` is [(name, blocks)]; the
    terminal remembers which tab was open per screen, and with the command line empty
    the number keys switch between them, the way they already work on ACT.
    """
    return {"type": "tabs", "id": tab_id,
            "tabs": [{"name": n, "blocks": b} for n, b in pages]}


def fold(fold_id, title, blocks, closed=False):
    """Teaching that is open the first time it is seen and one line after that.

    Beginner-first stays true without re-reading the same paragraph on every visit.
    Whether it has been seen is remembered in the browser, per fold, never in the save.
    `closed=True` starts it shut even the first time: for the rest of a list whose first
    item is already shown, where opening it would put the whole list back on screen.
    """
    b = {"type": "fold", "id": fold_id, "title": title, "blocks": blocks}
    if closed:
        b["closed"] = True
    return b


def chips(items, title=""):
    """Short status pills. For states, not numbers: bands, verdicts, what is still missing."""
    return {"type": "chips", "items": items, "title": title}


def chip(text_, colour="m", strong=False):
    return {"t": text_, "c": colour, "strong": strong}


def spark(rows, title="", note_text=""):
    """Tiny inline series, one per row: label, the numbers, a value and a colour.

    Eight quarters or three years in a table is a row of figures you have to read in
    order and hold in your head. The same eight as a forty-pixel line is a direction you
    see without reading. Both ship together — the picture never replaces the arithmetic.
    """
    return {"type": "spark", "rows": rows, "title": title, "note": note_text}


def sparkrow(label, series, value="", colour="w", bars_=False):
    return {"label": label, "s": [float(x) for x in series], "v": value, "c": colour,
            "bars": bars_}


def linechart(days, series, title="", note_text="", unit="$M", ref=None, marks=None,
              between=False, key="", xlabel="DAY"):
    """A line chart over world days, drawn in on first sight.

    `series` is [{label, s, c}] with one value per day; `ref` an optional level line
    {v, label, c}; `marks` events on the first series [{d, label, c}]. `between` shades
    the gap between the first two series green where the first is ahead and red where it
    is behind, which is the only meaning those colours carry here. `key` names the chart
    so the renderer animates it once and not on every repaint.
    """
    return {"type": "linechart", "days": [int(d) for d in days],
            "series": [{"label": x["label"], "s": [float(v) for v in x["s"]],
                        "c": x.get("c", "w")} for x in series],
            "title": title, "note": note_text, "unit": unit, "ref": ref,
            "marks": marks or [], "between": between, "key": key, "xlabel": xlabel}


def calcurve(points, note_text=""):
    """Stated confidence against the rate actually hit, on the diagonal that means honest.

    The diagonal is the whole picture: a point above it is a range that held more often
    than claimed, below it is one that did not. Each point carries how many estimates
    sit behind it, because three is an anecdote and thirty is a record.
    """
    return {"type": "calcurve", "points": points, "note": note_text}


def fulcrum_ladder(g, s, n: int = 25):
    """The capital structure as a stack with the value line cutting through it.

    The one picture distressed investing actually needs, and the one Streamlit never had.
    Value fills the stack from the bottom; the claim the line stops inside is the fulcrum.
    Every step is a real waterfall computed here, so dragging the slider is not an
    animation — it is twenty-five answers.
    """
    # `g` is a parameter because the implied value has to be read off the *marked* price,
    # and the book is what carries the mark. It was reached as a free variable here and
    # the whole screen threw, which is what happens when a signature is not updated with
    # the call inside it.
    from analysis.metrics import market_implied_ev, recovery_at
    implied = market_implied_ev(s, g.career.book)
    lo, hi = 0.45, 1.70
    steps, claims = [], None
    for i in range(n):
        ev = implied * (lo + (hi - lo) * i / (n - 1))
        wf = recovery_at(s, ev)
        wf = wf[wf["claim"] != "Equity"]
        if claims is None:
            claims = [{"name": str(r["claim"]), "amount": float(r["amount"]),
                       "rank": int(r["rank"])} for _, r in wf.iterrows()]
        steps.append({
            "ev": round(ev, 0),
            "pct": [round(float(r["recovery_pct"]), 1) for _, r in wf.iterrows()],
            "fulcrum": next((j for j, (_, r) in enumerate(wf.iterrows()) if r["fulcrum"]), -1)})
    start = min(range(n), key=lambda i: abs(steps[i]["ev"] - implied))
    # The step nearest the market IS the market, exactly, so the picture and the table
    # under it can never disagree by a rounding step.
    wf = recovery_at(s, implied)
    wf = wf[wf["claim"] != "Equity"]
    steps[start] = {
        "ev": round(implied, 0),
        "pct": [round(float(r["recovery_pct"]), 1) for _, r in wf.iterrows()],
        "fulcrum": next((j for j, (_, r) in enumerate(wf.iterrows()) if r["fulcrum"]), -1)}
    return {"type": "fulcrum", "claims": claims, "steps": steps, "start": start,
            "implied": round(implied, 0)}


def covpath(points, levels, labels, breach_at=None, note_text="", metric="Net leverage"):
    """The covenant over time: what happened, where it goes, and where the line is.

    A compliance table tells you the company passed on five dates. It cannot show you the
    quarter the test catches up with the business, which is the only thing anyone wants
    from a schedule. Solid is what has been reported; dashed is where the trajectory of
    the most recent half puts it; gold is the level, stepping down as the agreement says.
    Where those two cross is the answer.
    """
    return {"type": "covpath", "points": points, "levels": levels, "labels": labels,
            "breach_at": breach_at, "note": note_text, "metric": metric}


def flow(nodes, links, note_text=""):
    """A two-column Sankey: what each claim was, and what it became."""
    return {"type": "flow", "nodes": nodes, "links": links, "note": note_text}


def chart(x, series, title="", note_text="", unit="", refs=None, bands=None, marks=None,
          key="", unit2="", fit=False, fit2=False):
    """Bars and lines over labelled steps (years, quarters), with level lines and bands.

    The general picture for a screen whose table is a row of figures in order. `x` is the
    labels; `series` is [{label, kind: 'bar'|'line', v: [number or None], c, dash}], one
    value per label, None where the series has nothing to say; `refs` are horizontal
    lines [{v, label, c}]; `bands` shade between two per-label arrays
    [{lo, hi, c: colour or one colour per label, label}]; `marks` are events
    [{i, label, c}] at a label's index. A bar series with `base` floats from it (a
    bridge); a line with `axis: 2` is read against its own scale, in `unit2`; a
    `quiet` series draws no figure or dot on each point, for long weekly runs.
    `fit` lets the scale start at the data rather than zero, for lines whose movement
    is small against their level (a yield curve); never for bars, whose height is the
    figure. `fit2` does the same for the second axis. Colours
    follow the cell codes: green, amber and red only where they carry meaning.
    """
    def nums(v):
        return [None if a is None else float(a) for a in v]
    return {"type": "chart", "x": [str(a) for a in x],
            "series": [{"label": sr["label"], "kind": sr.get("kind", "line"),
                        "v": nums(sr["v"]), "c": sr.get("c", "w"),
                        "dash": bool(sr.get("dash")),
                        "base": nums(sr["base"]) if sr.get("base") else None,
                        "axis": int(sr.get("axis", 1)),
                        "quiet": bool(sr.get("quiet"))} for sr in series],
            "refs": [{"v": float(r["v"]), "label": r.get("label", ""), "c": r.get("c", "m")}
                     for r in (refs or [])],
            "bands": [{"lo": nums(bd["lo"]), "hi": nums(bd["hi"]), "c": bd.get("c", "m"),
                       "label": bd.get("label", "")} for bd in (bands or [])],
            "marks": marks or [], "title": title, "note": note_text, "unit": unit,
            "unit2": unit2, "key": key, "fit": bool(fit),
            "fit2": bool(fit2)}


def stack(claims, ev=None, title="", note_text="", band=None):
    """The capital structure as blocks, senior at the bottom, each as tall as its face.

    `claims` is [{name, face, rank, mark, kind, tags}], senior first; `mark` is the
    marked mid (None for a claim that does not trade); `tags` are optional labels
    [{t, c}] drawn beside the block. `ev` is an optional value line {v, label} drawn
    across the stack from the bottom, the way value fills it; `band` an optional range
    {lo, hi, c, label} shaded across it. Blocks are shaded by seniority, never green,
    amber or red: rank is not good or bad news.
    """
    return {"type": "stack", "claims": claims, "ev": ev, "band": band, "title": title,
            "note": note_text}


def org(nodes, links, title="", note_text=""):
    """A group-structure diagram: who owns whom, who guarantees, where assets can go.

    `nodes` are [{id, label, sub, kind, row, col}] with kind one of parent, guarantor,
    restricted, unrestricted; rows run from the parent down. `links` are
    [{a, b, kind: 'owns'|'moves', label, c, dash}]: ownership is a plain line, a route
    assets can take out of your collateral is an arrow, red when the document leaves it
    open and green when it is shut.
    """
    return {"type": "org", "nodes": nodes, "links": links, "title": title,
            "note": note_text}


def _num(v, fmt=",.1f", good=None):
    try:
        s = format(float(v), fmt)
    except (TypeError, ValueError):
        return [str(v), "m"]
    return [s, good or ""]


def _df_rows(df: pd.DataFrame, index_name=True, fmt=",.1f", pct=False):
    """Rows for a table. `pct` scales fractions to percentages and blanks a missing one.

    The margin table comes out of the engine as fractions, which is right for the engine
    and unreadable on a screen: a 32.9% gross margin printed as 0.3, and a first year
    with no prior to compare against printed as "nan".
    """
    rows = []
    for idx, r in df.iterrows():
        cells = [[str(idx), "w"]] if index_name else []
        for v in r:
            if not isinstance(v, (int, float)):
                cells.append([str(v), ""])
                continue
            if v != v:                       # NaN: there is no prior year to compare to
                cells.append(["\u2014", "m"])
                continue
            cells.append(_num(v * 100 if pct else v, fmt))
        rows.append(cells)
    return rows


# ------------------------------------------------------------------ screens
def scr_scrn(g, s=None):
    st = g.state()
    rows = []
    for r in st["screen"]:
        done = "█" * r["done"] + "░" * (6 - r["done"])
        pxc = "r" if r["px"] < 55 else ("a" if r["px"] < 80 else "g")
        rows.append([
            [r["id"], "k"], [r["name"][:28], "w" if r["screened"] else "m"],
            [r["sector"][:22], "m"], [r["stage"][:16], "m"],
            [f'{r["px"]:.1f}', pxc], [done, "k"],
            [f'{r["approved"]:,.0f}' if r["approved"] else "—",
             "g" if r["approved"] else "m"],
        ])
    return {
        "title": "SCRN · THE SCREEN",
        "sub": f'{len(rows)} names being shown · day {st["day"]} · {st["date"]}',
        "blocks": [
            table([col("TKR", "l", 6), col("NAME", "l", 29), col("SECTOR", "l", 23),
                   col("STAGE", "l", 17), col("CHEAP", "r", 7), col("WORK", "l", 8),
                   col("APPR $M", "r", 9)], rows),
            note("Select a name with the cursor and ENTER, or type its ticker and GO. "
                 "WORK is the six pieces of research; it is the column that decides what "
                 "the committee will approve."),
        ], "select": [r["id"] for r in st["screen"]]}


def _px(g, s, tranche_id):
    """The two-way price as the book would actually fill it.

    Every screen must go through this. The case author's bid and ask are an anchor, not
    a quote: the credit cycle marks them, and for a while after the macro layer went in
    the screens printed the anchor while the ticket filled at the mark. In an ordinary
    friendly market that put four points between the price on TRAD and the price you got.
    A terminal that misquotes the market is worse than one with no market in it.
    """
    return g.career.book.quote(s, tranche_id)


def _pxmid(g, s, tranche_id):
    lo, hi = _px(g, s, tranche_id)
    return (lo + hi) / 2


def _cheapest(g, s):
    """The lowest-priced tranche in the structure: the paper the screen is really about.

    Ranked on the marked price, not the anchor, because in a shut market the cheapest
    thing on the screen is whatever the cycle has hit hardest.
    """
    return min(s.tranches, key=lambda x: _px(g, s, x.id)[0])


def _cohort_block(g, s, cheap):
    """Cheap against what. The question an analyst asks first, which had no answer here.

    A price on its own is not information. 42 is cheap if the cohort is at par and dear
    if the cohort is at 30, and until there was a macro layer there was no cohort — the
    only way to form any view was to do the full recovery work, which is two days. This
    is the half-hour version: the rating the reported ratios earn, what that rating pays
    across the market this week, and what this paper pays.

    Where the yield has stopped meaning anything the comparison is refused rather than
    printed. Below about seventy cents the market is pricing to a recovery, not to a
    spread, and a spread of eleven thousand over is arithmetic rather than analysis \u2014
    the same line `yield_is_meaningful` already holds everywhere else.
    """
    from situations.macro import rating_of
    m = getattr(g.career.book, "macro", None)
    if m is None:
        return []
    rating = rating_of(s)
    cohort = m.spread(rating)
    word, _, colour = m.weather

    cards = [
        card("AGENCY-STYLE RATING", rating, "m", "on reported EBITDA, not adjusted"),
        card("WHAT THAT PAYS", f"{cohort:,.0f}bp", "m",
             f"across the market this week \u00b7 {word.lower()}"),
    ]
    # At the marked price, not the anchor. Left to its default this computed the spread
    # on the author's price two rows below a card quoting the market's, and on a name
    # sitting either side of seventy cents it could say "priced to a recovery" about
    # paper the market was pricing to maturity.
    a = tranche_analytics(cheap, price=_pxmid(g, s, cheap.id), macro=m)
    if yield_is_meaningful(a):
        gap = a.spread_bp - cohort
        cards.append(card("THIS PAPER PAYS", f"{a.spread_bp:,.0f}bp",
                          "g" if gap > 150 else ("r" if gap < -100 else "m"),
                          f"{gap:+,.0f} against its own cohort"))
    else:
        cards.append(card("THIS PAPER PAYS", "no spread", "a",
                          "it is priced to a recovery, not to a maturity"))
    return [readout(cards, "CHEAP AGAINST WHAT"),
            note("A rating is not a view, and this one is computed off the reported "
                 "numbers rather than the ones you would defend \u2014 that gap is itself "
                 "worth seeing. What the cohort buys you is the only thing a price alone "
                 "cannot give: somewhere to stand. MACRO has the whole grid.")]


def _screen_card(g, s):
    """The one page a screen actually produces.

    Everything here is public: a market price, figures out of the filing, and a published
    recovery benchmark. None of it is an answer. It is assembled so that half an hour buys
    a real decision — is the cheapest paper cheap *against what this seniority usually
    recovers*, given this much leverage and this little runway — rather than a turnstile.
    What it must never contain is anything the work is supposed to produce: no fulcrum, no
    recovery estimate, no view on what the documents permit.
    """
    from credit.recovery import long_run_recovery, RECENT_FIRST_LIEN
    from career.actions import ACTIONS, RESEARCH

    ltm = s.years[-1]
    r = credit_ratios(s)
    liq = liquidity_table(s)
    cash = float(liq.iloc[0, 0]) if len(liq) else ltm.cash
    undrawn = float(liq.iloc[1, 0]) if len(liq) > 1 else 0.0
    runway = float(liq.iloc[4, 0]) if len(liq) > 4 else 0.0

    cheap = _cheapest(g, s)
    cbid, cask = _px(g, s, cheap.id)
    bench = long_run_recovery(cheap.rank)
    gap = cbid - bench
    near = min(s.tranches, key=lambda x: x.months_to_maturity)
    through = s.leverage_through(cheap.rank)
    cover = r["Interest coverage"]
    hours = sum(a.hours for a in ACTIONS if a.key in RESEARCH or a.key in ("memo", "ic"))

    rows = [
        ["Cheapest paper", [f"{cheap.name} · {cheap.seniority_label}", "w"]],
        ["Market", [f"{cbid:.1f} / {cask:.1f}", "r" if cbid < 55 else "a"]],
        [f"Long-run recovery, {cheap.seniority_label.lower()}", [f"{bench}%", "m"]],
        ["The market against that", [f"{gap:+.0f} points",
                                     "r" if gap < -15 else ("g" if gap > 10 else "a")]],
        ["Leverage through it, tranches only", [f"{through:.1f}x",
                                                 "r" if through > 6 else "a"]],
        ["Drawn revolver, ahead of all of it", [f"{s.abl_drawn:,.0f}",
                                                "a" if s.abl_drawn else "m"]],
        ["Gross / net, revolver included", [
            f'{r["Gross leverage"]:.1f}x / {r["Net leverage"]:.1f}x',
            "r" if r["Gross leverage"] > 6 else "a"]],
        ["Interest cover", [f"{cover:.2f}x", "r" if cover < 1.2 else "g"]],
        ["Nearest maturity", [f"{near.name}, {near.months_to_maturity} months",
                              "r" if near.months_to_maturity <= 18 else ""]],
        ["Liquidity", [f"{cash + undrawn:,.0f} ({cash:,.0f} cash, {undrawn:,.0f} undrawn)", ""]],
        ["Runway at this burn", [f"{runway:.1f} quarters",
                                 "r" if runway < 6 else ("a" if runway < 12 else "g")]],
        ["Financial maintenance test", [
            "yes" if s.docs.maintenance_covenant and "no longer" not in
            s.docs.maintenance_covenant.lower() else "covenant-lite", "m"]],
        ["Cost to cover this properly", [
            f"{hours:.1f} hours \u00b7 {hours/8:.1f} days of a week that has five", "a"]],
    ]
    blocks = [head("THE ONE PAGE"), kv(rows, cols=2)] + _cohort_block(g, s, cheap)
    if s.abl_drawn:
        blocks.append(note(
            "Two leverage figures because there are two answers. The first counts the "
            "tranches; the second adds the drawn revolver, which ranks ahead of every one "
            "of them. Leases and factored receivables are in neither, and on some names "
            "they are the difference between a credit that works and one that does not."))

    if cheap.rank <= 3:
        blocks.append(note(
            f"First lien recoveries have fallen to {RECENT_FIRST_LIEN[0]}-"
            f"{RECENT_FIRST_LIEN[1]}% from the high 70s — cov-lite structures, thin "
            f"cushions and liability management layering. The {bench}% above is the long "
            f"run, not the recent one, and on a document written in the last few years the "
            f"recent band is the fairer anchor."))
    blocks.append(note(
        "This is what half an hour buys: public prices, figures from the filing and a "
        "published benchmark, assembled. It is not an answer. Whether the discount is "
        "the market being wrong or the market being early is the two days, not the "
        "half hour."))

    recent = sorted([n for n in s.news if n.day <= 0], key=lambda n: n.day)[-2:]
    if recent:
        blocks += [rule(), head("LAST ON THE TAPE"),
                   table([col("SOURCE", "l", 22), col("HEADLINE", "l", 74)],
                         [[[n.source[:22], "m"], [n.headline[:74], "w"]] for n in recent])]
    return blocks


def scr_des(g, s):
    c = g.career
    screened = c.knowledge.has(s.id, "screened")
    cheap = _cheapest(g, s)
    blocks = [
        kv([["SECTOR", [s.sector, "w"]], ["STAGE", [s.stage, "a"]],
            ["AS OF", [s.as_of, "w"]], ["DIFFICULTY", ["\u2605" * s.difficulty, "k"]],
            ["CHEAPEST", [f"{_px(g, s, cheap.id)[0]:.1f}",
                          "r" if _px(g, s, cheap.id)[0] < 55 else "a"]],
            ["TRANCHES", [f"{len(s.tranches)}", "w"]]], cols=3),
    ]
    if not screened:
        # Before the half hour, a name shows what a board row shows and nothing more.
        # Leverage, liquidity and the situation used to be free here, which made the
        # screen a turnstile: there was nothing left for it to reveal.
        blocks += [
            rule(), head("NOT YET SCREENED"),
            text([s.one_liner,
                  "",
                  "Half an hour at your desk gets the one page: what the cheapest paper "
                  "costs set against what paper of its seniority has historically been "
                  "worth, how much debt sits in front of it, when the first of it comes "
                  "due, how long the cash lasts, what the agreement tests, and the last "
                  "of the tape. Enough to decide whether this name deserves two days of "
                  "a week that only has five."]),
            note("ACT, then press the number beside Screen the name."),
        ]
        return {"title": f"{s.id} DES \u00b7 {s.name.upper()}", "sub": s.one_liner,
                "blocks": blocks}

    # Screened: the answer, then the page in tabs. Everything that was on the one long
    # scroll is still here (tests/test_density.py holds it to the old screen string for
    # string); the reading notes fold after the first visit.
    card_blocks = _screen_card(g, s)
    tape_at = next((i for i, b in enumerate(card_blocks)
                    if b["type"] == "head" and b["text"] == "LAST ON THE TAPE"), len(card_blocks))
    page = [b for b in card_blocks[:tape_at] if b["type"] not in ("note", "rule")]
    reading = [b for b in card_blocks[:tape_at] if b["type"] == "note"]
    tape = [b for b in card_blocks[tape_at:] if b["type"] != "rule"]

    situation = [head("THE SITUATION"), text(_para(s.situation)),
                 head("WHY THE PAPER IS AVAILABLE"), text(_para(s.why_capital))]
    done = [k for k in RESEARCH if c.knowledge.has(s.id, k)]
    gate = {"industry": ("INDUSTRY AND MANAGEMENT", s.industry + "\n\n" + s.management),
            "filings": ("BUSINESS", s.business)}
    business = []
    for k, (title, body) in gate.items():
        if k in done:
            # Every paragraph: the write-ups are 300+ words a section, and a three-paragraph
            # cap hid most of them, including a whole management write-up behind the industry.
            business += [head(title), text(_para(body, limit=None))]
        else:
            business += [head(title), note(f"Locked. Do the work at the office "
                                           f"({'research' if k == 'industry' else 'your desk'}).")]
    pages = [("The one page", page), ("The situation", situation),
             ("Business and industry", business)] + ([("The tape", tape)] if tape else [])
    out = [_des_answer(page)] + blocks
    if reading:
        out.append(fold("DES-read", "HOW TO READ THE ONE PAGE", reading))
    out.append(tabs("DES", pages))
    return {"title": f"{s.id} DES \u00b7 {s.name.upper()}", "sub": s.one_liner, "blocks": out}


def _des_answer(page):
    """The four figures the half hour is for, read off the one page's own rows.

    Read rather than recomputed, so the cards and the table cannot disagree: the cheapest
    paper, how far it sits from what its seniority has recovered, the runway, and the
    nearest maturity.
    """
    rows = next(b for b in page if b["type"] == "kv")["rows"]
    by = {r[0]: r[1] for r in rows}
    bench_label, bench = next((r[0], r[1][0]) for r in rows
                              if r[0].startswith("Long-run recovery"))
    seniority = bench_label.split(", ", 1)[-1]
    gap = by["The market against that"]
    near_name, _, near_months = by["Nearest maturity"][0].rpartition(", ")
    liq = by["Liquidity"][0].split(" ")[0]
    return readout([
        card("CHEAPEST PAPER", by["Market"][0], by["Market"][1] or "w", by["Cheapest paper"][0]),
        card("AGAINST ITS SENIORITY", gap[0], gap[1] or "a",
             f"against the {bench} that {seniority} has recovered"),
        card("RUNWAY", by["Runway at this burn"][0], by["Runway at this burn"][1] or "w",
             f"liquidity {liq}M"),
        card("NEAREST MATURITY", near_months, by["Nearest maturity"][1] or "w", near_name),
    ])


def _para(t, limit=3):
    return [p.strip() for p in str(t).split("\n") if p.strip()][:limit]


def scr_cap(g, s):
    if not g.career.knowledge.has(s.id, "capstruct"):
        return _locked("CAP", s, "Map the capital structure at your desk first. "
                                 "1.5 hours. Until then this screen is a price and nothing else.")
    cs = capital_structure(s, book=g.career.book)
    rows = []
    for _, r in cs.iterrows():
        rows.append([[str(r["Tranche"])[:30], "w"],
                     _num(r["Amount $M"], ",.0f"), _num(r["Cumulative $M"], ",.0f"),
                     _num(r["Price"], ",.1f"),
                     _num(r["Market value $M"], ",.0f"),
                     [f'{r["Leverage through"]:.1f}x' if pd.notna(r["Leverage through"]) else "—", "a"]])
    an = []
    _m = getattr(g.career.book, "macro", None)
    for t in s.tranches:
        _b, _a = _px(g, s, t.id)
        a = tranche_analytics(t, price=(_b + _a) / 2, macro=_m)
        ok = yield_is_meaningful(a)
        an.append([[t.name[:30], "w"], [f"{_b:.2f}/{_a:.2f}", ""],
                   [t.coupon, "m"], [t.maturity, "m"],
                   [f"{a.ytm*100:.1f}%" if ok else "n.m.", "g" if ok else "a"],
                   # A note that pays in kind pays no cash, so coupon over price is
                   # no cash yield at all.
                   ["PIK" if "PIK" in str(t.coupon).upper() else
                    f"{a.current_yield*100:.1f}%" if not a.trades_flat else "flat", ""],
                   [f"{a.spread_bp:.0f}" if ok else "—", ""],
                   [f"{a.mod_duration:.2f}" if ok else "—", ""]])
    r = credit_ratios(s)
    return {"title": f"{s.id} CAP · CAPITAL STRUCTURE", "sub": s.name, "blocks": [
        cap_stack(g, s, cs),
        table([col("TRANCHE", "l", 31), col("AMT", "r", 8), col("CUM", "r", 8),
               col("PX", "r", 7), col("MKT VAL", "r", 9), col("LEV THRU", "r", 9)], rows),
        rule(), head("ANALYTICS"),
        table([col("TRANCHE", "l", 31), col("BID/ASK", "r", 13), col("CPN", "l", 9),
               col("MATURITY", "l", 10), col("YTM", "r", 7), col("CURR", "r", 7),
               col("SPRD", "r", 6), col("DUR", "r", 6)], an),
        note("Below about 70 cents a yield to maturity stops meaning anything, so it reads "
             "n.m. and the instrument is priced to recovery instead. A note that pays in "
             "kind reads PIK under CURR: it pays its interest in more notes, not cash."),
        rule(), head("RATIOS"),
        # Everything here is a multiple except the cash-flow ratio, which is a percentage.
        kv([[k.upper(), [f"{v:.1%}" if "fcf" in k.lower() else f"{v:.2f}x",
                         "r" if ("lev" in k.lower() and v > 6) or
                                ("cover" in k.lower() and v < 1.2) or
                                ("fcf" in k.lower() and v < 0) else ""]]
            for k, v in r.items()], cols=3),
    ]}


def scr_fa(g, s):
    if not g.career.knowledge.has(s.id, "filings"):
        return _locked("FA", s, "Read the filings at your desk first. 2.5 hours.")
    ist = income_statement(s.years)
    mg = margin_table(s.years)
    return {"title": f"{s.id} FA · FINANCIAL ANALYSIS", "sub": s.name, "blocks": [
        head("INCOME STATEMENT  $M"),
        table([col("", "l", 30)] + [col(c.upper(), "r", 12) for c in ist.columns],
              _df_rows(ist, fmt=",.0f")),
        rule(), head("MARGINS  %"),
        table([col("", "l", 30)] + [col(c.upper(), "r", 12) for c in mg.columns],
              _df_rows(mg, fmt=",.1f", pct=True)),
        fa_chart(s),
        spark([
            sparkrow("Revenue", [y.revenue for y in s.years],
                     f"{s.years[-1].revenue:,.0f}",
                     "g" if s.years[-1].revenue >= s.years[0].revenue else "r"),
            sparkrow("Reported EBITDA", [y.ebitda for y in s.years],
                     f"{s.years[-1].ebitda:,.0f}",
                     "g" if s.years[-1].ebitda >= s.years[0].ebitda else "r", bars_=True),
            sparkrow("EBITDA margin %",
                     [100 * y.ebitda / y.revenue if y.revenue else 0 for y in s.years],
                     f"{100 * s.years[-1].ebitda / s.years[-1].revenue:,.1f}%",
                     "g" if (s.years[-1].ebitda / max(s.years[-1].revenue, 1)
                             >= s.years[0].ebitda / max(s.years[0].revenue, 1)) else "r"),
            sparkrow("The add-back gap",
                     [y.adjusted_ebitda - y.ebitda for y in s.years],
                     f"{s.years[-1].adjusted_ebitda - s.years[-1].ebitda:,.0f}",
                     "r" if (s.years[-1].adjusted_ebitda - s.years[-1].ebitda)
                     > (s.years[0].adjusted_ebitda - s.years[0].ebitda) else "a",
                     bars_=True),
        ], "THREE YEARS AT A GLANCE",
           "Oldest on the left. The last line is the one to look at: an add-back gap "
           "that widens every year is a company whose exceptional costs are not "
           "exceptional."),
        note("Management's adjusted EBITDA and the reported figure are both here. The gap "
             "between them is Step 3(a), and it is yours to judge, not theirs."),
    ]}


def scr_mat(g, s):
    """The maturity ladder, which was free and should never have been.

    `CAP` charges 1.5 hours for the capital structure and this screen was handing over
    most of it — every instrument, its size, its maturity and the months to it — to
    anyone who typed four letters. The screening card sells "the nearest maturity" as
    one of the six facts you pay half an hour for, and this gave away the whole ladder
    underneath it. A gate on one screen and not on the one beside it is not a gate.
    """
    if not g.career.knowledge.has(s.id, "capstruct"):
        return _locked("MAT", s, "Map the capital structure first \u2014 1.5 hours at your "
                                 "desk. The nearest maturity is on the screening page; "
                                 "the ladder underneath it is the work.")
    ml = maturity_ladder(s)
    return {"title": f"{s.id} MAT · MATURITIES", "sub": s.name, "blocks": [
        maturity_wall(s, ml),
        table([col("INSTRUMENT", "l", 32), col("AMT $M", "r", 10),
               col("MATURES", "l", 12), col("MONTHS", "r", 8)],
              [[[str(r["Instrument"])[:31], "w"], _num(r["Amount $M"], ",.0f"),
                [str(r["Matures"]), "m"],
                [f'{r["Months"]:.0f}', "r" if r["Months"] < 18 else ""]]
               for _, r in ml.iterrows()]),
        note("A maturity inside eighteen months with no refinancing in sight is the clock "
             "the whole situation runs on."),
    ]}


def cap_stack(g, s, cs=None):
    """CAP's picture: each claim as tall as its face, the marked mid on it, and the
    value the market implies drawn across. Marks and face only, so nothing private."""
    cs = capital_structure(s, book=g.career.book) if cs is None else cs
    by_name = {t.name: t for t in s.tranches}
    claims = []
    for _, r in cs.iterrows():
        name = str(r["Tranche"])
        if name.startswith("Less"):
            continue
        t = by_name.get(name)
        claims.append({"name": name, "face": round(float(r["Amount $M"]), 1),
                       "rank": int(t.rank) if t else 1,
                       "mark": round(float(r["Price"]), 2) if t else None})
    implied = market_implied_ev(s, g.career.book)
    return stack(claims, ev={"v": round(implied, 1),
                             "label": f"WHAT THE MARKET IMPLIES ${implied:,.0f}M"},
                 title="THE STACK \u00b7 SENIOR AT THE BOTTOM",
                 note_text="Each block is as tall as what is owed; the figure on it is "
                           "the marked mid. Value fills the stack from the bottom, so "
                           "the line is where the prices say the money runs out.")


def _year_of(matures: str) -> str:
    m = str(matures)
    return m[-4:] if m[-4:].isdigit() else ("Revolver" if m == "Revolving" else "Now")


def maturity_wall(s, ml=None):
    """MAT's picture: what falls due each year against the cash that can meet it.

    Red is a year inside eighteen months that liquidity cannot cover, amber one inside
    eighteen months that it can, the rest muted. Liquidity is cash plus the undrawn
    revolver, the same figure CF's runway is built on."""
    ml = maturity_ladder(s) if ml is None else ml
    liq = float(s.liquidity)
    due, soon = {}, {}
    for _, r in ml.iterrows():
        y = _year_of(r["Matures"])
        due[y] = due.get(y, 0.0) + float(r["Amount $M"])
        soon[y] = min(soon.get(y, 999), int(r["Months"]))
    years = sorted(int(y) for y in due if y.isdigit())
    labels = [y for y in ("Now", "Revolver") if y in due]
    if years:
        labels += [str(y) for y in range(years[0], years[-1] + 1)]
    v, cols = [], []
    for y in labels:
        a = due.get(y)
        v.append(a)
        if y == "Revolver":
            cols.append("m")
        elif y == "Now" or (a and soon.get(y, 999) < 18 and a > liq):
            cols.append("r")
        elif a and soon.get(y, 999) < 18:
            cols.append("a")
        else:
            cols.append("m")
    return chart(labels, [{"label": "DUE", "kind": "bar", "v": v, "c": cols}],
                 title="THE MATURITY WALL \u00b7 $M DUE EACH YEAR", unit="$M",
                 refs=[{"v": liq, "label": f"LIQUIDITY ${liq:,.0f}M", "c": "b"}],
                 note_text="Bars are what falls due; the blue line is cash plus the "
                           "undrawn revolver. A bar above the line inside eighteen months "
                           "is a maturity the company cannot pay from what it has. The "
                           "revolver bar is what is drawn on it today.")


def news_chart(g, s):
    """NEWS's picture: the mark on one tranche, with each item where it fell.

    The mark moves with the credit cycle (MACRO), not with these headlines; the markers
    show when each one landed against it. Only items already out are drawn."""
    try:
        seed, today = g.world.seed, int(g.career.clock.world_day)
        arr = g.world.arrival_of(s.id)
    except (AttributeError, TypeError):
        return []
    if arr is None:
        return []
    held = [tid for (cid, tid), p in g.career.book.positions.items()
            if cid == s.id and p.face and tid != "EQUITY"]
    tid = held[0] if held else next((t.id for t in s.tranches if t.rank > 1),
                                    s.tranches[0].id if s.tranches else None)
    if tid is None:
        return []
    # The chart starts at the campaign's first day; older items are in the table.
    out = [n for n in g.world.news_out(s, today) if arr + n.day >= 0]
    start = min([arr + n.day for n in out] + [today - 26 * 5])
    weeks = max(2, (today - max(0, start)) // 5 + 1)
    h = mark_history(s, tid, today, seed, weeks=weeks)
    if len(h) < 2:
        return []
    marks = [{"d": arr + n.day, "label": n.source[:10],
              "c": "g" if n.impact == "bullish" else ("r" if n.impact == "bearish" else "m")}
             for n in out]
    return [linechart([d for d, _ in h],
                      [{"label": s.tranche(tid).name[:22], "s": [m for _, m in h], "c": "w"}],
                      title="THE MARK, WITH THE TAPE ON IT", unit="pts", marks=marks,
                      key=f"news-{s.id}-{today}",
                      note_text="The mid each week, marked to the credit cycle. Each dot "
                                "is an item from the tape on the day it landed: green "
                                "bullish, red bearish. The price here follows the market, "
                                "not the headline; whether the headline is real is yours "
                                "to judge.")]


def group_structure(s):
    """DOCS's picture of the group, drawn from the document's own flags.

    Who the lenders have a claim on (the parent and the guarantors, which pledge the
    collateral), who they do not (restricted subsidiaries that do not guarantee, and an
    unrestricted subsidiary outside the covenants altogether), and the routes by which
    assets can leave the collateral. A route is red when the document leaves it open and
    green when it shuts it; ownership lines carry no colour."""
    d = s.docs
    nodes = [
        {"id": "p", "label": s.name[:26], "sub": "parent \u00b7 borrower", "kind": "parent",
         "row": 0, "col": 1},
        {"id": "g", "label": "Guarantor subsidiaries", "sub": "pledge the collateral",
         "kind": "guarantor", "row": 1, "col": 0},
        {"id": "r", "label": "Non-guarantor subsidiaries", "sub": "restricted, no guarantee",
         "kind": "restricted", "row": 1, "col": 2},
        {"id": "u", "label": "Unrestricted subsidiary", "sub": "outside the covenants",
         "kind": "unrestricted", "row": 2, "col": 1},
    ]
    basket = float(d.unrestricted_basket or 0)
    links = [
        {"a": "p", "b": "g", "kind": "owns", "label": ""},
        {"a": "p", "b": "r", "kind": "owns", "label": ""},
        {"a": "g", "b": "r", "kind": "moves",
         "label": "investments in non-guarantors", "c": "a", "dash": False},
        {"a": "g", "b": "u", "kind": "moves",
         "label": f"${basket:,.0f}M basket" if basket else "no basket",
         "c": "r" if basket else "g", "dash": not basket},
        {"a": "r", "b": "u", "kind": "moves",
         "label": "trapdoor: no cap" if d.trapdoor else "trapdoor shut",
         "c": "r" if d.trapdoor else "g", "dash": not d.trapdoor},
    ]
    release = ("released if no longer wholly owned"
               if d.guarantor_release == "ceases_to_be_wholly_owned" else
               "released only if no longer a subsidiary")
    nodes[1]["foot"] = release
    nodes[1]["foot_c"] = "r" if d.guarantor_release == "ceases_to_be_wholly_owned" else "g"
    return org(nodes, links, title="THE GROUP \u00b7 WHERE THE ASSETS CAN GO",
               note_text="Your claim reaches the parent and the guarantors. Assets moved "
                         "to a non-guarantor sit behind that subsidiary's own creditors; "
                         "assets in an unrestricted subsidiary are outside the covenants "
                         "and can secure new debt ahead of you. Red is a route the "
                         "document leaves open, green one it shuts.")


def cf_bridge(y):
    """CF's picture: reported EBITDA stepping down to free cash flow, one cost a bar.

    The bars are `fcf_build`'s own lines. The last bar is red if the year burned cash,
    green if it made some; the steps between are muted, because a cost is not bad news."""
    fb = fcf_build(y)["$M"]
    labels, v, base, cols = [], [], [], []
    run = 0.0
    for name, amt in fb.items():
        amt = float(amt)
        short = (name.replace("Less: ", "").replace("capital expenditure", "capex")
                 .replace("increase in working capital", "working capital")
                 .replace("EBITDA (reported)", "EBITDA").replace("cash interest", "interest"))
        labels.append(short)
        if name == "Free cash flow":
            v.append(amt); base.append(0.0); cols.append("g" if amt >= 0 else "r")
        elif not base:
            v.append(amt); base.append(0.0); cols.append("w"); run = amt
        else:
            v.append(amt); base.append(run); cols.append("m"); run += amt
    return chart(labels, [{"label": "", "kind": "bar", "v": v, "base": base, "c": cols}],
                 title=f"FROM EBITDA TO FREE CASH FLOW \u00b7 {y.label.upper()}", unit="$M",
                 note_text="Each bar is a line of the table below, taken off what is left. "
                           "The last bar is what the year actually produced in cash.")


def cf_runway(s, liq, nearest):
    """CF's second picture: liquidity spent down at the year's burn, against the next
    maturity. Nothing is drawn for a company that is not burning cash."""
    vals = liq["$M / quarters"]
    total, burn = float(vals["Total liquidity"]), -float(vals["Quarterly free cash burn"])
    if burn <= 0:
        return []
    runway = total / burn
    n = int(min(12, max(4, runway + 2)))
    xs = [f"Q{i}" for i in range(n + 1)]
    line = [max(0.0, total - burn * i) for i in range(n + 1)]
    marks = []
    if nearest < 99 and nearest / 3 <= n:
        marks.append({"i": int(round(nearest / 3)), "label": "MATURITY", "c": "r"})
    return [chart(xs, [{"label": "LIQUIDITY", "kind": "line", "v": line,
                        "c": "r" if runway < 4 else ("a" if runway < 8 else "w")}],
                  title=f"THE RUNWAY \u00b7 {runway:,.1f} QUARTERS AT THIS BURN",
                  unit="$M", marks=marks,
                  note_text="Cash plus the undrawn revolver, less a quarter of the year's "
                            "free cash burn each quarter. Red under a year of runway, "
                            "amber under two. The marker is the nearest maturity.")]


def fa_chart(s):
    """FA's picture: reported and management EBITDA side by side, and the margin."""
    ys = s.years
    return chart([y.label for y in ys], [
        {"label": "REPORTED", "kind": "bar", "v": [y.ebitda for y in ys], "c": "w"},
        {"label": "ADJUSTED", "kind": "bar", "v": [y.adjusted_ebitda for y in ys], "c": "m"},
        {"label": "MARGIN", "kind": "line", "axis": 2, "c": "b",
         "v": [round(100 * y.ebitda / y.revenue, 2) if y.revenue else None for y in ys]}],
        title="EBITDA, REPORTED AGAINST MANAGEMENT'S, AND THE MARGIN", unit="$M", unit2="%",
        note_text="White is reported EBITDA, grey management's adjusted figure; the gap "
                  "between each pair is the add-backs. The blue line is the reported "
                  "margin, on its own scale.")


def qtr_chart(qs):
    """QTR's picture: eight quarters of revenue, and the margin across them."""
    return chart([q.label for q in qs], [
        {"label": "REVENUE", "kind": "bar", "v": [q.revenue for q in qs], "c": "m"},
        {"label": "MARGIN", "kind": "line", "axis": 2, "c": "b",
         "v": [round(q.margin * 100, 2) for q in qs]}],
        title="EIGHT QUARTERS \u00b7 REVENUE AND MARGIN", unit="$M", unit2="%",
        note_text="Bars are revenue, oldest on the left; the line is the reported EBITDA "
                  "margin on its own scale. Read a quarter against the same quarter a year "
                  "earlier, four bars back, not against the one beside it.")


def fcst_chart(s, base, down):
    """FCST's picture: net leverage in the base and the downside, against the covenant
    and the nearest maturity. Every point is a row of the tables below it."""
    from analysis.covenants import summary
    xs = [str(y) for y in base["Year"]]
    refs = []
    sch = next((x for x in summary(s) if x.covenant.kind in ("maintenance", "springing")
                and x.covenant.metric == "total_net_leverage" and x.rows), None)
    if sch:
        refs.append({"v": sch.rows[-1].level, "label": f"COVENANT {sch.rows[-1].level:.2f}x",
                     "c": "k"})
    ml = maturity_ladder(s)
    dated = [int(m) for m in ml["Months"] if m > 0]
    marks = []
    if dated and min(dated) <= 12 * len(xs):
        k = max(0, (min(dated) - 1) // 12)
        marks.append({"i": k, "label": "MATURITY", "c": "r"})
    return chart(xs, [
        {"label": "BASE", "kind": "line", "v": list(base["Net leverage"]), "c": "w"},
        {"label": "DOWNSIDE", "kind": "line", "v": list(down["Net leverage"]), "c": "a",
         "dash": True}],
        title="NET LEVERAGE \u00b7 BASE AGAINST DOWNSIDE", unit="x", refs=refs, marks=marks,
        note_text="White is the base case, dashed the downside. The gold line is the "
                  "covenant level as tested today; the marker is the year the nearest "
                  "maturity falls in.")


def _act_drills(g, s):
    """The other way to buy the same research: build the model in Excel instead.

    This screen is where the week gets spent, and until now it listed the hours and said
    nothing at all about the six drills \u2014 so the most distinctive thing in the
    application was invisible at the exact moment the player was deciding what to do. A
    pass unlocks the same key and costs none of the day, because the work was done the
    harder way, in the tool the job uses.
    """
    from drills import ALL
    c = g.career
    done = c.drills.get(s.id, {})
    rows = []
    for i, (key, d) in enumerate(ALL.items(), 1):
        if not d.unlocks or d.why_not(s):
            continue
        have = c.knowledge.has(s.id, d.unlocks)
        passed = bool(done.get(key, {}).get("passed"))
        hours = next((a.hours for a in ACTIONS if a.unlocks == d.unlocks), 0)
        rows.append([
            [f"XL {i}", "k"],
            [d.name[:38], "w" if not passed else "m"],
            [f"{d.minutes}m", "m"],
            [_research_label(d.unlocks)[:22], "m"],
            ["PASSED \u2014 unlocked" if passed else
             ("already done the long way" if have else
              f"worth {hours:g}h of the week"),
             "g" if passed else ("m" if have else "a")]])
    if not rows:
        return []
    return [rule(), head("OR BUILD IT IN EXCEL INSTEAD"),
            table([col("", "l", 6), col("DRILL", "l", 39), col("EST", "r", 6),
                   col("UNLOCKS", "l", 23), col("", "l", 30)], rows),
            note("`XL n` opens the workbook, `XL n SUBMIT` grades it. A pass unlocks the same "
                 "research the hours above would have bought and costs none of the day "
                 "\u2014 you did the work in the tool the job actually uses. Three of the "
                 "six hand over an empty sheet.")]


def _research_label(key):
    return {"screened": "the screening page", "filings": "the filings",
            "capstruct": "the capital structure", "industry": "the industry work",
            "model": "your own forecast", "comps": "the comparables",
            "docs": "the credit agreement"}.get(key, key)


def scr_act(g, s):
    """Every action on this name, in a fixed order, including the ones already done.

    Fixed order matters: if finished work vanished from the list the numbers would shift
    under your fingers between one keypress and the next, and you would buy something you
    did not mean to.
    """
    c = g.career
    offs = {o.action.key: o for o in offers(c, s.id, s.stage)}
    approved = c.ic_approved.get(s.id)
    rows, keys = [], []
    n = 0
    # In practice only the work of the steps reached so far is on the list. The numbers
    # stay fixed, so a line keeps its number when the ones before it appear.
    so_far = guided.work_so_far(c) if getattr(g, "practice", False) else None
    for st in g.stations_in_order():
        for akey in st["actions"]:
            a = BY_KEY[akey]
            if a.stages and s.stage not in a.stages:
                continue
            n += 1
            if so_far is not None and guided.current(c) is not None and not (
                    akey in so_far or (a.unlocks and a.unlocks in so_far)):
                keys.append(None)
                continue
            done = bool(a.unlocks) and not a.repeatable and c.knowledge.has(s.id, a.unlocks)
            o = offs.get(akey)
            if done:
                status, cl, k = "DONE", "m", None
            elif akey == "ic" and approved and all(c.knowledge.has(s.id, x) for x in RESEARCH):
                status, cl, k = f"APPROVED ${approved:,.0f}M", "g", None
            elif o is not None and o.available:
                # The instruction belongs on the row. It used to live only in a grey note
                # at the foot of the screen, where it was the first thing to get cut off.
                status, cl, k = f"READY \u2014 press {n}", "g", akey
            elif o is not None:
                status, cl, k = o.reason, "a", None
            else:
                status, cl, k = "not available", "m", None
            keys.append(k)
            rows.append([[str(n), "k" if k else "m"],
                         [a.label[:36], "w" if k else "m"],
                         [f"{(o.hours if o is not None else a.hours):g}h", "" if k else "m"],
                         [st["name"], "m"], [status, cl]])
    blocks = [table([col("#", "l", 4), col("ACTION", "l", 37), col("HRS", "r", 6),
                     col("WHERE", "l", 13), col("STATUS", "l", 41, wrap=True)], rows)]
    if approved:
        blocks.append(note(f"The committee has approved ${approved:,.1f}M of risk here."))
    blocks.append(note("Press the number of anything marked READY; for 10 and above, press "
                       "both digits (1 then 2 for 12). The hours come out of today whichever "
                       "way you reach the work."))
    if not (getattr(g, "practice", False) and guided.current(c) is not None):
        blocks += _act_drills(g, s)
    return {"title": f"{s.id} ACT \u00b7 WHAT YOU CAN DO", "sub": s.name,
            "blocks": blocks, "act_keys": keys}


def scr_dec(g, s=None):
    """A decision that arrived at you, in full: the ladder, the clock, and both answers.

    Its own screen rather than a block on MSG, because the published step-down is the
    thing that makes a decaying offer a decision instead of a trap, and a ladder does not
    fit in an inbox row.
    """
    from career import decisions as dec
    c = g.career
    waiting = dec.live(c)
    if not waiting:
        done = dec.answered(c)
        blocks = [note("Nothing is waiting on you. Solicitations, tenders and plan votes "
                       "arrive on names you hold paper in, and they park here until you "
                       "answer. Nothing on your desk is decided while you are away.")]
        if done:
            rows = []
            for o, p in done:
                verdict = {"sign": ["SIGNED", "g"], "decline": ["DECLINED", "a"],
                           "lapsed": ["LAPSED", "r"]}.get(p.answer, [p.answer.upper(), "m"])
                rows.append([[o.case_id, "k"], [o.subject[:52], "w"],
                             [f"d{p.answered_world}", "m"], verdict,
                             [f"{p.fee_bp:,.0f}bp" if p.fee_bp else "—", "m"],
                             [f"${p.fee_cash:,.3f}M" if p.fee_cash else "—", "g"]])
            blocks += [rule(), head("ELECTIONS ON THE RECORD"),
                       table([col("NAME", "l", 7), col("SOLICITATION", "l", 53),
                              col("ANSWERED", "l", 10), col("", "l", 10),
                              col("FEE", "r", 8), col("PAID", "r", 11)], rows),
                       note("An election cannot be withdrawn. A lapse is recorded as a "
                            "decline, because that is what failing to tender is.")]
        return {"title": "DEC · DECISIONS", "sub": "nothing waiting", "blocks": blocks}

    o, p = waiting[0]
    left = dec.desk_days_left(c, o, p)
    elapsed = dec.days_elapsed(c, p)
    t = dec.tier_now(c, o, p)
    face = dec.held_face(c, o)
    fee = round(face * t.fee_bp / 10_000.0, 3)
    forgone = round(face * (o.tiers[0].fee_bp - t.fee_bp) / 10_000.0, 3)

    cards = [
        {"label": "Working days left", "value": f"{left}",
         "colour": "r" if left <= 2 else ("a" if left <= 4 else "g"),
         "note": ("Days at your desk, not days on the calendar. Time away spends none of "
                  "them." if left else "The days are gone. The next one you work closes it.")},
        {"label": "Calendar day", "value": f"{elapsed}", "colour": "m",
         "note": f"The fee decays on this clock. Now on {t.label}."},
        {"label": "Fee if you sign now", "value": f"${fee:,.3f}M" if fee else "nothing",
         "colour": "g" if fee else "m",
         "note": f"{t.label} on ${face:,.1f}M held. "
                 f"{t.note[:1].upper() + t.note[1:]}."},
        {"label": "Already forgone", "value": f"${forgone:,.3f}M" if forgone else "nothing",
         "colour": "r" if forgone else "m",
         "note": ("What waiting has cost so far. It never costs you the decision itself."
                  if forgone else "You are still inside the early window.")},
    ]

    lrows, prev = [], 0
    for tier in o.tiers:
        on = tier is t
        lrows.append([[tier.window(prev), "k" if on else "m"],
                      [tier.label, "g" if on else "m"],
                      [f"${round(face * tier.fee_bp / 10_000.0, 3):,.3f}M" if tier.fee_bp
                       else "—", "w" if on else "m"],
                      [tier.note, "w" if on else "m"],
                      [("◀ you are here" if on else ""), "a"]])
        prev = tier.through + 1

    return {"title": f"DEC · {o.case_id} · DECISION", "sub": o.subject, "blocks": [
        readout(cards),
        head("FROM"),
        text([o.sender, ""] + list(o.lede)),
        rule(), head("WHAT THE DOCUMENT REQUIRES"),
        kv([["Consent threshold", o.threshold],
            ["Affected paper", f"{o.tranche_id} — you hold ${face:,.1f}M face"],
            *([["Terms outside the group",
                f"${o.late_ratio * 1000:,.0f} of the new facility per $1,000 of loan, on up to "
                f"${o.cap_face:,.0f}M; the group exchanged at par"]]
              if o.late_ratio is not None else []),
            ["Arrived", f"world day {p.arrived_world}, your desk day {p.arrived_desk}"]], 1),
        rule(), head("THE PUBLISHED STEP-DOWN"),
        table([col("WINDOW", "l", 12), col("FEE", "l", 8), col("ON YOUR FACE", "r", 14),
               col("", "l", 56), col("", "l", 15)], lrows),
        note("The ladder is printed on the offer the day it arrives and does not move. "
             "That is what makes a decaying offer a decision rather than a trap: waiting "
             "has a price you can read before you decide to wait."),
        rule(), head("THE TWO ANSWERS"),
        chips([chip("SIGN", "g", True), chip(o.accept_detail, "w")]),
        chips([chip("DECLINE", "a", True), chip(o.decline_detail, "w")]),
        note("Type SIGN or DECLINE. Neither costs hours — deciding is not research. "
             "Not answering is a decline, taken for you when the working days run out."),
    ] + _table_offer(c, o)}


def _table_offer(c, o) -> list:
    """The third answer, for a holder the market knows: ask for a seat."""
    from career import decisions as dec
    from career import table as tb
    sc = tb.script_for(o.key)
    if sc is None:
        return []
    t = tb.state(dec.get(c, o.key))
    if t.get("closed"):
        return [note(tb._closed_line(sc, t))]
    ok, why = tb.seat(c, o.key)
    if ok:
        return [chips([chip("TABLE", "k", True),
                       chip(f"ask for a seat and negotiate the ratio with {sc.counsel} of "
                            f"{sc.firm}", "w")])]
    return [note(why)]


def scr_table(g, s=None):
    """The negotiation: their offers, your asks and your walk-away line, round by round.

    Everything on it is a document term or your own number. What a dollar of the new
    facility will be worth is the case's resolution and appears only after it, in the
    debrief block at the bottom (`career/table.py` `settle`).
    """
    from career import decisions as dec
    from career import table as tb
    c = g.career
    pick = None
    for o, p in dec.live(c) + dec.answered(c):
        if tb.script_for(o.key) and (tb.state(p) or p.open):
            pick = (o, p)
            break
    if pick is None:
        return {"title": "TABLE · NEGOTIATION", "sub": "no table open", "blocks": [
            note("No negotiation is open. A table opens on a consent solicitation for a "
                 "holder the market knows: when one arrives, DEC shows it and TABLE asks "
                 "for a seat.")]}
    o, p = pick
    sc = tb.script_for(o.key)
    case = g.world.case(o.case_id)
    t = tb.state(p)
    title = f"TABLE · {o.case_id} · NEGOTIATION"
    ok, why = tb.seat(c, o.key)
    if not t:
        if not ok:
            return {"title": title, "sub": case.name, "blocks": [note(why)]}
        return {"title": title, "sub": case.name, "blocks": [
            _table_scene(c, sc, o, p, t, dec.desk_days_left(c, o, p) if p.open else 0,
                         tb.max_rounds(c, sc)),
            text(["Counsel to the group will take your call. You can try for better than the "
                  f"letter's {tb.money(sc.published)}, and they can refuse."]),
            note("Press SIT, or type it, to take the seat. Sitting down costs nothing; each round costs "
                 "an hour and one working day of the solicitation's clock.")]}

    left = dec.desk_days_left(c, o, p) if p.open else 0
    rounds = tb.max_rounds(c, sc)
    w = t.get("walkaway")
    blocks = [_table_scene(c, sc, o, p, t, left, rounds)]

    hist = t.get("history", [])
    if len(hist) >= 2:
        xs = list(range(len(hist)))
        theirs, mine, last_t, last_m = [], [], hist[0][1], hist[0][1]
        for _r, th, me, _n in hist:
            last_t = th if th is not None else last_t
            last_m = me if me is not None else last_m
            theirs.append(round(last_t * 1000, 1))
            mine.append(round(last_m * 1000, 1))
        series = [{"label": "THEM", "s": theirs, "c": "g"}]
        if w is not None:
            series.append({"label": "LINE", "s": [round(w * 1000, 1)] * len(xs), "c": "k"})
        series.append({"label": "YOU", "s": mine, "c": "b"})
        rows = [[[str(r), "k"], [tb.money(th) if th is not None else "\u2014", "g"],
                 [tb.money(me) if me is not None else "\u2014", "b"], [n, "m"]]
                for r, th, me, n in hist]
        blocks += [
            linechart(xs, series, title="THE ROUNDS \u00b7 $ OF NEW FACILITY PER $1,000",
                      unit="", between=w is not None, key=f"table-{o.key}-{len(xs)}",
                      xlabel="ROUND",
                      note_text="Their offer and your ask closing on each other, round by "
                                "round. Green where their offer is above your line, red "
                                "where it is below."),
            fold(f"table-record-{o.key}", "THE RECORD, ROUND BY ROUND", [
            table([col("RND", "l", 4), col("THEY", "l", 18), col("YOU", "l", 18),
                   col("", "l", 40)], rows)], closed=True)]

    if not t["closed"]:
        blocks.append(fold("table-howto", "HOW THE TABLE WORKS", [note(
            "Drag the slider to your ask and press COUNTER, or type COUNTER 860. A card "
            "puts an argument you have earned on the table (PLAY DOCS). ACCEPT takes their "
            "number; WALK declines the solicitation. They meet a fair counter part way, do "
            "not move for an absurd one, and end the talks after the second. Final is a "
            "word; whether they still have room is in how far they moved, and in what "
            "Marsh does with her hands.")]))
    else:
        blocks += [rule(), note(tb._closed_line(sc, t))]
        found = tb.review(c, case, o.key)
        if found:
            blocks += [rule(), head("YOUR LINE AGAINST YOUR OWN NUMBERS"),
                       table([col("", "l", 4), col("", "l", 40), col("", "l", 80, wrap=True)],
                             [[["✓" if f.ok else ("✗" if f.ok is False else "·"),
                                "g" if f.ok else ("r" if f.ok is False else "m")],
                               [f.title, "w"], [f.detail, "m"]] for f in found])]
        after = tb.settle(c, case, o.key)
        if after:
            blocks += [rule(), head("AT RESOLUTION"),
                       table([col("", "l", 4), col("", "l", 40), col("", "l", 80, wrap=True)],
                             [[["✓" if f.ok else "✗", "g" if f.ok else "r"],
                               [f.title, "w"], [f.detail, "m"]] for f in after])]
    return {"title": title, "sub": case.name, "blocks": blocks}



def _table_scene(c, sc, o, p, t, left, rounds):
    """The room, the track and the hand, as one drawn block (`negtable` in index.html).

    Everything in it is a document term, your own number, a clock, or the script's
    negotiating range. The tell is computed from the script's ceiling, which is how far
    counsel will go, not what the paper pays: the resolution is not read here.
    """
    from career import decisions as dec
    from career import table as tb
    hist = t.get("history", [])
    cap = tb.ceiling(sc, t)
    last_note = hist[-1][3] if hist else ""
    tell = (not t.get("closed") and last_note == "they said final"
            and cap - t["offer"] > 0.01)
    cards = []
    for k in sc.cards:
        can, why = tb.card_status(c, sc, t, k)
        st = ("played" if k.key in t.get("cards", []) else
              "gone" if k.gone_after and t.get("turns", 0) >= k.gone_after else
              "ready" if can else "locked")
        cards.append({"key": k.key, "label": k.label, "state": st, "why": why})
    holdout = next((k for k in sc.cards if k.key == "HOLDOUT"), None)
    keller = bool(holdout and "HOLDOUT" not in t.get("cards", [])
                  and t.get("turns", 0) >= holdout.gone_after)
    fee_left, fee_label = None, ""
    if p.open:
        tier = dec.tier_now(c, o, p)
        if tier.fee_bp > 0:
            fee_left = max(0, tier.through - dec.days_elapsed(c, p))
            fee_label = tier.label
    gate = tb._turn_gate(c, sc, t) if t else ""
    mine = next((h[2] for h in reversed(hist) if h[2] is not None), None)
    trail = [h[1] for h in hist if h[1] is not None]
    return {"type": "negtable",
            "key": o.key, "counsel": sc.counsel, "firm": sc.firm,
            "banker": sc.banker.split(",")[0], "holdout": sc.holdout,
            "seated": bool(t), "offer": t.get("offer", sc.published),
            "published": sc.published, "walkaway": t.get("walkaway"),
            "ask": mine, "trail": trail, "final": bool(t.get("final")),
            "closed": t.get("closed", ""), "ratio": t.get("ratio"),
            "turns": t.get("turns", 0), "rounds": rounds,
            "extra_round": rounds > sc.rounds,
            "desk_left": left, "desk_total": o.desk_days,
            "fee_left": fee_left, "fee_label": fee_label,
            "said": list(t.get("said") or (sc.opening if t else [
                f"{sc.counsel} is at the table. {sc.banker.split(',')[0]} is beside her "
                f"and has not looked up. The Ashgrove chair is empty."])),
            "cards": cards,
            "keller": keller, "tell": tell, "gate": gate,
            "lo": 0.70, "hi": 1.00}

def scr_msg(g, s=None):
    c = g.career
    rows = []
    for m in reversed(c.inbox[-40:]):
        rows.append([[("●" if m.unread else " "), "k" if m.unread else "m"],
                     [f"d{m.day}", "m"], [m.sender[:18], "b"],
                     [m.subject[:62], "w" if m.unread else "m"],
                     [("DECIDE" if m.parked else ""), "a"]])
    from career import decisions as dec
    waiting = dec.live(c)
    blocks = []
    if waiting:
        wrows = []
        for o, p in waiting:
            left = dec.desk_days_left(c, o, p)
            t = dec.tier_now(c, o, p)
            wrows.append([[o.case_id, "k"], [o.subject[:50], "w"],
                          [f"{left} working day" + ("s" if left != 1 else ""),
                           "r" if left <= 2 else ("a" if left <= 4 else "g")],
                          [t.label, "g" if t.fee_bp else "m"],
                          ["DEC to read it", "a"]])
        blocks += [head("WAITING ON YOU"),
                   table([col("NAME", "l", 7), col("SOLICITATION", "l", 51),
                          col("TO ANSWER", "l", 16), col("FEE NOW", "l", 9),
                          col("", "l", 16)], wrows),
                   note("The days left are days you work. An absence spends none of them, "
                        "and the offer does not expire — the fee does."),
                   rule()]
    blocks += [
        table([col("", "l", 3), col("DAY", "l", 5), col("FROM", "l", 19),
               col("SUBJECT", "l", 63), col("", "l", 7)], rows),
        note("Anything marked DECIDE is waiting for you and will keep waiting. Nothing on "
             "your desk is decided while you are away."),
    ]
    return {"title": "MSG · MESSAGES", "sub": f"{len(c.unread())} unread, "
            f"{len(c.parked())} waiting on you", "blocks": blocks}


# The function list was one alphabetical run of thirty-odd keys, which told a player
# nothing about which screen to open next. Grouped by what you are actually trying to do,
# it reads as the process it is meant to teach.
HELP_GROUPS = [
    ("FINDING A NAME", ["SCRN", "WEEK", "MACRO", "NEWS", "MSG", "DEC", "TABLE"]),
    ("THE SEVEN STEPS", ["STEPS", "DES", "SU", "QA", "FA", "CF", "CAP", "FCST", "VAL",
                         "DOCS", "MEMO"]),
    ("THE DOCUMENTS", ["FIL", "10K", "10Q3", "10Q2", "10Q1"]),
    ("DIGGING IN", ["QTR", "SEG", "COV", "MAT", "MGMT", "WF", "XL"]),
    ("ACTING", ["ACT", "TRAD", "PORT"]),
    ("HOW YOU ARE DOING", ["PERF", "CAL", "DBRF", "EDU"]),
    ("PRACTICE", ["GUIDE"]),
    ("HOUSEKEEPING", ["HELP", "RESET"]),
]


def scr_help(g, s=None):
    blocks = []
    placed = set()
    practice = getattr(g, "practice", False)
    shown = (lambda k: guided.introduced(g.career, k)) if practice else (lambda k: True)
    for title, keys in HELP_GROUPS:
        rows = [[[k, "k"], [SCREENS[k][1], "w"]] for k in keys if k in SCREENS and shown(k)]
        placed.update(keys)
        if rows:
            blocks += [head(title), table([col("FN", "l", 8), col("", "l", 62)], rows)]
    left = [k for k in sorted(SCREENS) if k not in placed and shown(k)]
    if left:
        blocks += [head("ALSO"),
                   table([col("FN", "l", 8), col("", "l", 62)],
                         [[[k, "k"], [SCREENS[k][1], "w"]] for k in left])]
    return {"title": "HELP · FUNCTIONS", "sub": "type a ticker, a function, or both",
            "blocks": blocks + [
        rule(),
        head("COMMAND LINE"),
        text(["CALL FULCRUM 2    the line where you think value breaks (or NONE)",
              "CALL EBITDA 118   the EBITDA you would defend",
              "CALL EV 900 1150 80   your range, and how sure you are it holds",
              "EX 1                  throw comparable 1 out of the set, or put it back",
              "CALL LME uptier   which structures are live (or NONE)",
              "CALL VIEW long 3  long, short, pair or pass, and conviction, 1 to 5",
              "CALL LONG 2 85    the class you buy and where you think it ends",
              "CALL SHORT 3 20   the class you sell and where you think it ends",
              "ADV 30            run the world forward thirty days",
              "SIGN          on DEC: consent, take the fee, go restricted",
              "DECLINE       on DEC: stay out and stay free to trade",
              "XL 1          open your model at tab 1 in Excel; every save is checked",
              "XL 1 CHECK    have it checked now, nothing recorded",
              "XL 1 SUBMIT   grade the workbook you built (GRADE 1 also works)",
              "CALD          load that name and stay on this screen",
              "CALD CAP      load that name and go to its capital structure",
              "CAP           this function for the name already loaded",
              "SCRN          back to the list of names",
              "PRACTICE      the guided case: Calderon, with the MD coaching each step",
              "PRACTICE EXIT back to your own campaign, untouched",
              "INTRO         the first morning again",
              "B 1 5         on TRAD: buy $5M of line 1",
              "S 1 5         on TRAD: sell or short $5M of line 1",
              "COMMIT        close trading and start the resolution clock",
              "OFF           leave the terminal and stand up from the desk"]),
        rule(), head("KEYS"),
        text(["F1 to F8      the functions on the bar below",
              "1 to 9        on ACT, do that piece of work",
              "arrows, enter on SCRN, pick a name",
              "` or BACK     back a screen, then out  (Escape also works, but it leaves "
              "full screen on a Mac)"]),
        note("Function keys along the bottom do the common ones. The command line is faster "
             "once you know the mnemonics, which is the whole idea of a terminal."),
    ]}


def is_locked(out: dict) -> bool:
    """A gated screen shown to someone who has not done the work. The guided case does
    not count a locked screen as read."""
    return bool(out.get("locked"))


def _locked(fn, s, why):
    return {"title": f"{s.id} {fn}", "sub": s.name, "locked": True, "blocks": [
        head("NOT YOUR WORK YET"), text([why]),
        note("The terminal shows what you have earned the right to see. Everything here is "
             "available; none of it is free."),
    ]}


# ------------------------------------------------------- the seven steps
def scr_steps(g, s):
    c = g.career
    unlocked = {"s1": True, "s2": c.knowledge.has(s.id, "industry"),
                "s3a": c.knowledge.has(s.id, "filings"),
                "s3b": c.knowledge.has(s.id, "filings"),
                "s3c": c.knowledge.has(s.id, "capstruct"),
                "s4": c.knowledge.has(s.id, "model"),
                "s5": c.knowledge.has(s.id, "comps"),
                "s6": c.knowledge.has(s.id, "docs"),
                "s7": c.knowledge.has(s.id, "memo")}
    fn_of = {"s1": "SU", "s2": "QA", "s3a": "FA", "s3b": "CF", "s3c": "CAP",
             "s4": "FCST", "s5": "VAL", "s6": "DOCS", "s7": "MEMO"}
    # The screens built after this index existed, hung off the step each belongs to.
    # Leaving them out made STEPS a map of the application as it was eighteen months ago.
    also = {"s3a": "QTR SEG", "s3b": "QTR", "s3c": "MAT COV WF", "s5": "SEG WF",
            "s6": "COV", "s7": "CAL"}
    rows = []
    for st in STEPS:
        ok = unlocked.get(st.key, False)
        rows.append([[fn_of.get(st.key, ""), "k" if ok else "m"],
                     [f"{st.number}", "m"], [st.title[:42], "w" if ok else "m"],
                     [also.get(st.key, ""), "b" if ok else "m"],
                     ["OPEN" if ok else "locked", "g" if ok else "m"],
                     [st.deliverable[:48], "m"]])
    done = sum(1 for v in unlocked.values() if v)
    return {"title": f"{s.id} STEPS \u00b7 THE SEVEN-STEP PROCESS", "sub":
            f"{done} of 9 open \u00b7 {s.name} \u00b7 Gatto, The Credit Investor's Handbook",
            "blocks": [
        table([col("FN", "l", 6), col("#", "l", 4), col("STEP", "l", 43),
               col("ALSO", "l", 12), col("", "l", 8), col("DELIVERABLE", "l", 49, wrap=True)], rows),
        note("The ALSO column is the screens that go deeper on a step: the quarters and "
             "the segments behind profitability, the maturity ladder and the covenant "
             "schedule behind the capital structure, the waterfall behind valuation, and "
             "your calibration record behind the memo. FIL and the four filings are open "
             "from the start, because they are public documents. MACRO and WEEK sit "
             "outside the process \u2014 one is the market every name is quoted against, "
             "the other is what you can afford to do this week."),
        note("Each step opens when you have done the work it rests on. Type its function, "
             "or do the work on ACT."),
    ]}


# The screen each step of the process is worked on.
STEP_OF = {"SU": "s1", "QA": "s2", "FA": "s3a", "CF": "s3b", "CAP": "s3c", "FCST": "s4",
           "VAL": "s5", "DOCS": "s6", "MEMO": "s7"}


def read_line(st):
    """The Gatto companion for a step: chapter, pages and what they cover, then the
    screens and drills that practise it (`analysis.steps` READING and TRY_THIS)."""
    tail = f"  \u00b7  TRY THIS: {', '.join(st.try_this)}" if st.try_this else ""
    return note(f"READ  Gatto, {st.reading}{tail}")


def _step(key):
    return next(x for x in STEPS if x.key == key)


def _step_head(st):
    return [head(f"STEP {st.number} \u00b7 {st.title.upper()}"),
            text([st.plain]),
            note("Questions this step answers: " + "  \u00b7  ".join(st.questions[:4]))]


def scr_su(g, s):
    st = _step("s1")
    src = [r for r in s.sources_uses if r[1]]
    use = [r for r in s.sources_uses if r[2]]
    rows = []
    for label, a, b in s.sources_uses:
        rows.append([[label[:46], "w"],
                     [f"{a:,.0f}" if a else "", "g" if a else ""],
                     [f"{b:,.0f}" if b else "", "a" if b else ""]])
    tot_s, tot_u = sum(r[1] for r in s.sources_uses), sum(r[2] for r in s.sources_uses)
    rows.append([["TOTAL", "k"], [f"{tot_s:,.0f}", "k"], [f"{tot_u:,.0f}", "k"]])
    return {"title": f"{s.id} SU \u00b7 SOURCES AND USES", "sub": s.name, "blocks":
            _step_head(st) + [
        table([col("ITEM", "l", 47), col("SOURCE $M", "r", 12), col("USE $M", "r", 12)], rows),
        rule(), head("WHO IS SELLING, AND WHY"),
    ] + ([text(_para(s.why_capital, 4))] if g.career.knowledge.has(s.id, "screened")
         else [note("Half an hour of screening buys you this. Who is selling and why is "
                    "the question Step 1 exists to answer, and it is not free \u2014 it is "
                    "the same page that tells you what the paper costs against what its "
                    "seniority recovers.")]) + [
        note(st.deliverable),
    ]}


def scr_qa(g, s):
    st = _step("s2")
    if not g.career.knowledge.has(s.id, "industry"):
        return _locked("QA", s, "Work the industry first \u2014 2 hours at Research. Gatto's "
                                "eight business risks are a judgement, and you have not "
                                "looked at the industry yet.")
    return {"title": f"{s.id} QA \u00b7 QUALITATIVE ANALYSIS", "sub": s.name, "blocks":
            _step_head(st) + [
        head("THE EIGHT BUSINESS RISKS"),
        bars([[k, v, "r" if v >= 4 else ("a" if v == 3 else "g")]
              for k, v in s.risk_flags.items()]),
        note("Five is severe. Two or more fives in the same credit is usually the whole "
             "story, and no amount of structure fixes it."),
        rule(), head("INDUSTRY"), text(_para(s.industry, 4)),
        head("THE BUSINESS"), text(_para(s.business, 4)),
        head("MANAGEMENT"), text(_para(s.management, 4)),
        note(st.deliverable),
    ]}


def scr_cf(g, s):
    from situations.reporting import working_capital
    st = _step("s3b")
    if not g.career.knowledge.has(s.id, "filings"):
        return _locked("CF", s, "Read the filings first \u2014 2.5 hours at your desk.")
    y = s.years[-1]
    liq = liquidity_table(s)
    ml = maturity_ladder(s)
    nearest = min((r["Months"] for _, r in ml.iterrows()), default=99)
    return {"title": f"{s.id} CF \u00b7 CASH FLOW AND LIQUIDITY", "sub": s.name, "blocks":
            _step_head(st) + [
        cf_bridge(y),
        head(f"FREE CASH FLOW  {y.label.upper()}"),
        table([col("", "l", 30), col("$M", "r", 12)], _df_rows(fcf_build(y), fmt=",.0f")),
        rule(), *cf_runway(s, liq, nearest), head("LIQUIDITY"),
        table([col("", "l", 30), col("", "r", 12)], _df_rows(liq, fmt=",.1f")),
        rule(), head("CASH CONVERSION  DAYS"),
        table([col("", "l", 26), col("DSO", "r", 8), col("DIO", "r", 8),
               col("DPO", "r", 8), col("CYCLE", "r", 9)],
              [[[w.label[:25], "w"], [f"{w.dso:.0f}", ""], [f"{w.dio:.0f}", ""],
                [f"{w.dpo:.0f}", ""],
                [f"{w.dso + w.dio - w.dpo:.0f}",
                 "r" if (w.dso + w.dio - w.dpo) > 90 else ""]]
               for w in working_capital(s)]),
        note("Quarter by quarter rather than one year, because a cash conversion cycle "
             "that is lengthening is a company financing itself off its suppliers, and "
             "a single annual figure cannot show that."),
        rule(), head("NEAREST MATURITY"),
        kv([["MONTHS AWAY", [f"{nearest:.0f}", "r" if nearest < 18 else ""]]], cols=1),
        note(st.deliverable),
    ]}


def scr_fcst(g, s):
    st = _step("s4")
    if not g.career.knowledge.has(s.id, "model"):
        return _locked("FCST", s, "Build the model first \u2014 3 hours at your desk. A "
                                  "forecast you did not build is management's forecast.")
    # Your forecast starts from your EBITDA, as Gatto's ch. 10 model carries forward the
    # adjusted income of ch. 7; with no call it starts from management's, and says so.
    from career.judgement import Calls
    yours = Calls.from_dict(g.career.calls.get(s.id)).ebitda
    base = forecast(s, ForecastAssumptions(years=3, revenue_growth=-0.01, margin_change=0.0),
                    ebitda=yours)
    down = forecast(s, ForecastAssumptions(years=3, revenue_growth=-0.07, margin_change=-0.02),
                    ebitda=yours)
    mgmt_e = s.ltm.adjusted_ebitda
    source = (note(f"Starts from the EBITDA you called, {yours:,.0f}, against management's "
                   f"{mgmt_e:,.0f}.") if yours is not None else
              note(f"Starts from management's adjusted EBITDA, {mgmt_e:,.0f}, because you "
                   f"have not called your own. CALL EBITDA, and this forecast is yours."))
    def f(df):
        cols = ["Year", "Revenue", "EBITDA", "Free cash flow", "Cash", "Net leverage", "Coverage"]
        rows = []
        for _, r in df.iterrows():
            rows.append([[str(r["Year"]), "k"], _num(r["Revenue"], ",.0f"),
                         _num(r["EBITDA"], ",.0f"), _num(r["Free cash flow"], ",.0f"),
                         _num(r["Cash"], ",.0f"),
                         [f'{r["Net leverage"]:.1f}x', "r" if r["Net leverage"] > 7 else "a"],
                         [f'{r["Coverage"]:.2f}x', "r" if r["Coverage"] < 1.2 else "g"]])
        return table([col("YR", "l", 5), col("REVENUE", "r", 11), col("EBITDA", "r", 10),
                      col("FCF", "r", 10), col("CASH", "r", 10),
                      col("NET LEV", "r", 9), col("COVER", "r", 8)], rows)
    return {"title": f"{s.id} FCST \u00b7 FORECAST", "sub": s.name, "blocks":
            _step_head(st) + [
        fcst_chart(s, base, down), source,
        head("BASE CASE"), f(base),
        rule(), head("DOWNSIDE  revenue -7%, margin -200bp"), f(down),
        note("The downside is the case that matters. It is the one you have to survive, "
             "and the one that decides where value breaks."),
        note(st.deliverable),
    ]}


def scr_val(g, s):
    """Step 5, run on the number you would defend rather than the one management prints.

    The flaw this fixes was quiet and bad. `football_field` defaults to
    `s.ltm.adjusted_ebitda` — management's figure, add-backs and all — and the screen
    never passed anything else. So a player spent `FA` and the `fin` drill learning to
    strip out costs that have recurred for three years, arrived at a defensible number,
    and then opened `VAL` to find the entire valuation rebuilt on the number they had
    just rejected. On Calderon that is a range topping out at 1,329 instead of 1,011:
    the game undoing its own lesson, 318 points of it.

    `SEG` had this right all along — it runs the sum of the parts on management's EBITDA
    and on an honest one and shows the gap. This screen now does the same.

    The comp set is the other half. The set a case hands you always contains at least one
    name that does not belong in it, and until now there was no way to say so.
    """
    st = _step("s5")
    c = g.career
    if not c.knowledge.has(s.id, "comps"):
        return _locked("VAL", s, "Pull comparables first \u2014 2 hours at Research.")
    from career.judgement import Calls
    calls = Calls.from_dict(c.calls.get(s.id))
    dropped = set(c.excluded.get(s.id, []))
    from situations.reporting import with_components
    comps = with_components(s)
    book = c.book
    mgmt_e = s.ltm.adjusted_ebitda
    yours = calls.ebitda

    ff = football_field(s, mgmt_e, book, dropped)
    implied = market_implied_ev(s, book)
    lo, hi = float(ff["Low $M"].min()), float(ff["High $M"].max())

    def field_rows(frame):
        return [[[str(r["Method"])[:34], "w"], _num(r["Low $M"], ",.0f"),
                 _num(r["High $M"], ",.0f"), [str(r["Basis"])[:34], "m"]]
                for _, r in frame.iterrows()]

    # Answer, then the step in a fold, then three tabs. Everything the one scroll carried
    # is still here; tests/test_density.py holds it to the old screen string for string.
    field = [
        head("FOOTBALL FIELD \u00b7 ON MANAGEMENT'S EBITDA  $M"),
        note(f"{mgmt_e:,.0f} adjusted, as the company presents it. This is the field the "
             f"market is looking at."),
        table([col("METHOD", "l", 35), col("LOW", "r", 10), col("HIGH", "r", 10),
               col("BASIS", "l", 35)], field_rows(ff)),
    ]
    called = bool(yours and abs(yours - mgmt_e) > 0.5)
    if called:
        ff2 = football_field(s, yours, book, dropped)
        lo2, hi2 = float(ff2["Low $M"].min()), float(ff2["High $M"].max())
        field += [
            head("THE SAME FIELD \u00b7 ON THE EBITDA YOU CALLED  $M"),
            table([col("METHOD", "l", 35), col("LOW", "r", 10), col("HIGH", "r", 10),
                   col("BASIS", "l", 35)], field_rows(ff2)),
            readout([
                card("YOU CALLED", f"{yours:,.0f}", "k",
                     f"against management's {mgmt_e:,.0f}"),
                card("TOP OF THE RANGE", f"{hi2:,.0f}",
                     "r" if hi2 < hi else "g", f"{hi2 - hi:+,.0f} against theirs"),
                card("MARKET IMPLIED", f"{implied:,.0f}", "a",
                     "below your range" if implied < lo2 else
                     ("above it" if implied > hi2 else "inside it")),
                card("WHAT IT IS WORTH", f"{(hi2 - lo2):,.0f} wide", "m",
                     "every point of this moves the fulcrum"),
            ], "YOUR FIELD AGAINST THEIRS"),
            note("These are the same multiples on a different denominator. The gap is "
                 "entirely the add-backs you refused to take, which is the point: a "
                 "valuation is only as good as the earnings underneath it, and Step 3(a) "
                 "is where that was decided."),
        ]
        lo, hi = lo2, hi2
    elif not yours:
        field.append(note("You have not called an EBITDA yet. Until you do, this field "
                          "is management's number with management's add-backs in it \u2014 "
                          "`CALL EBITDA 123` and the field is rebuilt on yours."))

    pos = "below" if implied < lo else ("above" if implied > hi else "inside")
    field += [
        head("WHAT THE MARKET IS PAYING"),
        kv([["MARKET-IMPLIED EV", [f"{implied:,.0f}", "a"]],
            ["RANGE LOW", [f"{lo:,.0f}", ""]], ["RANGE HIGH", [f"{hi:,.0f}", ""]],
            ["MARKET SITS", [pos.upper() + " THE RANGE",
                             "g" if pos == "below" else ("r" if pos == "above" else "")]]],
           cols=2),
    ]
    comp_rows = [[[str(i), "k"],
                  [cp.name[:35], "m" if cp.name in dropped else "w"],
                  [f"{cp.market_cap:,.0f}" if cp.has_components else "\u2014", "m"],
                  [f"{cp.net_debt:,.0f}" if cp.has_components else "\u2014",
                   "b" if cp.net_debt < 0 else "m"],
                  [f"{cp.ebitda:,.0f}" if cp.has_components else "\u2014", "m"],
                  [f"{cp.ev:,.0f}" if cp.has_components else "\u2014", "w"],
                  [f"{cp.ev_ebitda:.1f}x" if cp.ev_ebitda > 0 else "n.m.",
                   "m" if cp.name in dropped or not cp.has_components else "a"],
                  [f"{cp.margin * 100:.0f}%" if cp.has_components else "\u2014", "m"],
                  [f"{cp.leverage:.1f}x" if cp.has_components else "\u2014",
                   "r" if cp.leverage > 4.5 else "m"],
                  ["EXCLUDED" if cp.name in dropped else
                   ("precedent" if is_precedent(cp) else "trading"),
                   "r" if cp.name in dropped else "m"]]
                 for i, cp in enumerate(comps, 1)]
    comparables = [
        head("COMPARABLES  \u00b7  EX n TO THROW ONE OUT"),
        table([col("#", "r", 3), col("COMPARABLE", "l", 36), col("MKT CAP", "r", 10),
               col("NET DEBT", "r", 10), col("EBITDA", "r", 9), col("EV", "r", 10),
               col("EV/EBITDA", "r", 10), col("MARGIN", "r", 8), col("LEV", "r", 7),
               col("", "l", 9)], comp_rows),
        table([col("#", "r", 3), col("WHAT TO MAKE OF IT", "l", 96)],
              [[[str(i), "k"], [cp.note[:95], "m"]] for i, cp in enumerate(comps, 1)]),
    ]
    method = [
        note("Enterprise value is market capitalisation plus net debt, and one name in "
             "this set has net cash \u2014 so its EV is *below* its market cap. Getting "
             "that sign the wrong way round inflates the richest comp in the set and "
             "drags the top of the field up with it, which is the usual way a first "
             "comps table goes wrong."),
    ]
    if dropped:
        comparables.append(note(f"{len(dropped)} comp(s) out of the set. The field above is "
                                f"drawn without them. `EX n` again puts one back."))
    else:
        method.append(note("A comp set is a judgement, not a list. Read the notes, decide "
                           "which of these is actually comparable to this business at "
                           "this size with this margin, and throw out the ones that are "
                           "not \u2014 the range narrows and the fulcrum moves with it."))
    assets = [
        head("ASSET VALUES  $M"),
        table([col("ASSET", "l", 44), col("LOW", "r", 10), col("HIGH", "r", 10)],
              [[[a[0][:43], "w"], _num(a[1], ",.0f"), _num(a[2], ",.0f")]
               for a in s.asset_values]),
    ]
    kept = sum(1 for cp in comps if cp.name not in dropped)
    answer = readout([
        card("MARKET IMPLIES", f"{implied:,.0f}", "a", "enterprise value at today's prices"),
        card("YOUR FIELD", f"{lo:,.0f} \u2013 {hi:,.0f}", "k",
             "on the EBITDA you called" if called else
             "on management's EBITDA until you call yours"),
        card("MARKET SITS", f"{pos} the range",
             "g" if pos == "below" else ("r" if pos == "above" else "m"),
             "cheap against your field" if pos == "below" else
             ("rich against your field" if pos == "above" else "inside your field")),
        card("COMPS IN THE SET", f"{kept} of {len(comps)}", "m",
             f"{len(comps) - kept} thrown out \u00b7 EX n" if dropped else
             "none thrown out yet \u00b7 EX n"),
    ])
    blocks = [
        answer,
        fold("VAL-why", "WHY THIS STEP MATTERS",
             _step_head(st) + [note(st.deliverable)] + method),
        tabs("VAL", [("Football field", field), ("Comparables", comparables),
                     ("Asset values", assets)]),
    ]
    return {"title": f"{s.id} VAL \u00b7 CORPORATE VALUATION", "sub": s.name,
            "blocks": blocks}


def lme_block(g, s):
    """What each available transaction does to the waterfall, before and after.

    At the player's own midpoint if they have called a range, because it is their stack
    being cut; otherwise at what the market implies. Public inputs only — see
    `analysis/lme_view.py` — so it shows what the document lets a majority do, never
    what this sponsor did.
    """
    from analysis.lme_view import not_drawn, scenarios
    from career.judgement import Calls
    calls = Calls.from_dict(g.career.calls.get(s.id))
    if calls.ev_mid is not None:
        ev, basis = calls.ev_mid, "your midpoint"
    else:
        ev, basis = market_implied_ev(s, g.career.book), "what the market implies"
    sc = scenarios(s, ev)
    if not sc:
        return []

    def bands(bs):
        return [{"name": b.name, "amount": round(b.amount, 1), "pct": b.pct, "tag": b.tag}
                for b in bs]

    return [{"type": "lmeview", "ev": round(ev), "basis": basis,
             "scenarios": [{"key": x.key, "name": x.name, "before": bands(x.before),
                            "after": bands(x.after), "outside": round(x.outside, 1),
                            "assumption": x.assumption, "caption": x.caption,
                            "deltas": [[n, b, a] for n, b, a in x.deltas]} for x in sc],
             "not_drawn": not_drawn(s)}]


def _lme_short(name: str) -> str:
    n = name.lower()
    return ("Uptier" if "uptier" in n else "Drop-down" if "drop-down" in n else
            "Double dip" if "double dip" in n else "Exchange" if "exchange" in n else name)


def _docs_answer(g, s, structures, score, verdict):
    """The four things DOCS is for, before any of the detail.

    Every figure is already on the screen below, so nothing here is new information:
    how many structures the document permits, which of them nobody votes on, how weak the
    document is, and the worst hit the picture shows any claim taking.
    """
    avail = [x for x in structures if x.available]
    no_vote = [_lme_short(x.name) for x in avail if not x.needs_vote]
    cards = [
        card("CAN A MAJORITY HURT YOU",
             f"Yes \u00b7 {len(avail)} of {len(structures)}" if avail else "No",
             "r" if avail else "g",
             "structures this document permits" if avail else
             "nothing here can be done to you by a vote"),
        card("NEEDS NO VOTE", ", ".join(no_vote) if no_vote else "nothing",
             "r" if no_vote else "g",
             "a blocking position cannot stop these" if no_vote else
             "every route needs a vote, so a blocking position is a defence"),
        card("DOCUMENT", f"{score}/100", "r" if score >= 60 else ("a" if score >= 30 else "g"),
             verdict),
    ]
    from analysis.lme_view import scenarios
    from career.judgement import Calls
    calls = Calls.from_dict(g.career.calls.get(s.id))
    ev = calls.ev_mid if calls.ev_mid is not None else market_implied_ev(s, g.career.book)
    worst = None
    for sc in scenarios(s, ev):
        for name, before, after in sc.deltas:
            if worst is None or before - after > worst[1] - worst[2]:
                worst = (name, before, after, sc.name)
    if worst and worst[1] - worst[2] > 0.5:
        cards.append(card("WORST HIT ON THE STACK", f"{worst[1]:.0f}% \u2192 {worst[2]:.0f}%",
                          "a", f"{_short(worst[0], 30)}, {_lme_short(worst[3]).lower()}"))
    return readout(cards)


def scr_docs(g, s):
    st = _step("s6")
    if not g.career.knowledge.has(s.id, "docs"):
        return _locked("DOCS", s, "Read the credit agreement first \u2014 3.5 hours in the "
                                  "document room, or 1.5 on the phone to counsel if your "
                                  "standing is high enough.")
    # Answer first, then tabs. The screen had grown to twenty-six blocks in one scroll and
    # re-taught itself in full on every visit; everything is still here, moved rather than
    # cut, and tests/test_density.py checks that against the document itself.
    d = s.docs
    score, verdict = vulnerability_score(d)
    structures = available_structures(d)
    lme = lme_block(g, s)
    rows = [[[x.name[:44], "w" if x.available else "m"],
             ["AVAILABLE" if x.available else "BLOCKED", "r" if x.available else "g"],
             [f"{x.vote_threshold:.0%}" if x.needs_vote else "none", "m"],
             [(x.why or "")[:85], "m"]] for x in structures]
    can_be_done = [
        table([col("STRUCTURE", "l", 45), col("", "l", 11), col("VOTE", "l", 8),
               col("WHY", "l", 86)], rows),
    ] + ([head("WHAT IT DOES TO THE WATERFALL")] + lme if lme else []) + [
        note(exposure_note(s)),
    ]
    document = [
        group_structure(s),
        kv([["MAINTENANCE COVENANT", [d.maintenance_covenant or "None \u2014 covenant-lite",
                                      "r" if not d.maintenance_covenant else "g"]],
            ["HEADROOM", [f"{d.covenant_headroom:.0%}" if d.covenant_headroom is not None
                          else "\u2014", ""]],
            ["REPURCHASE LANGUAGE", [d.repurchase_language.replace("_", " "), "a"]],
            ["SUBORDINATION SACRED", ["yes" if d.subordination_sacred else "no",
                                      "g" if d.subordination_sacred else "r"]],
            ["REQUIRED LENDERS", [f"{d.required_lenders:.1%}", ""]],
            ["TRAPDOOR", ["yes" if d.trapdoor else "no", "r" if d.trapdoor else "g"]],
            ["UNRESTRICTED BASKET", [f"{d.unrestricted_basket:,.0f}", ""]],
            ["INCREMENTAL CAPACITY", [f"{d.incremental_capacity:,.0f}", ""]],
            ["INTERCOMPANY CAPPED", ["yes" if d.intercompany_debt_capped else "no",
                                     "g" if d.intercompany_debt_capped else "r"]],
            ["FORUM", [d.forum, "b"]],
            ["VULNERABILITY", [f"{score}/100 \u2014 {verdict}",
                               "r" if score >= 60 else ("a" if score >= 30 else "g")]]], cols=2),
        head("BLOCKERS YOU HAVE"),
        # This heading once sat over an empty block on a document with no blockers,
        # which reads as a rendering fault rather than the worst news on the screen.
        text(["\u00b7 " + b for b in d.blockers]) if d.blockers else
        note("None. Nothing in this document protects you."),
        head("READ"), text(d.notes),
    ]
    litigation = [
        table([col("STRUCTURE", "l", 45), col("RISK", "l", 8), col("READ", "l", 88)],
              [[[x.name[:44], "w"], [x.litigation_risk, "r" if x.litigation_risk == "high"
                                     else ("a" if x.litigation_risk == "medium" else "g")],
                [(x.litigation_note or "")[:87], "m"]]
               for x in structures if x.available]
              or [[["\u2014", "m"], ["", ""], ["Nothing is available under this document.", "m"]]]),
    ]
    wording = [
        head("THE REPURCHASE EXCEPTION, VERBATIM"),
        text(['"' + d.repurchase_quote + '"']),
        head("SACRED RIGHTS, VERBATIM"),
        text(['"' + d.sacred_rights_quote + '"']),
    ]
    return {"title": f"{s.id} DOCS \u00b7 STRUCTURING AND DOCUMENTATION", "sub": s.name,
            "blocks": [
        _docs_answer(g, s, structures, score, verdict),
        fold("DOCS-why", "WHY THIS STEP MATTERS", _step_head(st) + [note(st.deliverable)]),
        tabs("DOCS", [("What can be done", can_be_done), ("The document", document),
                      ("Litigation", litigation), ("The exact wording", wording)]),
    ]}


def _short(name: str, n: int = 18) -> str:
    """A tranche name that fits on a card without wrapping onto a second line."""
    name = str(name)
    if len(name) <= n:
        return name
    # Drop the coupon, which is the least useful part when space is short.
    trimmed = name.split("% ", 1)[-1] if "% " in name else name
    return trimmed if len(trimmed) <= n else trimmed[:n - 1] + "\u2026"


def _memo_readout(g, s, calls):
    """What his own inputs imply, recomputed on every keystroke he commits.

    The committee pass already knew all of this; it just waited until the memo was
    finished and he had stopped thinking to say it. Saying it while he writes is the
    whole change: a fulcrum that disagrees with his own midpoint is worth knowing
    before he writes the thesis that rests on it, not after.

    Nothing here is an answer. Every figure is a consequence of something he typed.
    """
    from career.judgement import _fulcrum_at, _tranche_name, width_allowed
    c = g.career
    y = s.years[-1]
    net_debt = s.total_debt - y.cash
    market = market_implied_ev(s, g.career.book)
    done = sum(1 for k in RESEARCH if c.knowledge.has(s.id, k))
    cards = []

    # Leverage on the EBITDA he chose, against the one management prints.
    if calls.ebitda:
        lev = net_debt / calls.ebitda
        mgmt = net_debt / y.adjusted_ebitda if y.adjusted_ebitda else 0
        cards.append(card("LEVERAGE, YOURS", f"{lev:.2f}x",
                          "r" if lev >= 6 else ("a" if lev >= 4.5 else "g"),
                          f"management prints {mgmt:.2f}x on their own number"))
    else:
        cards.append(card("LEVERAGE, YOURS", "\u2014", "m",
                          "call an EBITDA and this is what it does to the debt"))

    # The fulcrum his own midpoint produces, which is the check that catches most memos.
    if calls.ev_mid:
        implied = _fulcrum_at(s, calls.ev_mid)
        shown = _tranche_name(s, implied)
        agrees = calls.fulcrum is not None and calls.fulcrum == implied
        cards.append(card("YOUR VALUE BREAKS AT", _short(shown),
                          "g" if agrees else ("r" if calls.fulcrum else "b"),
                          "and that is what you called" if agrees else
                          (f"you called {_short(_tranche_name(s, calls.fulcrum), 28)}"
                           if calls.fulcrum else "no fulcrum called yet")))
    else:
        cards.append(card("YOUR VALUE BREAKS AT", "\u2014", "m",
                          "call a range and the waterfall runs at your midpoint"))

    # Where he sits against the market, which is the trade stated in one line.
    if calls.ev_mid:
        gap = calls.ev_mid / market - 1 if market else 0
        cards.append(card("AGAINST THE MARKET", f"{gap:+.0%}",
                          "g" if abs(gap) >= 0.15 else "m",
                          f"market implies {market:,.0f}; "
                          + ("there is no trade in agreeing" if abs(gap) < 0.15
                             else "that gap is the position")))

    # The band he is claiming, priced against the confidence he claimed it at.
    if calls.ev_low and calls.ev_high:
        w = calls.ev_high / max(calls.ev_low, 1)
        allowed = width_allowed(calls.ev_conf)
        cards.append(card("BAND AT " + f"{calls.ev_conf}%", f"{w:.2f}x",
                          "g" if w <= allowed else "r",
                          f"{allowed:.2f}x is what {calls.ev_conf}% earns; "
                          "CAL charges you for the width either way"))

    cards.append(card("CONVICTION CEILING", f"{2 + done // 2}/5",
                      "a" if calls.conviction and calls.conviction > 2 + done // 2 else "m",
                      f"{done} of six pieces of work done"))
    return readout(cards, "WHAT YOU HAVE SAID SO FAR IMPLIES")


def scr_memo(g, s):
    """The five calls, and what a committee can see before the answer is known."""
    from career.judgement import Calls, CONFIDENCES, LME_KEYS, _tranche_name, review
    st = _step("s7")
    c = g.career
    calls = Calls.from_dict(c.calls.get(s.id))
    done = [k for k in RESEARCH if c.knowledge.has(s.id, k)]

    def shown(v, fmt="{}"):
        return fmt.format(v) if v is not None else "\u2014"

    fulc = ("nothing breaks" if calls.fulcrum == "NONE" else
            next((t.name for t in s.tranches if t.id == calls.fulcrum), None))
    # The memo shows the call and what your own model says beside it, so a call taken from
    # the tab and one typed over it are both visible (own_model; the committee reads both).
    from career import own_model
    mine = own_model.figures(c, s)

    def model_says(*keys, fmt="{:,.0f}"):
        if not all(k in mine for k in keys):
            return ""
        return "  · your model: " + "–".join(fmt.format(mine[k]) for k in keys)

    rows = [
        [["FULCRUM", "k"], [fulc or "\u2014", "w" if fulc else "m"],
         ["CALL FULCRUM <line|NONE>", "m"]],
        [["EBITDA", "k"], [shown(calls.ebitda, "{:,.0f}") + model_says("ebitda"),
                           "w" if calls.ebitda else "m"],
         ["CALL EBITDA (your tab) or CALL EBITDA 118" if "ebitda" in mine
          else "CALL EBITDA 118", "m"]],
        [["VALUE", "k"],
         [(f"{calls.ev_low:,.0f}\u2013{calls.ev_high:,.0f} at {calls.ev_conf}%"
           if calls.ev_low else "\u2014") + model_says("ev_low", "ev_high"),
          "w" if calls.ev_low else "m"],
         ["CALL EV 80 (your tab) or CALL EV 900 1150 80" if "ev_low" in mine
          else "CALL EV 900 1150 80", "m"]],
        [["LME", "k"], [", ".join(calls.lme) if calls.lme else
                        ("none available" if c.knowledge.has(s.id, "docs") and
                         s.id in c.calls else "\u2014"),
                        "w" if calls.lme else "m"],
         [f"CALL LME {' '.join(LME_KEYS[:2])} \u2026 | NONE", "m"]],
        [["VIEW", "k"], [f"{calls.direction} \u00b7 conviction {calls.conviction}/5"
                         if calls.direction else "\u2014",
                         "w" if calls.direction else "m"], ["CALL VIEW long|short|pair 3", "m"]],
    ]
    # The trade, as a pitch writes it: each leg's entry is the mark when it was called,
    # beside the mark now and the target (Gatto ch. 13, Relative Value Analysis).
    for side in ("long", "short"):
        tid = getattr(calls, f"{side}_leg")
        if tid is None:
            said, tone = "\u2014", "m"
        else:
            e, x = getattr(calls, f"{side}_entry"), getattr(calls, f"{side}_target")
            said = (f"{_tranche_name(s, tid)} \u00b7 in {e:.1f} \u00b7 now "
                    f"{_pxmid(g, s, tid):.1f} \u00b7 target {x:.1f}") if e is not None else \
                f"{_tranche_name(s, tid)} \u00b7 target {x:.1f}"
            tone = "w"
        rows.append([[side.upper(), "k"], [said, tone],
                     [f"CALL {side.upper()} <line> <target> | NONE", "m"]])
    missing = calls.missing()
    blocks = _step_head(st) + [
        head("YOUR CALLS"),
        chips([chip(label, "g" if ok else "m", ok) for label, ok in (
            ("fulcrum", "fulcrum" not in missing),
            ("ebitda", "ebitda" not in missing),
            ("value", "ev" not in missing),
            # The documents chip is not about whether he typed a CALL LME. Saying
            # nothing is available is a real call, but only from someone who opened the
            # agreement, so what lights it is the reading.
            ("documents", c.knowledge.has(s.id, "docs")),
            ("view", "view" not in missing),
            ("trade", bool(calls.legs()) and "trade" not in missing),
            ("conviction", "conviction" not in missing))]),
        table([col("", "l", 10), col("WHAT YOU SAID", "l", 46, wrap=True),
               col("HOW TO SET IT", "l", 40, wrap=True)], rows),
        _memo_readout(g, s, calls),
    ]
    # The committee pass runs from the first call, not the last. An incomplete memo
    # still has things in it that argue with each other, and the point of saying so now
    # is that he can still change his mind cheaply.
    from career import own_model
    findings, quality = review(s, calls, c.knowledge.has, own_model.figures(c, s))
    scored = [f for f in findings if f.ok is not None]
    blocks += [
        rule(),
        head("WHAT A COMMITTEE CAN SEE  \u2014  " +
             (f"{quality:.0%} coherent on {len(scored)} of {len(findings)} checks"
              if scored else "nothing to check yet")),
        # Cells do not wrap, and fixed widths of 136 characters ran past the screen. The
        # table keeps the verdict and a short detail; an objection is written out below.
        table([col("", "l", 6), col("CHECK", "l", 44), col("", "l")],
              [[["OK" if f.ok else ("\u2014" if f.ok is None else "NO"),
                 "g" if f.ok else ("m" if f.ok is None else "r")],
                [f.label, "w" if f.ok is not False else "a"],
                ["see below" if f.ok is False else f.detail[:44], "m"]]
               for f in findings]),
    ]
    why = [f"{f.label}: {f.detail}." for f in findings if f.ok is False]
    if why:
        blocks.append(text(why))
    if missing:
        blocks.append(note("Still to call: " + ", ".join(missing) + ". The committee will "
                           "not price a view you have not written down \u2014 but the "
                           "checks above run on what is there, so you can see a memo "
                           "arguing with itself before you finish it."))
    else:
        blocks.append(note("None of this knows the answer. It is only whether your memo "
                           "argues with itself \u2014 which is all a committee can judge "
                           "before the outcome. You can be perfectly coherent and wrong, "
                           "and that is the ordinary condition of the job."))
    if s.id in c.verdicts:
        v = c.verdicts[s.id]
        blocks += [rule(), head(f"AND YOU WERE {v['score']}% RIGHT"),
                   note("The marking is on DBRF, and the range is on CAL.")]
    approved = c.ic_approved.get(s.id)
    if approved:
        blocks.append(note(f"Approved: ${approved:,.1f}M of risk."))
    return {"title": f"{s.id} MEMO \u00b7 INVESTMENT RECOMMENDATION", "sub": s.name,
            "blocks": blocks}


# ------------------------------------------------------------ the book
def scr_trad(g, s):
    c = g.career
    b = c.book
    approved = c.ic_approved.get(s.id)
    rows, ids = [], []
    for i, tr in enumerate(s.tranches, 1):
        pos = b.positions.get((s.id, tr.id))
        face = pos.face if pos else 0.0
        ids.append(tr.id)
        _b, _a = _px(g, s, tr.id)
        rows.append([[str(i), "k"], [tr.name[:30], "w"],
                     [f"{_b:.2f}", "g"], [f"{_a:.2f}", "r"],
                     [f"{tr.amount:,.0f}", "m"],
                     ["yes" if tr.borrowable else "no", "" if tr.borrowable else "m"],
                     [f"{face:+,.1f}" if face else "\u2014", "g" if face > 0 else
                      ("r" if face < 0 else "m")],
                     [f"{pos.avg_price:.2f}" if pos and face else "", "m"]])
    i = len(s.tranches) + 1
    eq = b.positions.get((s.id, "EQUITY"))
    ids.append("EQUITY")
    _eb, _ea = _px(g, s, "EQUITY")
    rows.append([[str(i), "k"], ["Equity", "w"], [f"{_eb:.2f}", "g"],
                 [f"{_ea:.2f}", "r"], [f"{s.equity.shares:,.0f} sh", "m"], ["yes", ""],
                 [f"{eq.face:+,.1f}" if eq and eq.face else "\u2014", "m"], [""]])

    state = []
    if s.id in b.closed:
        state.append(note("This case is resolved. Type DBRF for the debrief."))
    elif b.committed.get(s.id):
        day = c.commitments.get(s.id)
        state.append(note(f"Committed. Trading is closed. It resolves around day {day}."))
    elif approved:
        used = b.case_exposure(s.id)
        state.append(note(f"Approved ${approved:,.1f}M \u00b7 using ${used:,.1f}M."))
    else:
        state.append(note("The committee has not approved a size in this name. Write a memo "
                          "and take it to them (ACT) before you put risk on."))
    return {"title": f"{s.id} TRAD \u00b7 ORDER TICKET", "sub": s.name, "blocks": [
        table([col("#", "l", 4), col("INSTRUMENT", "l", 31), col("BID", "r", 8),
               col("ASK", "r", 8), col("OUTSTANDING", "r", 13), col("BORROW", "l", 8),
               col("POSITION $M", "r", 13), col("AVG", "r", 7)], rows),
    ] + _tape_chart(g, s) + state + [
        note("B 1 5  buys $5M of line 1.   S 1 5  sells or shorts it.   "
             "COMMIT closes trading and starts the clock."),
        note(f"Limits: gross {GROSS_LIMIT:.0%} of NAV, short {SHORT_LIMIT:.0%}, "
             f"any one name {SINGLE_NAME_LIMIT:.0%}. Size moves the price against you."),
    ], "trade_ids": ids}


def _tape_chart(g, s):
    """Six months of marks on the paper you hold, or the first three lines if none.

    Public: the mid `Book.quote` showed each week. Your average entry is the level line,
    so above it is money made and below it money lost on the price alone.
    """
    b, today = g.career.book, g.career.clock.world_day
    held = [tid for (cid, tid), p in b.positions.items() if cid == s.id and p.face]
    ids = held[:3] or [t.id for t in s.tranches][:3]
    if not ids:
        return []
    colours = ["k", "w", "b"]
    series, days = [], None
    for i, tid in enumerate(ids):
        h = mark_history(s, tid, today, g.world.seed)
        days = [d for d, _ in h]
        name = "Equity" if tid == "EQUITY" else s.tranche(tid).name
        series.append({"label": name[:22], "s": [m for _, m in h], "c": colours[i]})
    if len(days) < 2:
        return []
    ref = None
    if held:
        p = b.positions[(s.id, held[0])]
        ref = {"v": p.avg_price, "label": f"YOUR AVG {p.avg_price:.2f}", "c": "a"}
    return [linechart(days, series, title="THE TAPE \u00b7 SIX MONTHS OF MARKS",
                      unit="" if "EQUITY" in ids else "pts",
                      ref=ref, key=f"trad-{s.id}-{today}",
                      note_text="The mid each week, marked to the credit cycle on MACRO. "
                                "The last point is today's price.")]


def scr_port(g, s=None):
    c = g.career
    b = c.book
    nav = b.nav()
    rows = []
    for (cid, tid), pos in sorted(b.positions.items()):
        if pos.face == 0:
            continue
        sit = g.world.case(cid)
        name = "Equity" if tid == "EQUITY" else sit.tranche(tid).name
        bid, ask = b.quote(sit, tid)
        mid = (bid + ask) / 2
        mv = pos.face * mid / (1 if tid == "EQUITY" else 100)
        pl = pos.face * (mid - pos.avg_price) / (1 if tid == "EQUITY" else 100)
        rows.append([[cid, "k"], [name[:28], "w"],
                     [f"{pos.face:+,.1f}", "g" if pos.face > 0 else "r"],
                     [f"{pos.avg_price:.2f}", "m"], [f"{mid:.2f}", ""],
                     [f"{mv:,.1f}", ""], [f"{pl:+,.1f}", "g" if pl >= 0 else "r"]])
    closed = []
    for cid, rec in b.closed.items():
        irr, moic = _irr_moic(rec)
        closed.append([[cid, "k"], [rec["path_label"][:34], "m"],
                       [f'{rec["pnl"]:+,.1f}', "g" if rec["pnl"] >= 0 else "r"],
                       [f'{rec.get("carry", 0.0):+,.1f}', "m"], irr, moic,
                       ["yes" if rec.get("joined") else "no", "m"]])
    blocks = [
        kv([["NAV", [f"${nav:,.1f}M", "g" if nav >= START_NAV else "r"]],
            ["SINCE START", [f"{(nav/START_NAV - 1):+.2%}", "g" if nav >= START_NAV else "r"]],
            ["CASH", [f"${b.cash:,.1f}M", ""]],
            ["GROSS", [f"{b.gross()/max(nav,1):.0%} of NAV",
                       "a" if b.gross()/max(nav,1) > GROSS_LIMIT*0.8 else ""]],
            ["SHORT", [f"{b.short_exposure()/max(nav,1):.0%} of NAV", ""]],
            ["OPEN NAMES", [str(len(b.open_cases())), ""]]], cols=3),
    ] + [x for x in (port_nav_chart(b, c.clock.world_day, g.world.seed),
                     port_size_chart(g, b)) if x] + [
        rule(), head("POSITIONS"),
    ]
    blocks.append(table([col("TKR", "l", 6), col("INSTRUMENT", "l", 29), col("FACE $M", "r", 10),
                         col("AVG", "r", 7), col("MARK", "r", 7), col("MKT VAL", "r", 10),
                         col("P&L", "r", 9)], rows)
                  if rows else note("No positions. Open one from TRAD on a name the "
                                    "committee has approved."))
    if closed:
        blocks += [rule(), head("CLOSED"),
                   table([col("TKR", "l", 6), col("RESOLUTION", "l", 35),
                          col("P&L $M", "r", 9), col("CARRY", "r", 8), col("IRR", "r", 11),
                          col("MOIC", "r", 7), col("GROUP", "l", 6)], closed),
                   note(_IRR_NOTE)]
        if any(r.get("days") is not None and not annualised(r.get("days"))
               for r in b.closed.values()):
            blocks.append(note(_SHORT_HOLD_NOTE))
    return {"title": "PORT \u00b7 THE BOOK", "sub": f"started at ${START_NAV:,.0f}M",
            "blocks": blocks}


def port_nav_chart(b, today, seed):
    """PORT's first picture: NAV on the dated book against the same cash in the index.

    Both lines are `analysis.paths.book_path`, on top of the starting NAV: yours is every
    dated trade's P&L at the mark, the index's is the same money put into the benchmark
    (`analysis.benchmark`) on the same days. Nothing is recomputed here."""
    p = book_path(b, today, seed)
    if not p or len(p["days"]) < 2:
        return None
    days = p["days"]
    n = len(days)
    step = max(1, n // 5)
    # A label every fifth of the way and on the last day, never two touching at the end.
    xs = [f"day {d}" if (i == n - 1 or (i % step == 0 and n - 1 - i >= step / 2)) else ""
          for i, d in enumerate(days)]
    you = [round(START_NAV + v, 2) for v in p["you"]]
    idx = [round(START_NAV + v, 2) for v in p["index"]]
    left = p.get("left_out", 0)
    return chart(xs, [
        {"label": "YOUR NAV", "kind": "line", "v": you, "c": "k", "quiet": True},
        {"label": "SAME CASH IN THE INDEX", "kind": "line", "v": idx, "c": "m",
         "dash": True, "quiet": True},
    ], unit="$M", fit=True, refs=[{"v": START_NAV, "label": "START", "c": "m"}],
        title="NAV AGAINST THE BENCHMARK",
        note_text=("The solid line is the starting NAV plus every dated trade's P&L at the "
                   "mark; the dashed one puts the same money into the CCC index on the "
                   "same days. Above the dashed line is what the analysis earned, not the "
                   "cycle." + (f" {left} case{'s' if left != 1 else ''} traded before "
                               "positions were dated, so not drawn." if left else "")))


def port_size_chart(g, b):
    """PORT's second picture: each open position's market value at the mark, shorts below
    the line, green where it is making money and red where it is losing."""
    xs, vs, cs = [], [], []
    for (cid, tid), pos in sorted(b.positions.items()):
        if pos.face == 0:
            continue
        sit = g.world.case(cid)
        bid, ask = b.quote(sit, tid)
        mid = (bid + ask) / 2
        per = 1 if tid == "EQUITY" else 100
        xs.append(f"{cid} {'EQ' if tid == 'EQUITY' else tid.split('_')[-1]}")
        vs.append(round(pos.face * mid / per, 2))
        cs.append("g" if pos.face * (mid - pos.avg_price) >= 0 else "r")
    if not xs:
        return None
    return chart(xs, [{"label": "MARKET VALUE", "kind": "bar", "v": vs, "c": cs}],
                 unit="$M", title="POSITIONS BY SIZE \u00b7 AT THE MARK",
                 note_text="Each bar is a position's market value at the mark; a short "
                           "hangs below the line. Green is making money, red is losing.")


_IRR_NOTE = ("P&L includes carry: coupons earned on longs, less coupons and borrow paid "
             "on shorts. IRR is the rate that sets the NPV of your dated cash flows to "
             "zero; MOIC is cash received over cash invested (Gatto, ch. 3). The same "
             "dollars made faster are a higher IRR, which is what waiting costs.")


_INDEX_NOTE = ("The index is a CCC credit index built from the market on MACRO: it earns "
               "the CCC all-in yield as carry and moves with the credit cycle the way every "
               "mark in the book does. \"Same dates\" puts your money into it when you put "
               "it into the trade and takes it out when you did (PME+). PME is your money "
               "out over your money in, each grown at the index to the last date "
               "(Kaplan and Schoar): above 1.00 beat it. A rally lifts every long; this is "
               "what was left after the rally (Gatto, ch. 3, p. 120).")


_BOOK_INDEX_NOTE = ("Every dated trade in the book pooled, with what is still open valued at "
                    "the mark today. The rate is on the money you put to work, not on NAV: "
                    "cash left idle earns nothing here and costs nothing against the index.")


def _index_blocks(res, title="AGAINST THE INDEX", extra=None, explain=True):
    """Your IRR, the index over the same dates, and the gap, or nothing without dated flows.
    `explain` False where the screen has already spelt out HPR above."""
    if not res:
        return []
    if res.get("annualised", True) or res.get("hpr") is None:
        mine, idx, gap, label = res["irr"], res["index_irr"], res["gap"], "YOUR IRR"
        short = []
    else:
        mine, idx, gap = res["hpr"], res["index_hpr"], res["hpr_gap"]
        label = f"YOUR HPR, {res['days']} DAYS"
        short = [note(_SHORT_HOLD_NOTE)] if explain else []
    return [rule(), head(title),
            kv([[label, [f"{mine:+.1%}", "g" if mine >= 0 else "r"]],
                ["INDEX, SAME DATES", [f"{idx:+.1%}", "m"]],
                ["DIFFERENCE", [f"{gap * 100:+.1f}pts", "g" if gap >= 0 else "r"]],
                ["PME", [f"{res['pme']:.2f}", "g" if res["pme"] >= 1 else "r"]]], cols=4),
            note(_INDEX_NOTE)] + short + ([note(extra)] if extra else [])


_SHORT_HOLD_NOTE = ("HPR = holding-period return: the gain over the days held, not "
                    f"annualised. Any hold under {SHORT_HOLD_DAYS} days shows it in place of "
                    "an IRR, because the GIPS standards do not annualise a period under a "
                    "year, and a few weeks compounded over twelve months says nothing true.")


def _duel_blocks(p, title, key, marks=None, note_text=""):
    """You against the same money in the index, drawn, with what the race looked like."""
    from analysis.paths import duel
    if not p or len(p["days"]) < 2:
        return []
    d = duel(p)
    ahead = d["ahead"]
    lead = ("never changed hands" if not d["lead_changes"] else
            f"changed hands {d['lead_changes']} time{'s' if d['lead_changes'] != 1 else ''}")
    return [
        linechart(p["days"], [{"label": "YOU", "s": p["you"], "c": "k"},
                              {"label": "INDEX", "s": p["index"], "c": "m"}],
                  title=title, unit="$M", marks=marks, between=True, key=key,
                  ref={"v": 0.0, "label": "", "c": "m"}),
        readout([
            card("AHEAD" if ahead >= 0 else "BEHIND", f"${abs(ahead):,.1f}M",
                 "g" if ahead >= 0 else "r", "of the index, same cash, same days"),
            card("THE LEAD", str(d["lead_changes"]), "w", lead),
            card("WORST MOMENT", f"{d['worst'][1]:+,.1f}M", "r" if d["worst"][1] < 0 else "m",
                 f"day {d['worst'][0]}: what you had to sit through"),
            card("WIDEST LEAD", f"{d['widest'][1]:+,.1f}M",
                 "g" if d["widest"][1] > 0 else "m", f"day {d['widest'][0]}"),
        ]),
    ] + ([note(note_text)] if note_text else [])


def _trail_marks(b, case_id):
    """Each dated trade as a dot on your line: B for adding, S for reducing or shorting."""
    out, last = [], {}
    for day, tid, face, _avg in b.trail.get(case_id, []):
        prev = last.get(tid, 0.0)
        out.append({"d": int(day), "label": "B" if face > prev else "S", "c": "b"})
        last[tid] = face
    return out


def _book_duel(b, today, seed):
    p = book_path(b, today, seed)
    if not p:
        return []
    left = p.get("left_out", 0)
    return _duel_blocks(p, "THE BOOK AGAINST THE INDEX, DAY BY DAY", "perf-book",
                        note_text=(f"{left} case{'s' if left != 1 else ''} traded before "
                                   "positions were dated, so not drawn." if left else ""))


def _irr_moic(rec):
    """IRR and MOIC as table cells. A case traded before carry existed has no dated
    history and says so rather than printing a rate solved from half its flows. A hold
    under SHORT_HOLD_DAYS shows its holding-period return, marked HP, not an annual rate."""
    irr, moic = rec.get("irr"), rec.get("moic")
    if rec.get("days") is not None and not annualised(rec.get("days")):
        hpr = rec.get("hpr")
        if hpr is None and moic is not None:
            hpr = moic - 1.0                     # a record closed before `hpr` was kept
        irr_cell = ([f"{hpr:+.1%} HPR", "g" if hpr >= 0 else "r"] if hpr is not None
                    else ["\u2014", "m"])
    else:
        irr_cell = [f"{irr:+.1%}" if irr is not None else "\u2014",
                    ("g" if irr >= 0 else "r") if irr is not None else "m"]
    return (irr_cell,
            [f"{moic:.2f}x" if moic is not None else "\u2014",
             ("g" if moic >= 1 else "r") if moic is not None else "m"])


def scr_dbrf(g, s):
    b = g.career.book
    rec = b.closed.get(s.id)
    if not rec:
        return _locked("DBRF", s, "This case has not resolved. Commit a recommendation on "
                                  "TRAD and it will resolve on its own clock.")
    h = s.hidden
    legs = [[[l["tranche"][:30], "w"], [f'{l["face"]:+,.1f}', ""],
             [f'{l["entry"]:.2f}', "m"], [f'{l["final"]:.2f}', "a"],
             [f'{l["pnl"]:+,.1f}', "g" if l["pnl"] >= 0 else "r"]] for l in rec["legs"]]
    fulc = next((t.name for t in s.tranches if t.id == h.fulcrum_id), h.fulcrum_id) \
        or "none: every claim was paid"
    irr, moic = _irr_moic(rec)
    return {"title": f"{s.id} DBRF \u00b7 {rec['path_label'].upper()}", "sub": s.name,
            "blocks": [
        kv([["RESULT", [f'{rec["pnl"]:+,.1f}M', "g" if rec["pnl"] >= 0 else "r"]],
            ["EV AT RESOLUTION", [f"{h.ev_at_resolution:,.0f}", ""]],
            ["ADMIN COSTS", [f"{h.admin_costs:,.0f}", "r" if h.admin_costs else "m"]],
            ["FULCRUM", [fulc, "k"]],
            ["WEEKS", [str(h.weeks_to_resolution), ""]],
            ["IN THE GROUP", ["yes" if rec.get("joined") else "no", ""]],
            ["CARRY", [f'{rec.get("carry", 0.0):+,.1f}M', "m"]],
            ["DAYS HELD", [str(rec["days"]) if rec.get("days") is not None else "\u2014", ""]],
            ["IRR" if annualised(rec.get("days")) else f"HPR, {rec.get('days')} DAYS", irr],
            ["MOIC", moic]], cols=3),
        note(_IRR_NOTE),
    ] + ([note(_SHORT_HOLD_NOTE)] if rec.get("days") is not None
         and not annualised(rec.get("days")) else []) + [
        dbrf_stack(g, s),
    ] + _index_blocks(case_compare(b, s.id, g.world.seed), explain=False) + _duel_blocks(
        case_path(b, s.id, g.world.seed, g.career.clock.world_day),
        "YOUR P&L AGAINST THE SAME MONEY IN THE INDEX, DAY BY DAY", f"dbrf-{s.id}",
        _trail_marks(b, s.id),
        "Your line is the case's P&L at each day's mark; on the last day the paper is "
        "replaced by what the resolution paid. The grey line put the same cash in and took "
        "it out on the same days, in the index.") + [
        rule(), head("YOUR LEGS"),
        table([col("INSTRUMENT", "l", 31), col("FACE $M", "r", 10), col("ENTRY", "r", 8),
               col("FINAL", "r", 8), col("P&L $M", "r", 9)], legs) if legs
        else note("You held nothing. The case resolved without you in it."),
        *_tape_marked(g, s),
        rule(), head("WHAT HAPPENED"), text(_para(h.narrative, 5)),
        head("THE LESSON"), text(_para(h.lesson, 3)),
    ] + _verdict_blocks(g, s) + [
    ] + ([rule(), head("THE PLAN OF REORGANISATION"), _plan_flow(h)]
         if h.plan_flows else [])}


def dbrf_stack(g, s):
    """DBRF's picture: your calls drawn on the stack against what happened.

    Only after resolution, so the hidden record is fair game. Each claim is as tall as
    its face, with the price the resolution paid on it; the line is the value the
    waterfall was run at; your valuation range is the band, green if the value landed
    inside it and red if not; the fulcrum is tagged, and your call beside it, green if
    they are the same claim and red if not.
    """
    from career.judgement import Calls
    h = s.hidden
    calls = Calls.from_dict(g.career.calls.get(s.id))
    by_name = {t.name: t for t in s.tranches}
    claims = []
    for _, r in capital_structure(s).iterrows():
        name = str(r["Tranche"])
        t = by_name.get(name)
        if name.startswith("Less"):
            continue
        tid = t.id if t else None          # a drawn revolver is owed but does not trade
        tags = []
        if tid and tid == h.fulcrum_id:
            tags.append({"t": "FULCRUM", "c": "k"})
        if tid and calls.fulcrum == tid:
            tags.append({"t": "YOUR CALL", "c": "g" if tid == h.fulcrum_id else "r"})
        px = h.final_prices.get(tid) if tid else None
        claims.append({"name": name, "face": round(float(r["Amount $M"]), 1),
                       "rank": int(t.rank) if t else 1,
                       "mark": None if px is None else round(float(px), 2), "tags": tags})
    band = None
    if calls.ev_low is not None and calls.ev_high is not None:
        inside = calls.ev_low <= h.ev_at_resolution <= calls.ev_high
        band = {"lo": float(calls.ev_low), "hi": float(calls.ev_high),
                "c": "g" if inside else "r",
                "label": f"YOUR RANGE {calls.ev_low:,.0f}–{calls.ev_high:,.0f}"}
    bits = []
    if not h.fulcrum_id:
        bits.append("Nothing broke: every claim was paid, so no block is the fulcrum.")
    if calls.fulcrum == "NONE":
        bits.append("You called nothing breaking, so no claim carries your tag.")
    elif calls.fulcrum is None:
        bits.append("You never called the fulcrum.")
    if band is None:
        bits.append("You never called a valuation range.")
    bits.append("Each block is as tall as what was owed and carries what the resolution "
                "paid. Admin costs and any DIP come off the value first, so the line sits "
                "a little above where the money actually ran out.")
    return stack(claims, ev={"v": round(float(h.ev_at_resolution), 1),
                             "label": f"VALUE AT RESOLUTION ${h.ev_at_resolution:,.0f}M"},
                 band=band, title="YOUR CALLS ON THE STACK · AGAINST THE OUTCOME",
                 note_text=" ".join(bits))


def _tape_marked(g, s):
    """After resolution: which items on the tape had nothing behind them. Only items
    already out (`World.news_out`), like every other place the tape is shown."""
    lone = [n for n in g.world.news_out(s, g.career.clock.world_day) if not n.signal]
    if not lone:
        return []
    return [rule(), head("THE TAPE, MARKED \u00b7 SINGLE-SOURCE CLAIMS"),
            table([col("DAY", "l", 6), col("SOURCE", "l", 17),
                   col("HEADLINE", "l", 75, wrap=True)],
                  [[[f"d{n.day}", "m"], [n.source[:16], "b"], [n.headline[:74], "a"]]
                   for n in lone]),
            note("These came from one source with nothing behind them: noise on the tape, "
                 "not information. A call that leaned on one leaned on a rumour.")]


def _plan_flow(h):
    """What each claim was on the left, what it turned into on the right."""
    olds, news = [], []
    for a, b, v in h.plan_flows:
        if a not in olds:
            olds.append(a)
        if b not in news:
            news.append(b)
    nodes = ([{"label": a, "side": 0,
               "value": sum(v for x, _b, v in h.plan_flows if x == a)} for a in olds]
             + [{"label": b, "side": 1,
                 "value": sum(v for _a, x, v in h.plan_flows if x == b)} for b in news])
    links = [{"from": olds.index(a), "to": len(olds) + news.index(b), "value": v}
             for a, b, v in h.plan_flows]
    return flow(nodes, links,
                "Cancelled claims are drawn going nowhere. A recovery percentage hides "
                "this: what you get back matters as much as how much.")


def _verdict_blocks(g, s):
    """How your calls actually came out, now that the answer is known."""
    v = g.career.verdicts.get(s.id)
    if not v:
        return [note("You committed without writing a memo, so there is nothing to mark. "
                     "The calls on MEMO are what turn a trade into a judgement you can "
                     "learn from.")]
    rows = [[["RIGHT" if f["ok"] else ("\u2014" if f["ok"] is None else "WRONG"),
              "g" if f["ok"] else ("m" if f["ok"] is None else "r")],
             [f["label"], "w"], [f["detail"][:92], "m"]] for f in v["findings"]]
    return [rule(), head(f"YOUR CALLS, MARKED  \u2014  {v['score']}%"),
            table([col("", "l", 8), col("CALL", "l", 26), col("", "l", 94)], rows),
            note("Coherent and wrong is the ordinary outcome and worth separating from "
                 "incoherent and lucky. PERF keeps the two apart across every case.")]


def scr_wf(g, s):
    if not g.career.knowledge.has(s.id, "capstruct"):
        return _locked("WF", s, "Map the capital structure first \u2014 1.5 hours at your desk.")
    from analysis.metrics import breakeven_ev, market_implied_ev, recovery_at
    implied = market_implied_ev(s, g.career.book)
    be = []
    for tr in s.tranches:
        try:
            v = breakeven_ev(s, tr.id)
            be.append([[tr.name[:30], "w"], [f"{v:,.0f}", "a"],
                       [f"{v/max(implied,1)-1:+.0%}", "g" if v < implied else "r"]])
        except Exception:
            pass
    wf = recovery_at(s, implied)
    wf = wf[wf["claim"] != "Equity"]
    rows = [[[str(r["claim"])[:30], "w"], _num(r["amount"], ",.0f"),
             _num(r["paid"], ",.0f"),
             [f'{r["recovery_pct"]:.0f}%', "g" if r["recovery_pct"] > 99 else
              ("r" if r["fulcrum"] else "a")],
             ["FULCRUM" if r["fulcrum"] else "", "r"]] for _, r in wf.iterrows()]
    return {"title": f"{s.id} WF \u00b7 WHERE VALUE BREAKS", "sub": s.name, "blocks": [
        head("THE STACK, AND THE VALUE LINE"),
        fulcrum_ladder(g, s),
        rule(), head(f"AT THE MARKET-IMPLIED EV OF ${implied:,.0f}M"),
        table([col("CLAIM", "l", 31), col("CLAIM $M", "r", 10), col("GETS $M", "r", 10),
               col("RECOVERY", "r", 10), col("", "l", 9)], rows),
        rule(), head("BREAKEVEN ENTERPRISE VALUE  the EV at which each tranche is made whole"),
        table([col("TRANCHE", "l", 31), col("NEEDS EV $M", "r", 13),
               col("VS MARKET", "r", 11)], be),
        note("The fulcrum is the most senior security not made whole. It takes the equity "
             "of the reorganised company, and it moves when value moves \u2014 which is "
             "what the slider is for."),
    ]}


def scr_perf(g, s=None):
    c = g.career
    b = c.book
    nav = b.nav()
    rows = []
    for cid, rec in b.closed.items():
        sit = g.world.case(cid)
        truth = next((t.name for t in sit.tranches if t.id == sit.hidden.fulcrum_id),
                     sit.hidden.fulcrum_id)
        rows.append([[cid, "k"], [sit.name[:26], "w"], [rec["path_label"][:34], "m"],
                     [f'{rec["pnl"]:+,.1f}', "g" if rec["pnl"] >= 0 else "r"],
                     [truth[:26], "a"]])
    wins = sum(1 for r in b.closed.values() if r["pnl"] > 0)
    n = len(b.closed)
    ch = c.character
    return {"title": "PERF \u00b7 YOUR RECORD", "sub": c.character.name, "blocks": [
        kv([["RANK", [ch.rank, "k"]], ["XP", [f"{ch.xp:,}", ""]],
            ["RISK BUDGET", [f"${ch.capital:,.0f}M", "g"]],
            ["NAV", [f"${nav:,.1f}M", "g" if nav >= START_NAV else "r"]],
            ["RETURN", [f"{(nav/START_NAV-1):+.2%}", "g" if nav >= START_NAV else "r"]],
            ["CASES CLOSED", [f"{n}", ""]],
            ["RIGHT", [f"{wins}/{n}" if n else "\u2014", ""]],
            ["NAMES COVERED", [str(len(c.covered)), ""]],
            ["DAY", [str(c.clock.world_day), ""]]], cols=3),
        rule(), head("REPUTATION"),
        bars([["Standing", ch.standing, "k"], ["Street", ch.street, "g"],
              ["Credibility", ch.credibility, "a"]], mx=100),
        note("None of these makes an analysis right. They decide what you can reach: the "
             "group, counsel's time, and the size the committee will approve."),
    ] + _index_blocks(book_compare(b, c.clock.world_day, g.world.seed),
                      "THE BOOK AGAINST THE INDEX, SINCE YOUR FIRST TRADE",
                      _BOOK_INDEX_NOTE) + _book_duel(b, c.clock.world_day, g.world.seed) + [
        rule(), head("JUDGEMENT, ACROSS EVERY CASE YOU HAVE CLOSED"),
    ] + _judgement_record(g) + [
        rule(), head("CLOSED CASES, WITH THE ANSWER"),
        table([col("TKR", "l", 6), col("NAME", "l", 27), col("RESOLUTION", "l", 35),
               col("P&L $M", "r", 10), col("THE FULCRUM WAS", "l", 27)], rows)
        if rows else note("Nothing closed yet. Commit a recommendation and the answer key "
                          "for that case opens here."),
    ]}


def _judgement_record(g):
    """The one number that says whether you are getting better at this."""
    v = g.career.verdicts
    if not v:
        return [note("Nothing marked yet. Make the calls on MEMO before you commit, and "
                     "they are marked when the case resolves.")]
    tally = {}
    for rec in v.values():
        for f in rec["findings"]:
            if f["ok"] is None:
                continue
            hit, n = tally.get(f["key"], (0, 0))
            tally[f["key"]] = (hit + (1 if f["ok"] else 0), n + 1)
    labels = {"fulcrum": "Called the fulcrum", "ebitda": "EBITDA was defensible",
              "ev": "Value range held", "lme": "Read the documents right",
              "dir": "The view made money"}
    avg = round(sum(r["score"] for r in v.values()) / len(v))
    return [
        bars([[labels.get(k, k), round(100 * hit / n), "g" if hit / n >= 0.6 else
               ("a" if hit / n >= 0.35 else "r")] for k, (hit, n) in tally.items()], mx=100),
        kv([["CASES MARKED", [str(len(v)), ""]],
            ["AVERAGE", [f"{avg}%", "g" if avg >= 60 else ("a" if avg >= 40 else "r")]]],
           cols=2),
        note("Fulcrum is the one to watch. Everything else in a distressed thesis follows "
             "from where value breaks."),
    ] + _calibration_strip(g)


def _calibration_strip(g):
    """The headline from CAL, on the screen he actually opens.

    Calibration only works if he sees it often. A record that lives one keystroke away
    on its own screen is a record he looks at twice.
    """
    from career.calibration import curve
    cu = curve(g.career, g.world)
    if not cu.n:
        return []
    word, colour = cu.verdict()
    return [
        readout([
            card("RANGES THAT HELD", f"{cu.hit_rate:.0f}%", "w", f"across {cu.n}"),
            card("YOU SAID", f"{cu.said:.0f}%", "m", "mean confidence claimed"),
            card("OVERCONFIDENCE", f"{cu.overconfidence:+.0f}", colour, word),
            card("INTERVAL SCORE", str(cu.interval_score),
                 "g" if cu.interval_score >= 60 else
                 ("a" if cu.interval_score >= 35 else "r"), "CAL for the whole record"),
        ], "CALIBRATION"),
    ]


def scr_cal(g, s=None):
    """Whether your ranges mean what you say they mean.

    The one screen that measures a habit rather than a case. Everything else here marks
    a name: was the fulcrum right, did the range hold, did the view make money. This
    marks the thing underneath all of them, which is whether the confidence attached to
    a number is worth anything. It only fills up as cases resolve, and that is correct —
    calibration is not a thing you can be told, only a thing you accumulate.
    """
    from career.calibration import BAD_SCORE, GOOD_SCORE, curve
    from career.judgement import CONFIDENCES

    cu = curve(g.career, g.world)
    word, colour = cu.verdict()

    if not cu.n:
        return {"title": "CAL \u00b7 CALIBRATION", "sub": g.career.character.name, "blocks": [
            head("NOTHING TO SCORE YET"),
            note("Every valuation range you file carries a stated confidence \u2014 "
                 "CALL EV 900 1150 80 says you are eighty per cent sure the answer lands "
                 "between them. When the case resolves, the range either held or it did "
                 "not, and this screen keeps the tally."),
            rule(), head("WHAT IT WILL MEASURE"),
            readout([
                card("HIT RATE", "\u2014", "m",
                     "how often your ranges actually contained the answer"),
                card("WHAT YOU SAID", "\u2014", "m",
                     "the mean confidence you claimed across them"),
                card("OVERCONFIDENCE", "\u2014", "m",
                     "said less hit. Positive means you oversell, which is the common way"),
                card("INTERVAL SCORE", "\u2014", "m",
                     "charges you for the width, so a range wide enough to always hit "
                     "scores badly"),
            ]),
            note("Being right six times in ten is useful. Knowing in advance which six is "
                 "the job, and it is the only part of this that compounds across every "
                 "name you will ever look at."),
        ]}

    pts = [{"conf": b.conf, "rate": round(b.rate, 1), "n": b.n} for b in cu.buckets()]
    blocks = [
        readout([
            card("HIT RATE", f"{cu.hit_rate:.0f}%", "w",
                 f"{sum(1 for e in cu.estimates if e.hit)} of {cu.n} ranges held"),
            card("WHAT YOU SAID", f"{cu.said:.0f}%", "m", "mean confidence claimed"),
            card("OVERCONFIDENCE", f"{cu.overconfidence:+.0f}", colour, word),
            card("INTERVAL SCORE", f"{cu.interval_score}", 
                 "g" if cu.interval_score >= 60 else
                 ("a" if cu.interval_score >= 35 else "r"),
                 "tight and right is the only way up"),
        ], "THE RECORD"),
        rule(), head("WHAT YOU SAID AGAINST WHAT HELD"),
        calcurve(pts, "The diagonal is honesty: a point on it means your eighty per cent "
                      "is eighty per cent. Above it you are too cautious, below it you "
                      "oversell. The circle is how many estimates sit behind the point, "
                      "and three is an anecdote."),
    ]

    buckets = cu.buckets()
    if buckets:
        blocks += [
            head("BY STATED CONFIDENCE"),
            table([col("YOU SAID", "r", 10), col("HELD", "r", 8), col("OF", "r", 6),
                   col("RATE", "r", 8), col("GAP", "r", 8), col("", "l", 30)],
                  [[[f"{b.conf}%", "k"], [str(b.hits), "w"], [str(b.n), "m"],
                    [f"{b.rate:.0f}%", "w"],
                    [f"{b.gap:+.0f}", "r" if b.gap > 8 else
                     ("a" if b.gap < -8 else "g")],
                    ["oversold" if b.gap > 8 else
                     ("too cautious" if b.gap < -8 else "honest"), "m"]]
                   for b in buckets]),
        ]

    blocks += [
        rule(), head("EVERY RANGE, NEWEST FIRST"),
        table([col("TKR", "l", 6), col("NAME", "l", 24), col("YOU SAID", "r", 18),
               col("CONF", "r", 6), col("IT CAME IN AT", "r", 14), col("", "l", 8),
               col("WIDTH", "r", 8), col("MARK", "r", 6)],
              [[[e.case_id, "k"], [e.name[:23], "w"],
                [f"{e.low:,.0f}\u2013{e.high:,.0f}", ""], [f"{e.conf}%", "m"],
                [f"{e.outcome:,.0f}", "w"],
                ["HELD" if e.hit else "MISSED", "g" if e.hit else "r"],
                [f"{e.width_ratio:.2f}x", "m"],
                [str(e.mark), "g" if e.mark >= 60 else ("a" if e.mark >= 35 else "r")]]
               for e in cu.estimates]),
        note(f"The mark is Winkler's interval score (1972), scaled by the outcome: the "
             f"width of the range plus a penalty for missing that grows as the confidence "
             f"you claimed rises. Below {GOOD_SCORE:g} scores full marks, above "
             f"{BAD_SCORE:g} scores none. It is the standard scoring rule for an "
             f"interval, which is why it is used here rather than something invented for "
             f"the occasion \u2014 and it is the term that stops a range of zero to "
             f"infinity from looking like good forecasting."),
    ]
    return {"title": "CAL \u00b7 CALIBRATION", "sub": g.career.character.name,
            "blocks": blocks}


def scr_macro(g, s=None):
    """The weather over every name on the screen.

    Credit is a spread business and until this existed the game had no spread to measure
    against: fifty-four names each priced in isolation, with no curve under them and no
    cohort beside them. This is the ladder. None of it is about any one company, which is
    the point \u2014 it is the thing every company is quoted against.
    """
    from situations.macro import DISTRESSED, RATINGS, path, rating_of
    c = g.career
    m = g.world.macro(c)
    word, says, colour = m.weather
    hist = path(g.world.seed).history(c.clock.week_index, 52)

    cards = [
        card("THE CREDIT MARKET", word, colour, m.tag),
        card("POLICY RATE", f"{m.policy * 100:.2f}%", "w", "overnight, set by the central bank"),
        card("10-YEAR", f"{m.yield_at(10) * 100:.2f}%", "w", "what the government pays"),
        card("2s10s", f"{m.two_ten:+,.0f}bp",
             "r" if m.two_ten < 0 else "m",
             "inverted \u2014 the curve is pricing cuts" if m.two_ten < 0
             else "upward sloping"),
    ]
    blocks = [
        readout(cards, f"WEEK {c.clock.week_index}"),
        note(says),
        macro_cycle_chart(hist),
        macro_curve_chart(m, hist[0]),
        macro_spread_chart(g, m, hist[0]),
        fold("macro-grid", "THE GRID IN FULL", [
            table([col("RATING", "l", 8), col("", "l", 20), col("SPREAD", "r", 10),
                   col("ALL-IN, 5Y", "r", 12), col("NAMES ON YOUR SCREEN", "r", 22)],
                  _spread_rows(g, m)),
            kv([[label, f"{y * 100:.2f}%"] for label, y in m.curve()], cols=5),
            note("Investment grade is on the grid for scale, not because anything here "
                 "earns it. Every name in this universe sits in the bottom six rows \u2014 "
                 "measured across all fifty-four, the median reported leverage is 9.3x "
                 "and the median interest cover 1.1x. That is what a distressed screen "
                 "is. The ladder is there so a spread has somewhere to stand: eleven "
                 "hundred over means nothing until you can see that BBB pays a hundred "
                 "and fifty.")], closed=True),
        fold("macro-effects", "WHAT IT DOES TO YOU", [
            kv([["Paper you hold", "marked to the cycle, by sector"],
                ["Cyclical sectors", "chemicals, oil and gas, building products, lodging"],
                ["Defensive sectors", "healthcare services, consumer packaged goods"],
                ["Bid-ask", "widens as the market shuts \u2014 waiting costs twice"],
                ["Refinancing", "a maturity inside a year is a problem in a shut market"],
                ["What it never touches", "the recovery, the fulcrum, or whether you are right"]],
               cols=1),
            note("A rating here is computed from the reported numbers, so it is the "
                 "market's view and not yours. The gap between the rating the filed "
                 "figures earn and the one your own adjusted EBITDA would earn is a real "
                 "part of the work, and it is the reason the cohort is useful rather "
                 "than decorative.")], closed=True),
    ]
    return {"title": "MACRO \u00b7 THE MARKET EVERYTHING IS QUOTED AGAINST",
            "sub": f"week {c.clock.week_index} \u00b7 day {c.clock.world_day}",
            "blocks": blocks}


# Where the five words of the weather start, from `Macro.weather`'s own thresholds.
_WEATHER_LINES = ((0.45, "WIDE OPEN"), (0.12, "OPEN"), (-0.12, "TIGHTENING"),
                  (-0.45, "SHUT"))


def macro_cycle_chart(hist):
    """MACRO's first picture: the credit cycle week by week, each bar in its weather's
    colour, the lines where the weather changes name, and the policy rate beside it."""
    n = len(hist)
    xs = []
    for i in range(n):
        back = n - 1 - i
        xs.append("now" if back == 0 else (f"-{back}w" if back % 13 == 0 else ""))
    return chart(xs, [
        {"label": "CYCLE", "kind": "bar", "v": [round(x.cycle, 3) for x in hist],
         "c": [x.weather[2] for x in hist], "quiet": True},
        {"label": "POLICY", "kind": "line", "v": [round(x.policy * 100, 3) for x in hist],
         "c": "m", "dash": True, "axis": 2, "quiet": True},
    ], refs=[{"v": v, "label": lab, "c": "m"} for v, lab in _WEATHER_LINES],
        unit="", unit2="%", fit2=True, title=f"THE CREDIT CYCLE \u00b7 {n} WEEKS",
        note_text="A bar rises in a friendly week and falls in a hard one; the dashed "
                  "levels are where the market changes its name. The dashed line is the "
                  "policy rate, on its own scale. Nothing "
                  "here is forecastable: it is the weather, and the thing to do about it "
                  "is notice which way it is going.")


def macro_curve_chart(m, then):
    """The government curve today, against where it stood at the start of the window."""
    now = m.curve()
    old = dict(then.curve())
    return chart([lab for lab, _ in now], [
        {"label": "NOW", "kind": "line", "v": [round(y * 100, 3) for _, y in now], "c": "w"},
        {"label": f"WEEK {then.week}", "kind": "line",
         "v": [round(old[lab] * 100, 3) for lab, _ in now], "c": "m", "dash": True},
    ], unit="%", fit=True, title="THE GOVERNMENT CURVE \u00b7 NOW AGAINST A YEAR AGO",
        note_text="What the government pays at each maturity: the floor every credit "
                  "yield is built on. A curve that slopes down is inverted, and inversion "
                  "tends to lead the credit cycle down rather than follow it.")


def macro_spread_chart(g, m, then):
    """The ladder: what each rating pays over the curve now, against a year ago, and how
    many names on your screen sit on each rung."""
    from situations.macro import DISTRESSED, RATINGS
    counts = _rating_counts(g)
    xs = [f"{r}\u00b7{counts[r]}" if counts.get(r) else r for r in RATINGS]
    cols = ["m" if r not in DISTRESSED else ("a" if r in ("B", "B-", "CCC+") else "r")
            for r in RATINGS]
    return chart(xs, [
        {"label": "NOW", "kind": "bar", "v": [round(m.spread(r), 1) for r in RATINGS],
         "c": cols},
        {"label": f"WEEK {then.week}", "kind": "line",
         "v": [round(then.spread(r), 1) for r in RATINGS], "c": "m", "dash": True},
    ], unit="bp", title="WHAT CREDIT PAYS OVER IT \u00b7 SPREAD BY RATING",
        note_text="Each bar is the cohort spread over government; the dashed line is the "
                  "same ladder a year ago. The figure after a rating is how many names on "
                  "your screen the reported numbers put there. Amber and red are where "
                  "this game's names live.")


def _rating_counts(g):
    from situations.macro import rating_of
    counts = {}
    for row in g.state()["screen"]:
        try:
            r = rating_of(g.world.case(row["id"]))
        except (KeyError, AttributeError, IndexError):
            continue
        counts[r] = counts.get(r, 0) + 1
    return counts


def _spread_rows(g, m):
    """The grid, with a count of how many names on the screen sit in each rating."""
    from situations.macro import DISTRESSED, RATINGS, rating_of
    counts = _rating_counts(g)
    rows = []
    for r in RATINGS:
        n = counts.get(r, 0)
        here = r in DISTRESSED
        rows.append([
            [r, "k" if n else "m"],
            ["investment grade" if r in ("AAA", "AA", "A", "BBB") else
             ("high yield" if r in ("BB", "B") else "distressed"),
             "m" if not here else ("a" if r in ("B", "B-", "CCC+") else "r")],
            [f"{m.spread(r):,.0f}bp", "w" if n else "m"],
            [f"{m.all_in(r) * 100:.2f}%", "w" if n else "m"],
            [str(n) if n else "\u2014", "w" if n else "m"]])
    return rows


def scr_news(g, s):
    # Only what is out by today: an item dated after it would be the future on the tape.
    tape = g.world.news_out(s, g.career.clock.world_day)
    rows = [[[f"d{n.day}", "m"], [n.source[:16], "b"], [n.headline[:74], "w"],
             [n.impact, "g" if n.impact == "bullish" else
              ("r" if n.impact == "bearish" else "m")]] for n in tape]
    # Which item is the single-source claim is not shown before resolution: finding it is
    # the work. DBRF marks it once the case has closed.
    return {"title": f"{s.id} NEWS \u00b7 THE TAPE", "sub": s.name, "blocks": [
        *news_chart(g, s),
        table([col("DAY", "l", 6), col("SOURCE", "l", 17), col("HEADLINE", "l", 75, wrap=True),
               col("TONE", "l", 9)], rows),
        note("At least one item in every tape is a single-source claim with nothing behind "
             "it. Finding which is part of the work."),
        rule(), head("THE LATEST IN FULL"),
        text([tape[-1].body]) if tape else text(["Nothing on the tape."]),
    ]}


def scr_mgmt(g, s):
    """An hour with the CFO: the company's framing next to the company's numbers."""
    from career import mgmt
    c = g.career
    title, sub = f"{s.id} MGMT \u00b7 MANAGEMENT CALL", s.name
    rec = mgmt.done(c, s.id)
    if rec:
        by = {a.key: a for a in mgmt.answers(s)}
        blocks = [note(f"You spoke to {mgmt.CFO} on day {rec['day']}. One call per name.")]
        for k in rec["asked"]:
            a = by[k]
            blocks += [rule(), head(a.ask.upper()[:80]),
                       table([col("", "l", 12), col("", "l", 90, wrap=True)],
                             [[["CFO", "m"], [a.says, "a"]],
                              [["FILINGS", "m"], [a.filings, "w"]]])]
        return {"title": title, "sub": sub, "blocks": blocks}
    if not c.knowledge.has(s.id, "filings"):
        return {"title": title, "sub": sub, "blocks": [
            note("Read the filings first. The CFO will take the call, but without the "
                 "numbers in front of you there is nothing to check the answers against."),
            text(["Type ACT to see what reading the filings costs."])]}
    rows = [[[str(i), "k"], [a.ask, "w"]] for i, a in enumerate(mgmt.answers(s), 1)]
    return {"title": title, "sub": sub, "blocks": [
        text(["An hour on the phone with the company. You get three questions, and one "
              "call per name, so choose the three you most want to check against the "
              "filings. The CFO will answer every one of them well."]),
        table([col("#", "l", 3), col("QUESTION", "l", 90, wrap=True)], rows),
        note(f"Type ASK and three numbers, as in ASK 1 3 5. One hour of today; "
             f"{c.clock.hours_left:.2f} hours left."),
    ]}


def gatto_index():
    """EDU's chapter-by-chapter index of the handbook: what each chapter covers in the
    pages the game uses, and which steps and screens send you to it."""
    from analysis.steps import book_index
    rows = []
    for r in book_index():
        used = "; ".join(f"{u['label']} ({', '.join(u['try_this'])})" if u["try_this"]
                         else u["label"] for u in r["used_by"])
        rows.append([[f"ch. {r['chapter']}", "k"], [r["title"], "w"],
                     [f"pp. {r['pages']}", "m"], [used, ""]])
    return [head("THE HANDBOOK, CHAPTER BY CHAPTER"),
            table([col("CH", "l", 6), col("TITLE", "l", 34, wrap=True),
                   col("PAGES", "l", 12), col("USED BY", "l", 60, wrap=True)], rows),
            note("Gatto, The Credit Investor's Handbook. Each step screen ends on its READ "
                 "line: the pages to read, and the screens and drills to open after."),
            rule()]


def scr_edu(g, s=None):
    return {"title": "EDU \u00b7 REFERENCE", "sub": "nothing here is hidden from you",
            "blocks": gatto_index() + [
        head("RECOVERY BY SENIORITY, LONG RUN"),
        table([col("CLASS", "l", 34), col("RECOVERY", "r", 10), col("SOURCE", "l", 42)],
              [[["Revolver", "w"], ["83%", "g"], ["S&P LossStats, discounted ultimate", "m"]],
               [["First lien term loan", "w"], ["75%", "g"], ["same", "m"]],
               [["Second lien", "w"], ["52%", "a"], ["same", "m"]],
               [["Senior unsecured", "w"], ["49%", "a"], ["same", "m"]],
               [["Subordinated", "w"], ["32%", "r"], ["same", "m"]]]),
        note("Recent first lien recoveries are 55\u201361%, down from the high 70s: "
             "covenant-lite, loan-only structures with thin cushions, and LME layering "
             "(S&P; Moody's, September 2025)."),
        rule(), head("WHAT HAPPENS AFTER A LIABILITY MANAGEMENT EXERCISE"),
        bars([["Files within 1 year", 40, "r"], ["Within 2 years", 58, "r"],
              ["Within 3 years", 71, "r"]], mx=100),
        note("Mean 17.5 months from transaction to filing. Roe and Rotaru, Harvard/ECGI "
             "2026, 89 transactions. Liability management mostly buys time."),
        rule(), head("HOW LONG A CHAPTER 11 TAKES"),
        kv([["Prepackaged", ["about 2 months", "g"]], ["Prearranged", ["4 months", "a"]],
            ["Traditional", ["11 months", "r"]]], cols=3),
        note("Administrative costs run 5\u20138% of enterprise value in a contested case, "
             "ahead of every creditor. Roughly 55\u201365% of defaults are now resolved "
             "out of court entirely."),
        rule(), head("THE FOUR LIABILITY MANAGEMENT STRUCTURES"),
        table([col("STRUCTURE", "l", 26), col("ENABLED BY", "l", 46, wrap=True),
               col("VOTE", "l", 10), col("DEFENCE", "l", 40, wrap=True)],
              [[["Uptier / priming", "w"], ["Subordination not sacred + incremental capacity", "m"],
                ["majority", "a"], ["Blocking position or co-op", "m"]],
               [["Drop-down", "w"], ["Trapdoor + unrestricted subsidiary basket", "m"],
                ["none", "r"], ["A J.Crew blocker in the original document", "m"]],
               [["Double dip / pari-plus", "w"], ["Uncapped secured intercompany debt", "m"],
                ["none", "r"], ["A cap in the original document", "m"]],
               [["Non-pro-rata exchange", "w"], ["Repurchase exception beyond pro rata", "m"],
                ["majority", "a"], ["Blocking position", "m"]]]),
        note("Litigation turns on two facts: whether the repurchase exception says 'open "
             "market purchase' (read narrowly in Serta, 5th Cir. 2024) or 'at any time' "
             "(upheld in Mitel, N.Y. App. Div. 2024), and which court hears it."),
        rule(), head("WHY A YIELD STOPS MEANING ANYTHING"),
        text(["Below roughly 70 cents the market has stopped pricing to maturity. A loan at "
              "61 with 13 months left computes to a 68% yield, which is arithmetically "
              "correct and analytically useless: nobody expects par in 13 months. The right "
              "measure is the return from here to the expected recovery. Defaulted paper "
              "trades flat, with no accrued interest."]),
    ]}


# ------------------------------------------------------------ modelling drills
def scr_xl(g, s):
    """Your model of this name, a tab per step in real Excel, and what the grader found."""
    from drills import ALL as DRILLS
    from drills.core import path_for
    c = g.career
    done = c.drills.get(s.id, {})
    rows = []
    for i, (key, d) in enumerate(DRILLS.items(), 1):
        rec = done.get(key, {})
        p = path_for(s, d, getattr(g, "models_dir", None))
        if d.why_not(s):
            status, cl = "does not apply", "m"
        elif rec.get("passed"):
            status, cl = f"PASSED {rec['pct']}%", "g"
        elif rec:
            status, cl = f"{rec['pct']}% \u2014 {rec.get('attempts', 1)} attempt"\
                         f"{'s' if rec.get('attempts', 1) != 1 else ''}", "a"
        elif p.exists():
            status, cl = "exported, waiting", "b"
        else:
            status, cl = "not started", "m"
        rows.append([[str(i), "k"], [d.name[:44], "w"], [f"{d.minutes}m", "m"],
                     [d.unlocks or "\u2014", "m"], [status, cl]])
    last = max((r.get("day", -1) for r in done.values()), default=-1)
    skipped = [note(f"{d.name} \u2014 {d.why_not(s)}") for d in DRILLS.values()
               if d.why_not(s)]
    return {"title": f"{s.id} XL \u00b7 MODELLING DRILLS", "sub": s.name, "blocks": [
        table([col("#", "l", 4), col("MODEL", "l", 45), col("TARGET", "r", 8),
               col("UNLOCKS", "l", 11), col("LAST RESULT", "l", 26)], rows),
    ] + skipped + [
        note("One workbook per name, a tab per step in the order above: green cells link "
             "a tab to the one before, so the forecast, the valuation and the waterfall "
             "all start from the EBITDA on your Three statement tab. The first XL writes "
             "the whole workbook to the models folder and opens it in Excel; after that it "
             "only opens it and never rewrites it. Each save is checked and the MD says "
             "what to look at; the comments on each row say where in the filings it lives. "
             "XL n SUBMIT grades tab n. CALL EBITDA and CALL EV with no figures take them "
             "from your submitted tabs."),
        rule(), head("HOW IT IS MARKED"),
        text(["The grader reads your workbook twice: once for the numbers Excel cached, "
              "and once for the formulas behind them. So it marks two separate things \u2014 "
              "whether the model is right, and whether you built it or typed it.",
              "A model with every number correct and no formulas behind them does not "
              "pass, however high it scores. That is the rule in a real modelling test "
              "and softening it here would teach the opposite of the lesson.",
              "Passing a drill unlocks the research it stands in for, and costs you none "
              "of the day's hours. You did that work, in the tool the job actually uses."]),
        note("The debt schedule is circular by design: interest runs on average balances, "
             "which depend on repayments, which depend on interest. Excel will refuse "
             "until you turn on iterative calculation."),
    ] + ([rule(), head("LAST GRADE")] + _marks_block(g, s) if last >= 0 else []),
        "drill_keys": list(DRILLS)}


def _marks_block(g, s):
    m = g.last_marks.get(s.id) if hasattr(g, "last_marks") else None
    if not m:
        return [note("Run GRADE to see the detail of every mark.")]
    rows = [[[x["label"][:44], "w" if x["ok"] else "m"],
             ["PASS" if x["ok"] else "FAIL", "g" if x["ok"] else "r"],
             [str(x["weight"]), "m"],
             [("GATE " if x.get("gate") else "") + (x["detail"] or "")[:72],
              "m" if x["ok"] else "a"]] for x in m]
    out = [table([col("CHECK", "l", 45), col("", "l", 6), col("PTS", "r", 5),
                  col("WHAT THE GRADER SAW", "l", 74)], rows)]
    for x in m:
        if not x["ok"] and x.get("teaches"):
            out.append(note(x["label"] + " \u2014 " + x["teaches"]))
    return out


# ------------------------------------------------------------------ filings and diligence
def _filing_blocks(doc):
    """A filed document as terminal blocks, read the way it was written."""
    from situations.filing import UNITS, _m
    out = [head(f"{doc.form}  ·  {doc.company} ({doc.ticker})"),
           text([doc.title, UNITS]), rule()]
    for sec in doc.sections:
        out.append(head(sec.heading.upper()))
        if sec.paragraphs:
            out.append(text([p for p in sec.paragraphs if p]))
        for t in sec.tables:
            ncols = max((len(r) - 4) for r in t.rows) if t.rows else 1
            cols = [col("", "l", 44)]
            for i in range(ncols):
                label = t.columns[i] if i < len(t.columns) else ""
                cols.append(col(label.upper(), "r", 13))
            rows = []
            for r in t.rows:
                label, indent, bold, _rule = r[0], r[1], r[2], r[3]
                cells = [[("  " * indent) + str(label), "w" if bold else ""]]
                for v in r[4:]:
                    if isinstance(v, str):
                        cells.append([v, "m"])
                    else:
                        cells.append([_m(v), "w" if bold else ""])
                while len(cells) < ncols + 1:
                    cells.append(["", ""])
                rows.append(cells)
            out.append(table(cols, rows))
            if t.note:
                out.append(note(t.note))
        out.append(rule())
    return out


def scr_fil(g, s):
    """The index of what this issuer has on file. Public: no research gate.

    Filings are public documents and reading one costs nothing but your own time, which
    is the resource the game already charges for. What is gated is the processed
    analysis, because that is the work.
    """
    from situations.filing import documents
    docs = documents(s)
    rows = []
    for d in docs:
        rows.append([[d.key, "k"], [d.form, "w"], [d.title, ""],
                     ["type " + d.key, "m"]])
    return {"title": f"{s.id} FIL · FILINGS", "sub": s.name, "blocks": [
        head("ON FILE"),
        table([col("CODE", "l", 8), col("FORM", "l", 8), col("DOCUMENT", "l", 58),
               col("", "l", 12)], rows),
        note("No company files a fourth-quarter report. The fourth quarter is the annual "
             "figure less the nine months in the third quarter report, and working it out "
             "is usually the first thing worth doing — the full year can look defensible "
             "while the quarter the company exited on does not."),
        rule(), head("WHAT TO DO WITH THEM"),
        text(["Type 10K, 10Q3, 10Q2 or 10Q1 to read one.",
              "QTR  builds the quarterly picture for you, once you have done the work.",
              "SEG  the reportable segments and a sum of the parts.",
              "COV  the covenant compliance schedule.",
              "XL   the drills, including one that starts from these documents and "
              "hands you an empty sheet."]),
    ]}


def _doc_screen(key):
    def f(g, s):
        from situations.filing import document
        d = document(s, key)
        return {"title": f"{s.id} {key} · {d.form}", "sub": d.title,
                "blocks": _filing_blocks(d)}
    return f


def scr_qtr(g, s):
    # Two faults lived here and the screen threw for anyone who got past the gate: this
    # line sat *inside* the if, after the return, so it never ran and `qs` and `rr` were
    # never bound; and `working_capital` was imported in `scr_cf` and used here.
    from situations.reporting import quarters, run_rate, working_capital
    if not g.career.knowledge.has(s.id, "filings"):
        return _locked("QTR", s, "Read the filings first, or pass the LTM drill (XL).")
    qs, rr = quarters(s), run_rate(s)
    wc = {w.label: w for w in working_capital(s)}
    cur = [q for q in qs if q.fy == 0]
    pri = {q.q: q for q in qs if q.fy == -1}
    rows = []
    for q in cur:
        p = pri[q.q]
        yoy = (q.revenue / p.revenue - 1) * 100 if p.revenue else 0.0
        eyoy = (q.ebitda / p.ebitda - 1) * 100 if p.ebitda else 0.0
        w = wc[q.label]
        rows.append([[q.label, "w"], [q.period_end, "m"],
                     ["10-Q" if q.filed else "derived", "m" if q.filed else "a"],
                     _num(q.revenue, ",.0f"), _num(yoy, "+,.1f", "g" if yoy >= 0 else "r"),
                     _num(q.ebitda, ",.1f"),
                     _num(eyoy, "+,.1f", "g" if eyoy >= 0 else "r"),
                     _num(q.margin * 100, ",.1f"),
                     _num(q.adjusted_ebitda, ",.1f"),
                     _num(w.ccc, ",.0f")])
    gap_col = "r" if rr.gap_pct < -5 else ("g" if rr.gap_pct > 5 else "a")
    return {"title": f"{s.id} QTR · THE QUARTERS", "sub": s.name, "blocks": [
        head("THE YEAR, QUARTER BY QUARTER"),
        table([col("PERIOD", "l", 10), col("ENDED", "l", 9), col("SOURCE", "l", 9),
               col("REVENUE", "r", 11), col("YOY %", "r", 9), col("EBITDA", "r", 10),
               col("YOY %", "r", 9), col("MARGIN %", "r", 10), col("ADJ EBITDA", "r", 12),
               col("CCC DAYS", "r", 10)], rows),
        note("The fourth quarter is derived: the full year less the nine months. That is "
             "how it is done in practice, and it is the quarter nobody publishes."),
        qtr_chart(qs),
        spark([
            sparkrow("Revenue, 8 quarters", [q.revenue for q in qs],
                     f"{cur[-1].revenue:,.0f}", "w"),
            sparkrow("Reported EBITDA, 8 quarters", [q.ebitda for q in qs],
                     f"{cur[-1].ebitda:,.1f}",
                     "r" if cur[-1].ebitda < pri[4].ebitda else "g", bars_=True),
            sparkrow("Margin %, 8 quarters", [q.margin * 100 for q in qs],
                     f"{cur[-1].margin * 100:,.1f}%",
                     "r" if cur[-1].margin < pri[4].margin else "g"),
        ], "EIGHT QUARTERS AT A GLANCE",
           "Both years, oldest on the left. The shape is the seasonality; the last four "
           "points against the first four are the trend. The table above is the "
           "arithmetic \u2014 the picture never replaces it."),
        rule(), head("WHAT THE RUN-RATE SAYS"),
        kv([["Full year reported EBITDA", f"{rr.fy_ebitda:,.1f}"],
            ["Full year adjusted EBITDA (management)", f"{rr.fy_adjusted:,.1f}"],
            ["Q4 reported", f"{rr.q4_ebitda:,.1f}"],
            ["Q4 a year earlier", f"{rr.q4_ebitda_ly:,.1f}"],
            ["Q4 year on year", f"{rr.q4_yoy:+,.1f}%"],
            ["Second half year on year", f"{rr.h2_yoy:+,.1f}%"],
            ["Run-rate at the second-half rate of change", f"{rr.implied_run_rate:,.1f}"],
            ["Against the headline full-year number", f"{rr.gap_pct:+,.1f}%"]]),
        note("Not Q4 times four. Most of these businesses are seasonal and annualising one "
             "quarter is wrong by a third either way. The defensible read is like for "
             "like: the same quarter against the same quarter, and the half against the "
             "half. If that rate of change persists, the run-rate is what sits against "
             "the debt — not the full-year figure the release leads on."),
    ]}


def scr_seg(g, s):
    if not g.career.knowledge.has(s.id, "filings"):
        return _locked("SEG", s, "Read the filings first. The segment note is in the 10-K.")
    from situations.reporting import sum_of_the_parts
    mgmt = sum_of_the_parts(s)
    honest = sum_of_the_parts(s, s.years[-1].honest_ebitda)
    rows = []
    for x in mgmt.segments:
        rows.append([[x.name, "w"], _num(x.revenue, ",.0f"), _num(x.ebitda, ",.1f"),
                     _num(x.margin * 100, ",.1f"), _num(x.multiple, ",.1f"),
                     _num(x.value, ",.0f"), [x.note, "m"]])
    rows.append([["Corporate and unallocated", "a"], ["", ""],
                 _num(-mgmt.corporate, ",.1f"), ["", ""],
                 _num(mgmt.corporate_multiple, ",.1f"),
                 _num(-mgmt.corporate_drag, ",.0f"),
                 ["costs no buyer takes away", "m"]])
    return {"title": f"{s.id} SEG · SEGMENTS AND THE PARTS", "sub": s.name, "blocks": [
        head("REPORTABLE SEGMENTS  ·  AT MANAGEMENT'S ADJUSTED EBITDA"),
        table([col("SEGMENT", "l", 26), col("REVENUE", "r", 11), col("EBITDA", "r", 10),
               col("MARGIN %", "r", 10), col("MULTIPLE", "r", 10), col("VALUE $M", "r", 11),
               col("", "l", 44)], rows),
        head("WHAT EACH PART IS WORTH"),
        bars([[x.name[:26], round(x.value), "g" if x.multiple >= mgmt.blended_multiple
               else "a"] for x in mgmt.segments]
             + [["Corporate drag", round(mgmt.corporate_drag), "r"]],
             mx=max([x.value for x in mgmt.segments] + [mgmt.corporate_drag]) or 1),
        note("Each segment at its own multiple, and the corporate cost no buyer takes "
             "away. A segment carrying a multiple above the blended one is the part "
             "that is worth more outside the group than in it — which is where a "
             "sum of the parts starts to move the fulcrum."),
        rule(), head("SUM OF THE PARTS"),
        kv([["Gross value of the segments", f"{mgmt.gross_value:,.0f}"],
            ["Less capitalised corporate cost", f"({mgmt.corporate_drag:,.0f})"],
            ["Enterprise value, at management's EBITDA", f"{mgmt.enterprise_value:,.0f}"],
            ["Implied blended multiple", f"{mgmt.blended_multiple:,.2f}x"],
            ["Enterprise value, at your honest EBITDA", f"{honest.enterprise_value:,.0f}"],
            ["Difference", f"{honest.enterprise_value - mgmt.enterprise_value:+,.0f}"]]),
        note("A sum of the parts is only as good as the EBITDA you run it on, which is why "
             "both are here. The segments move with the number you choose. The gap between "
             "this and a single multiple on consolidated EBITDA is the reason anyone "
             "bothers: it is where a separable business inside a bad one shows up, and it "
             "can move the fulcrum."),
    ]}


def scr_cov(g, s):
    if not g.career.knowledge.has(s.id, "docs") and not g.career.knowledge.has(s.id, "filings"):
        return _locked("COV", s, "Read the filings or the credit agreement first.")
    from analysis.covenants import summary
    # Answer, then tabs: the test (picture and schedule), incurrence, and how the EBITDA
    # was built. No fold: COV's notes describe this company, not the method, so they stay
    # beside the tables they explain. tests/test_density.py holds every string to the old
    # screen.
    schedules = summary(s)

    def schedule_blocks(sch):
        c = sch.covenant
        out = [head(f"{c.name.upper()}  ·  {c.kind.upper()}")]
        if c.tested_when:
            out.append(text([c.tested_when]))
        rows = []
        for r in sch.rows:
            colour = {"fail": "r", "tight": "a", "pass": "g",
                      "baskets only": "r", "capacity": "g", "not tested": "m"}.get(r.status, "")
            rows.append([[r.period, "w"], _num(r.ltm_reported, ",.1f"),
                         _num(r.ca.value, ",.1f"),
                         _num(r.ca.disallowed, ",.1f", "a" if r.ca.disallowed else "m"),
                         _num(r.metric_value, ",.2f"), _num(r.level, ",.2f"),
                         _num(r.headroom_pct, "+,.1f", colour),
                         _num(r.cushion_ebitda, ",.1f", colour),
                         [r.status.upper(), colour]])
        out.append(table([col("LTM TO", "l", 10), col("REPORTED", "r", 11),
                          col("CA EBITDA", "r", 11), col("DISALLOWED", "r", 12),
                          col("ACTUAL", "r", 9), col("LEVEL", "r", 9),
                          col("HEADROOM %", "r", 12), col("CUSHION $M", "r", 12),
                          col("", "l", 14)], rows))
        if sch.note:
            out.append(note(sch.note))
        if c.note:
            out.append(note(c.note))
        if sch.breach_period:
            out.append(note(f"First failure: {sch.breach_period}."))
        return out

    the_test, incurrence = [], []
    for sch in schedules:
        (incurrence if sch.covenant.kind == "incurrence" else the_test).extend(
            schedule_blocks(sch))

    # The picture, before the arithmetic that justifies it.
    sch0 = next((x for x in schedules
                 if x.covenant.kind in ("maintenance", "springing")
                 and x.covenant.key != "default"), None)
    ahead = None
    if sch0 and sch0.rows:
        from analysis.covenants import projected_breach
        from situations.reporting import run_rate
        growth = run_rate(s).h2_yoy / 100.0
        ahead, path = projected_breach(s, sch0.covenant, growth)
        from analysis.covenants import headroom_of, maintenance_status
        hist = [(r.period, r.metric_value, r.level, r.status) for r in sch0.rows]
        proj = [(lab, val, lvl,
                 maintenance_status(headroom_of(sch0.covenant, val, lvl)))
                for lab, val, lvl in path]
        # `status` shades the gap between the line and the level: green with room,
        # amber under ten per cent, red once it fails. The engine's verdict, not ours.
        points = ([{"x": i, "label": l, "v": v, "solid": True, "status": st}
                   for i, (l, v, _lv, st) in enumerate(hist)]
                  + [{"x": len(hist) + i, "label": l, "v": v, "solid": False, "status": st}
                     for i, (l, v, _lv, st) in enumerate(proj)])
        levels = ([{"x": i, "v": lv} for i, (_l, _v, lv, _s) in enumerate(hist)]
                  + [{"x": len(hist) + i, "v": lv}
                     for i, (_l, _v, lv, _s) in enumerate(proj)])
        breach_x = (len(hist) + ahead - 1) if ahead else None
        the_test = [head(f"{sch0.covenant.name.upper()}  \u00b7  WHERE IT GOES"),
                    covpath(points, levels, [p["label"] for p in points], breach_x,
                            note_text=(
                                f"Solid is reported. Dashed carries the most recent "
                                f"half's rate of change forward ({growth*100:+.1f}% a year) "
                                f"with the balance sheet held flat. Gold is the level, "
                                f"stepping down as the agreement says."
                                + (f"  First failure in {ahead} quarters." if ahead else
                                   "  No failure inside two years on this trajectory.")),
                            metric="First lien net leverage"
                            if sch0.covenant.metric == "first_lien_net_leverage"
                            else "Net leverage"),
                    note("The shading between the line and the level is the headroom: "
                         "green with room, amber under ten per cent, red once it fails.")
                    ] + the_test

    built = []
    ca = schedules[0].rows[-1].ca if schedules and schedules[0].rows else None
    if ca:
        built = [head("HOW CREDIT AGREEMENT EBITDA WAS BUILT  ·  LATEST TEST DATE"),
                 kv([["Reported EBITDA, trailing twelve months", f"{ca.reported:,.1f}"],
                     ["Add: one-time items permitted in full", f"{ca.one_time:,.1f}"],
                     ["Add: run-rate savings claimed", f"{ca.run_rate_claimed:,.1f}"],
                     [f"Less: above the {ca.cap_pct*100:.0f}% cap", f"({ca.disallowed:,.1f})"],
                     ["Credit agreement EBITDA", f"{ca.value:,.1f}"]]),
                 note("The cap applies to the number it is part of, so the definition is "
                      "circular and has to be solved rather than added up. Base divided "
                      "by one minus the cap, where base is everything the cap does not "
                      "touch. This is the figure the covenant is tested on — not GAAP, "
                      "and not the number you would defend to an investment committee.")]

    pages = [(n, b) for n, b in (("The test", the_test), ("Incurrence", incurrence),
                                 ("How the EBITDA was built", built)) if b]
    return {"title": f"{s.id} COV · COVENANT COMPLIANCE", "sub": s.name, "blocks": [
        _cov_answer(schedules, sch0, ahead, ca), tabs("COV", pages)]}


def _cov_answer(schedules, sch0, ahead, ca):
    """What is tested, how much room there is, when it runs out, and what the cap takes."""
    cards = []
    if sch0 and sch0.rows:
        last = sch0.rows[-1]
        cards += [
            card("WHAT IS TESTED", sch0.covenant.name, "m", sch0.covenant.kind),
            card("HEADROOM NOW", f"{last.headroom_pct:+,.1f}%",
                 {"fail": "r", "tight": "a", "pass": "g"}.get(last.status, "m"),
                 f"{last.cushion_ebitda:,.1f}M of EBITDA cushion at {last.period}"),
            card("FIRST BREACH", f"{ahead} quarters" if ahead else "none in view",
                 "r" if ahead else "g", "on the most recent half's trajectory"),
        ]
    else:
        first = schedules[0].covenant if schedules else None
        cards.append(card("WHAT IS TESTED", "not operative", "m",
                          first.name if first else "no financial test in this document"))
    if ca:
        cards.append(card("THE CAP", f"{ca.disallowed:,.1f} disallowed", "a",
                          f"{ca.cap_pct*100:.0f}% cap on run-rate savings")
                     if ca.disallowed > 0.05 else
                     card("THE CAP", "does not bind", "g",
                          f"{ca.cap_pct*100:.0f}% cap on run-rate savings, nothing disallowed"))
    return readout(cards)


def scr_reset(g, s=None):
    """What a reset would cost, stated before it happens rather than after."""
    if getattr(g, "practice", False):
        return {"title": "RESET \u00b7 PRACTICE", "sub": g.career.character.name, "blocks": [
            head("IN PRACTICE, RESET MEANS THE PRACTICE CASE"),
            text(["RESET CONFIRM starts Calderon again from the first step. The run you are "
                  "on is renamed with today's date beside practice.json, and its workbooks "
                  "move to a dated folder inside data/practice-models.",
                  "Your own campaign is not touched by anything here. To reset that, "
                  "PRACTICE EXIT first."]),
            note("Type RESET CONFIRM to start the guided case again."),
        ]}
    from career.model import Career
    from drills.core import MODELS_DIR, archived_model_sets
    c = g.career
    ch = c.character
    closed = len(getattr(c.book, "closed", {}) or {})
    open_pos = len([p for p in getattr(c.book, "positions", []) or [] if getattr(p, "size", 0)])
    drills = sum(len(v) for v in c.drills.values())
    passed = sum(1 for v in c.drills.values() for r in v.values()
                 if isinstance(r, dict) and r.get("passed"))
    marked = len(c.verdicts)
    archives = Career.archives()
    books = sorted(MODELS_DIR.glob("*.xlsx")) if MODELS_DIR.exists() else []

    rows = [["Day", f"{c.clock.world_day}"],
            ["Rank", f"{ch.rank}"],
            ["Experience", f"{ch.xp:,} XP"],
            ["Standing / Street / Credibility",
             f"{ch.standing} / {ch.street} / {ch.credibility}"],
            ["Names covered", f"{len(c.covered)}"],
            ["Cases closed and marked", f"{marked}"],
            ["Open positions", f"{open_pos}"],
            ["Drills attempted, passed", f"{drills}, {passed}"],
            ["Workbooks in the models folder", f"{len(books)}"]]

    blocks = [
        head("WHAT A RESET WOULD END"),
        kv(rows),
        rule(),
        head("WHAT HAPPENS"),
        text(["A new campaign starts on day one: eight hours, an Analyst's risk budget, "
              "and the board as it looked the first morning.",
              "",
              "Your current save is not deleted. It is renamed with today's date and left "
              "in the data folder, so renaming it back to career.json restores this "
              "campaign exactly as it stands now.",
              "",
              "Your graded workbooks move with it, into a folder stamped with the same "
              "date. They have to: the grader reads whatever workbook sits at the "
              "expected path and cannot tell which campaign built it, so a model left "
              "behind would pass instantly in the new one and unlock the research it "
              "stands in for. Nothing is deleted."]),
        note("Type RESET CONFIRM to go ahead. Anything else leaves this campaign running."),
    ]
    sets = archived_model_sets()
    if archives or sets:
        blocks += [rule(), head("CAMPAIGNS ALREADY SET ASIDE"),
                   table([col("FILE", "l", 40), col("", "l", 40)],
                         [[[a.name, "m"], ["rename to career.json to restore", "m"]]
                          for a in archives[:8]])]
    return {"title": "RESET · START AGAIN", "sub": ch.name, "blocks": blocks}




def week_grid(w):
    """WEEK's picture: ten half-days and two late nights, filled in the order spent.

    The week keeps hours, not a diary, so the cells are filled in order rather than
    pinned to a weekday: what is drawn is how much of the budget is gone, which is the
    one thing the table below cannot show at a glance. Half-days lost to last week's
    burnout are struck out from the end; a late night is a cell only once bought. The
    meter under it is burnout against the two lines that change next week.
    """
    from career.week import (BASE_WEEK_HOURS, HALF_DAY, LATE_NIGHT_HOURS,
                             LATE_NIGHTS_PER_WEEK, SPENT, TIRED, label)
    n_base = int(round(BASE_WEEK_HOURS / HALF_DAY))
    lost = n_base if w.on_leave else int(round(w.penalty_hours / HALF_DAY))
    left = w.hours_used
    cells = []
    for i in range(n_base):
        if i >= n_base - lost:
            cells.append({"kind": "lost", "used": 0.0, "label": "LOST"})
            continue
        u = max(0.0, min(HALF_DAY, left)) / HALF_DAY
        left -= u * HALF_DAY
        cells.append({"kind": "day", "used": round(u, 3), "label": f"{i + 1}"})
    for j in range(LATE_NIGHTS_PER_WEEK):
        if j < w.late_nights:
            u = max(0.0, min(LATE_NIGHT_HOURS, left)) / LATE_NIGHT_HOURS
            left -= u * LATE_NIGHT_HOURS
            cells.append({"kind": "late", "used": round(u, 3), "label": "LATE"})
        else:
            cells.append({"kind": "open", "used": 0.0, "label": "LATE?"})
    word, colour = label(w.burnout)
    return {"type": "days", "cells": cells, "hours": HALF_DAY,
            "burnout": round(float(w.burnout), 1), "word": word, "c": colour,
            "lines": [{"v": TIRED, "label": "TIRED"}, {"v": SPENT, "label": "SPENT"}],
            "title": "THE WEEK · TEN HALF-DAYS AND TWO LATE NIGHTS",
            "note": "Filled in the order spent. A struck cell is a half-day last week's "
                    "burnout took; a dashed one is a late night you have not bought."}


def scr_week(g, s=None):
    """The week as a budget and the board as a list of things it could be spent on.

    ACT answers "what can I do on this name". It cannot answer the question the game is
    actually about, which is "what should I do at all this week, out of everything on the
    screen". That comparison had no home, so triage happened one name at a time and the
    budget was invisible until it ran out.
    """
    from career.actions import ACTIONS, RESEARCH, offers
    from career.week import (HALF_DAY, LATE_NIGHTS_PER_WEEK, SPENT, TIRED, label)

    c = g.career
    w = c.week
    word, colour = label(w.burnout)
    st = g.state()
    from career import decisions as _dec
    _open = _dec.live(c)

    bar_n = int(round(w.burnout / 5))
    meter = "█" * bar_n + "░" * (20 - bar_n)

    head_rows = [
        ["Half-days left", [f"{w.half_days_left:.1f} of {w.half_days_total:.0f}",
                            "r" if w.half_days_left < 2 else "w"]],
        ["Hours left in the week", [f"{w.hours_left:.1f}", ""]],
        ["Left today", [f"{c.clock.hours_left:.1f}", ""]],
        ["Late nights left", [f"{w.late_nights_left} of {LATE_NIGHTS_PER_WEEK}",
                              "a" if w.late_nights_left else "m"]],
        ["Burnout", [f"{w.burnout:.0f}  {meter}  {word}", colour]],
    ]
    blocks = [head(f"WEEK {w.index + 1}  ·  DAY {c.clock.world_day}  ·  {st['date']}"),
              week_grid(w), kv(head_rows, cols=1)]

    if w.on_leave:
        blocks.append(note("You are signed off this week. No hours. Advance the clock — "
                           "nothing resolves without you and nothing is lost."))
    blocks.append(note(
        f"Five days, ten half-days, forty hours. Two late nights a week buy four hours "
        f"each and are the only way past forty. Past {TIRED} burnout next week is a "
        f"half-day shorter; at {SPENT} for two weeks running you are signed off for one "
        f"and your committee notices. A quiet week brings it down. Type LATE to work one."))

    # ---- what the week could be spent on
    live = {r["id"]: r for r in st["screen"]}
    in_flight, untouched = [], []
    for cid, row in live.items():
        screened = row["screened"]
        case = g.world.case(cid)
        offs = [o for o in offers(c, cid, case.stage) if o.available]
        if not offs:
            continue
        if screened:
            for o in offs[:3]:
                in_flight.append([
                    [cid, "k"], [row["name"][:24], "w"],
                    [o.action.label[:30], "w"],
                    [f"{o.hours:g}h", "a" if o.hours > w.hours_left else ""],
                    [f'{o.hours / HALF_DAY:.1f}', "m"],
                    ["█" * row["done"] + "░" * (6 - row["done"]), "k"],
                    [f'{row["px"]:.1f}', "r" if row["px"] < 55 else "a"]])
        else:
            untouched.append([
                [cid, "k"], [row["name"][:24], "m"], [row["sector"][:18], "m"],
                [row["stage"][:16], "m"], [f'{row["px"]:.1f}',
                                           "r" if row["px"] < 55 else "a"], ["0.5h", "g"]])

    # The other clock. The week budgets hours; a solicitation budgets days you work, and
    # both are spent by the same act of sitting down. Deciding costs no hours and waiting
    # costs money, which is the trade-off the board above exists to make visible.
    if _open:
        drows = []
        for _o, _p in _open:
            _left = _dec.desk_days_left(c, _o, _p)
            _t = _dec.tier_now(c, _o, _p)
            _face = _dec.held_face(c, _o)
            drows.append([[_o.case_id, "k"],
                          [f"{_left} working day" + ("s" if _left != 1 else ""),
                           "r" if _left <= 2 else ("a" if _left <= 4 else "g")],
                          [f"day {_dec.days_elapsed(c, _p)}", "m"],
                          [_t.label, "g" if _t.fee_bp else "m"],
                          [f"${round(_face * _t.fee_bp / 10_000.0, 3):,.3f}M"
                           if _t.fee_bp else "-", "w"],
                          ["DEC", "a"]])
        blocks += [rule(), head("WAITING ON YOU"),
                   table([col("NAME", "l", 7), col("TO ANSWER", "l", 16),
                          col("ON THE OFFER", "l", 14), col("FEE NOW", "l", 9),
                          col("WORTH", "r", 11), col("", "l", 6)], drows),
                   note("Working days, not calendar days: a week away spends none of them. "
                        "What a week away does spend is the fee, which steps down on the "
                        "date and not on your attendance.")]
    if in_flight:
        blocks += [rule(), head("IN FLIGHT  ·  NAMES YOU HAVE SCREENED"),
                   table([col("TKR", "l", 6), col("NAME", "l", 25), col("NEXT", "l", 31),
                          col("HRS", "r", 6), col("½ DAYS", "r", 8), col("WORK", "l", 8),
                          col("CHEAP", "r", 7)], in_flight)]
    if untouched:
        blocks += [rule(), head("NOT YET LOOKED AT  ·  HALF AN HOUR EACH"),
                   table([col("TKR", "l", 6), col("NAME", "l", 25), col("SECTOR", "l", 19),
                          col("STAGE", "l", 17), col("CHEAP", "r", 7),
                          col("COST", "r", 6)], untouched[:14])]
        if len(untouched) > 14:
            blocks.append(note(f"{len(untouched) - 14} more on the screen. You will not "
                               f"get to them, and deciding that is the job."))
    if not in_flight and not untouched:
        blocks.append(note("Nothing available. Either the week is spent or every name is "
                           "waiting on something you have already done."))
    return {"title": "WEEK \u00b7 THE WEEK", "sub": f"burnout {w.burnout:.0f} \u00b7 {word}",
            "blocks": blocks}





# ------------------------------------------------------------- the guided case
def guide_block(g) -> dict:
    """The MD's one-line prompt, at the top of every screen in practice."""
    from career import guided
    return {"type": "guide", **guided.strip(g.career)}


def _guide_intro(g):
    """GUIDE outside practice: what the guided case is and how to start it."""
    from career import guided
    return {"title": "GUIDE \u00b7 THE GUIDED CASE", "sub": "practice, on a separate save",
            "blocks": [
        head("ONE NAME, START TO FINISH, WITH THE MD"),
        text([f"The guided case is Calderon Stores on its own, with {guided.MENTOR} walking "
              "you through the seven steps of his handbook in order. At each step he says which screen "
              "to open, what to look for, and what a good answer looks like. You do the "
              "work and make the calls; the committee and the resolution mark them exactly "
              "as they would on the desk. The one difference: the committee tells you what "
              "it makes of each call the moment you type it, instead of at the meeting.",
              "It is a separate campaign on a separate save. No other names arrive and the "
              "hours are always enough for the next piece of work. Your own campaign, its "
              "save and its workbooks are not read, written, renamed or archived by "
              "anything in practice."]),
        note(f"{len(guided.SCRIPT)} steps, from screening the name to the debrief. He sits "
             "in the corner of the screen and hands you each one when the last is done."),
        note("Type PRACTICE to start or resume it. PRACTICE EXIT brings you back here."),
    ]}


def scr_guide(g, s=None):
    """The full brief for the step you are on, and the committee's read so far."""
    from career import guided
    if not getattr(g, "practice", False):
        return _guide_intro(g)
    c = g.career
    st = guided.current(c)
    pos = guided.position(c)
    # The case is handed over a step at a time: what is done, what is now, and nothing
    # after it. A step he has not reached is not named, only counted.
    rows, ahead = [], 0
    for i, x in enumerate(guided.SCRIPT):
        if st is not None and i > pos:
            ahead += 1
            continue
        state, cl = (("DONE", "g") if guided.done(c, x) else
                     (("NOW", "k") if x is st else ("", "m")))
        rows.append([[x.number or "\u00b7", "k" if x is st else "m"],
                     [x.title[:50], "w" if x is st else ("" if state else "m")],
                     [state, cl], [x.gatto[:58], "m"]])
    if ahead:
        rows.append([["", "m"], [f"{ahead} more, one at a time", "m"], ["", "m"], ["", "m"]])
    # Once there is a call on the memo, the committee's read comes first: it is the one
    # part of this screen that changes with what you type.
    blocks = [guide_block(g)]
    if not guided.resolved(c):
        blocks += _guide_committee(g)
    blocks += [tabs("GUIDE", [("This step", _guide_step(g, st)),
                             ("The whole case", [
                                 table([col("#", "l", 6), col("STEP", "l", 51),
                                        col("", "l", 6), col("SOURCE", "l", 59)], rows),
                                 note("A step is done when its work is done: the research "
                                      "unlocked, the screen opened, the call on the memo. "
                                      "He hands you the next one when it is, in the corner "
                                      "of the screen. Doing one early is fine; it is ticked "
                                      "when you get there.")])])]
    # Before the outcome, the committee's coherence read; after it, the marking replaces it.
    if guided.resolved(c):
        blocks += _guide_debrief(g)
    sub = (f"step {pos + 1} of {len(guided.SCRIPT)} \u00b7 Calderon Stores \u00b7 practice"
           if st else "the case is walked \u00b7 practice")
    return {"title": f"GUIDE \u00b7 {guided.MENTOR.upper()}", "sub": sub, "blocks": blocks}


def _guide_step(g, st):
    from career import guided
    if st is None:
        return [text(["That is the whole process, once. On the desk you will do it with fifty "
                      "names and eight hours a day, and nobody will tell you which step comes "
                      "next.", "PRACTICE EXIT returns you to your campaign. RESET CONFIRM, "
                      "here, runs Calderon again."])]
    label = f"STEP {st.number} \u00b7 {st.title.upper()}" if st.number else st.title.upper()
    todo = [t for t in st.needs if not guided.met(g.career, t)]
    out = [head(label), text([st.brief])]
    if st.opens:
        # Amber: still to open. Green: opened. Blue: worth opening, not required.
        out += [head("OPEN"), chips([chip(fn, "k" if f"seen:{fn}" in todo else
                                          ("g" if f"seen:{fn}" in st.needs else "b"),
                                          strong=f"seen:{fn}" in todo) for fn in st.opens])]
    # One thing at a time: the first question to read with, and the rest a line away.
    # The strip on top already says the one command to type next.
    out += [head("LOOK FOR"), text(["\u00b7 " + st.look_for[0]])]
    rest = st.look_for[1:]
    if rest:
        out.append(fold(f"guide-look-{st.key}",
                        f"{len(rest)} more thing{'s' if len(rest) != 1 else ''} to look for",
                        [text(["\u00b7 " + x for x in rest])], closed=True))
    out += [head("A GOOD ANSWER"), text([st.good]),
            fold(f"guide-do-{st.key}", "Every command this step uses",
                 [text(["\u00b7 " + x for x in st.commands])], closed=True),
            note(f"Gatto, The Credit Investor's Handbook, {st.gatto}.")]
    return out


def _guide_committee(g):
    """`judgement.review`, the committee's own check, on the memo as it stands."""
    from career import guided
    findings, quality = guided.committee_view(g.career)
    if not findings:
        return []
    # Cells do not wrap, so the table carries the verdict and a short detail, and an
    # objection is written out in full underneath, where it can run to a sentence.
    rows = [[["HOLDS" if f.ok else ("\u2014" if f.ok is None else "ARGUES"),
              "g" if f.ok else ("m" if f.ok is None else "r")],
             [f.label, "w"],
             ["see below" if f.ok is False else f.detail[:44], "m"]] for f in findings]
    why = [f"{f.label}: {f.detail}." for f in findings if f.ok is False]
    return [head(f"THE COMMITTEE'S READ SO FAR  \u2014  {quality:.0%} coherent"),
            table([col("", "l", 8), col("CHECK", "l", 40), col("", "l")], rows),
            *([text(why)] if why else []),
            note("This is the committee's own check, not his: whether your calls agree with "
                 "each other and with the work you have done. It cannot know the answer "
                 "yet, and neither can he. Below 40% they send the memo back. A call can "
                 "be made again at any time before the committee."),
            rule()]


def _guide_debrief(g):
    from career import guided
    from situations.library import get_case
    c = g.career
    facts = guided.debrief_facts(c)
    out = [rule(), head("THE ANSWER"), kv([[k, [v, "w"]] for k, v in facts], cols=1)]
    out += _verdict_blocks(g, get_case(guided.CASE_ID))
    out += [rule(), head("WHAT EACH STEP SHOULD HAVE FOUND")]
    for st in guided.SCRIPT:
        if st.debrief:
            out += [text([(f"Step {st.number}, " if st.number else "") + st.title + ". "
                          + st.debrief])]
    out += [note("DBRF has the full story of the resolution and the lesson. The point of "
                 "Calderon in one line: the financial work said the loan was covered, and "
                 "the document said who was allowed to take the cover away.")]
    return out


SCREENS = {
    "SCRN": (scr_scrn, "The names being shown today", False),
    "GUIDE":(scr_guide,"The guided case: what to do next, and why", False),
    "STEPS":(scr_steps,"The seven-step process and what is open", True),
    "SU":   (scr_su,   "Step 1 \u00b7 Sources and uses", True),
    "QA":   (scr_qa,   "Step 2 \u00b7 Qualitative analysis, the eight risks", True),
    "CF":   (scr_cf,   "Step 3b \u00b7 Cash flow and liquidity", True),
    "FCST": (scr_fcst, "Step 4 \u00b7 Forecast, base and downside", True),
    "VAL":  (scr_val,  "Step 5 \u00b7 Valuation and the football field", True),
    "DOCS": (scr_docs, "Step 6 \u00b7 Documents and what an LME could do", True),
    "MEMO": (scr_memo, "Step 7 \u00b7 The recommendation", True),
    "WF":   (scr_wf,   "Recovery waterfall and breakeven value", True),
    "TRAD": (scr_trad, "Order ticket: buy, sell, short, commit", True),
    "PORT": (scr_port, "The book: NAV, positions, closed cases", False),
    "DBRF": (scr_dbrf, "Debrief for a case that has resolved", True),
    "NEWS": (scr_news, "The dated tape for this name", True),
    "PERF": (scr_perf, "Your record, and the answer key", False),
    "CAL":  (scr_cal,  "Calibration: whether your ranges mean what you say", False),
    "MACRO":(scr_macro,"The curve, the credit cycle, and what each rating pays", False),
    "EDU":  (scr_edu,  "Reference: recoveries, LMEs, durations", False),
    "XL":   (scr_xl,   "Modelling drills, built in Excel and graded", True),
    "DES":  (scr_des,  "Description, situation and why the paper is available", True),
    "CAP":  (scr_cap,  "Capital structure, analytics and ratios", True),
    "FA":   (scr_fa,   "Income statement, margins and free cash flow", True),
    "MAT":  (scr_mat,  "Maturity ladder", True),
    "MGMT": (scr_mgmt, "An hour with the CFO: three questions, and the filings beside them", True),
    "ACT":  (scr_act,  "What you can do on this name, and what it costs", True),
    "MSG":  (scr_msg,  "Messages and decisions waiting on you", False),
    "DEC":  (scr_dec,  "A decision that arrived at you: the terms, the ladder, the clock", False),
    "TABLE":(scr_table,"The negotiation: rounds, your walk-away line, the arguments you have earned", False),
    "FIL":  (scr_fil,  "What this issuer has on file, and how to read it", True),
    "10K":  (_doc_screen("10K"),  "The annual report", True),
    "10Q3": (_doc_screen("10Q3"), "Third quarter report", True),
    "10Q2": (_doc_screen("10Q2"), "Second quarter report", True),
    "10Q1": (_doc_screen("10Q1"), "First quarter report", True),
    "QTR":  (scr_qtr,  "The year quarter by quarter, and the run-rate", True),
    "SEG":  (scr_seg,  "Reportable segments and a sum of the parts", True),
    "COV":  (scr_cov,  "Covenant compliance, headroom and the add-back cap", True),
    "WEEK": (scr_week, "The week: half-days, late nights, burnout, and what to spend them on", False),
    "RESET":(scr_reset,"Start a new campaign; the old one is archived", False),
    "HELP": (scr_help, "This screen", False),
}
FKEYS = ["SCRN", "WEEK", "DES", "FIL", "CAP", "COV", "TRAD", "ACT"]


def render(g, fn: str, case_id: str | None):
    fn = (fn or "SCRN").upper()
    if fn not in SCREENS:
        return {"error": f"{fn} is not a function. Type HELP."}
    func, _, needs_case = SCREENS[fn]
    practice = getattr(g, "practice", False)
    if practice and not guided.introduced(g.career, fn):
        # A blank page: nothing is on the desk until he has put it there. Marked locked,
        # so opening it early does not count as having read it.
        gb = guide_block(g)
        return {"title": fn, "sub": "not yet", "locked": True, "blocks": [
            gb, head("NOT YET"),
            text([f"{guided.MENTOR}: We have not got to that. One thing at a time."]),
            note(f"For now: {gb['line']} GUIDE has your notes for this step.")]}
    if needs_case:
        if not case_id:
            return {"error": "No name loaded. Type a ticker first, or go to SCRN."}
        out = func(g, g.world.case(case_id))
    else:
        out = func(g, None)
    # Every step screen ends on where the book covers it and what to open to practise it.
    if fn in STEP_OF and "blocks" in out:
        out = dict(out, blocks=list(out["blocks"]) + [read_line(_step(STEP_OF[fn]))])
    # In practice the MD's prompt sits on top of every screen, so the next step is never
    # more than a glance away. GUIDE carries its own.
    if practice and fn != "GUIDE" and "blocks" in out:
        out = dict(out, blocks=[guide_block(g)] + list(out["blocks"]))
    # The first time a screen opens in practice he goes through it a section at a time,
    # and each section appears as he explains it (COACH's lesson in index.html).
    if (practice and "blocks" in out and not out.get("locked")
            and not guided.toured(g.career, fn)):
        ls = guided.lessons(fn, out["blocks"])
        if ls:
            out = dict(out, lessons=ls)
    return out


def fkeys(g) -> list[str]:
    """The function keys: in practice, only the screens he has brought in, the newest
    last (and never more than eight)."""
    if not getattr(g, "practice", False):
        return FKEYS
    fs = guided.screens_so_far(g.career)
    return fs[:1] + fs[1:][-7:]
