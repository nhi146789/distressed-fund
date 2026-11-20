"""The filings: a 10-K and three 10-Qs per case, written the way filings are written.

The reason this module exists, in one sentence: handing an analyst a clean table of
three years of EBITDA is not the job, and a game that does it is teaching the easy half.

The job starts with a document. Numbers arrive inside prose that is arguing a case, in
statements with subtotals that do not match the ones you want, and in footnotes where
the uncomfortable facts are kept. The analyst's first act is extraction — pulling the
figures out and into a model, deciding what each one means on the way. Nothing in the
earlier version of this application asked for that, so the hardest and most transferable
skill in credit was the one skill it did not exercise.

So: four documents per name. The annual report gives the full year. The three quarterly
reports give the first three quarters. **No document gives the fourth quarter**, because
no company files one — it is the year less the nine months, and deriving it is the first
thing anyone does when they want to know how a year actually ended. The run-rate the
fourth quarter implies is usually the number the full-year headline is hiding.

Everything here is rendered from the engine. `tests/test_filing.py` reads the rendered
documents back, parses the figures out of them, and asserts they tie to the case data to
the penny — so the filing can never drift from the thing it reports on.
"""
from __future__ import annotations

from dataclasses import dataclass, field

from situations.model import Situation
from situations.reporting import Quarter, quarters, segments

# Filings are presented in millions here. Real ones are usually in thousands; the
# difference is a units question, not a skill, and millions keeps the statements
# readable at terminal width.
UNITS = "$ in millions, except per share amounts"


# --------------------------------------------------------------------------- blocks
@dataclass
class Table:
    columns: list[str]
    rows: list[tuple]           # (label, indent, bold, rule_above, values...)
    note: str = ""


@dataclass
class Section:
    heading: str
    paragraphs: list[str] = field(default_factory=list)
    tables: list[Table] = field(default_factory=list)
    order: list[str] = field(default_factory=list)   # "p" / "t" interleaving


@dataclass
class Document:
    key: str                    # "10K" | "10Q3" ...
    form: str                   # "10-K"
    title: str                  # "Annual report for the fiscal year ended 31 March 2027"
    period: str                 # "FY27"
    company: str
    ticker: str
    sections: list[Section]


def _m(v: float | None, dp: int = 1) -> str:
    """A figure as a filing prints it: negatives in parentheses, blanks as a dash."""
    if v is None:
        return "—"
    if abs(v) < 0.05:
        return "—"
    s = f"{abs(v):,.{dp}f}"
    return f"({s})" if v < 0 else s


def _pct(a: float, b: float) -> str:
    if not b:
        return "n/m"
    ch = (a / b - 1) * 100
    if abs(ch) > 999:
        return "n/m"
    return f"{ch:+.1f}%"


# --------------------------------------------------------------------------- statements
def _income_rows(cols: list[tuple[str, object]], change: bool) -> list[tuple]:
    """Statement of operations. `cols` is a list of (label, period-like object)."""
    def g(o, f):
        return getattr(o, f, 0.0)

    rows = []
    def row(label, field, indent=0, bold=False, rule=False, neg=False):
        vals = [(-g(o, field) if neg else g(o, field)) for _, o in cols]
        if change and len(vals) >= 2:
            vals = vals + [_pct(vals[0], vals[1])]
        rows.append((label, indent, bold, rule) + tuple(vals))

    row("Net revenue", "revenue", bold=True)
    row("Cost of revenue", "cogs", indent=1, neg=True)
    rows.append(("Gross profit", 0, True, True) + tuple(
        [g(o, "revenue") - g(o, "cogs") for _, o in cols]
        + ([_pct(g(cols[0][1], "revenue") - g(cols[0][1], "cogs"),
                 g(cols[1][1], "revenue") - g(cols[1][1], "cogs"))] if change and len(cols) >= 2 else [])))
    row("Selling, general and administrative", "sga", indent=1, neg=True)
    row("Depreciation and amortisation", "da", indent=1, neg=True)
    rows.append(("Operating income", 0, True, True) + tuple(
        [g(o, "revenue") - g(o, "cogs") - g(o, "sga") - g(o, "da") for _, o in cols]
        + ([""] if change and len(cols) >= 2 else [])))
    row("Interest expense, net", "interest", indent=1, neg=True)
    rows.append(("Income (loss) before income taxes", 0, False, False) + tuple(
        [g(o, "revenue") - g(o, "cogs") - g(o, "sga") - g(o, "da") - g(o, "interest")
         for _, o in cols] + ([""] if change and len(cols) >= 2 else [])))
    return rows


def _statement_of_operations(cols, change=True) -> Table:
    heads = [c[0] for c in cols] + (["Change"] if change and len(cols) >= 2 else [])
    return Table(columns=heads, rows=_income_rows(cols, change),
                 note="Amounts may not sum due to rounding.")


def _non_gaap(period, label: str) -> Table:
    """Management's reconciliation to adjusted EBITDA.

    Printed exactly as a company prints it: starting from a statutory number and adding
    things back one at a time, each with a name that sounds reasonable. The filing does
    not tell you which of them are real. That judgement is the exercise.
    """
    rows = []
    rows.append(("Operating income", 0, False, False, period.revenue - period.cogs
                 - period.sga - period.da))
    rows.append(("Depreciation and amortisation", 1, False, False, period.da))
    rows.append(("EBITDA", 0, True, True, period.ebitda))
    for name, amt, _legit in period.addbacks:
        rows.append((name, 1, False, False, amt))
    rows.append(("Adjusted EBITDA", 0, True, True, period.adjusted_ebitda))
    return Table(columns=[label], rows=rows,
                 note="Adjusted EBITDA is a non-GAAP measure. It is not a substitute for any "
                      "GAAP measure and the basis of calculation may differ from that used by "
                      "other companies.")


def _balance_sheet(s: Situation) -> Table:
    cur, pri = s.years[-1], s.years[-2]
    # A drawn revolver is a liability, not a line in the liquidity note. Leaving it out
    # understated debt on 37 of the 54 names and put the filing at odds with the workbook
    # the drills hand over, which has always shown term debt plus the draw.
    term = s.total_debt
    revolver = float(s.abl_drawn or 0.0)
    debt = term + revolver
    rows = [
        ("Cash and cash equivalents", 1, False, False, cur.cash, pri.cash),
        ("Accounts receivable, net", 1, False, False, cur.receivables, pri.receivables),
        ("Inventory", 1, False, False, cur.inventory, pri.inventory),
        ("Total current assets", 0, True, True,
         cur.cash + cur.receivables + cur.inventory, pri.cash + pri.receivables + pri.inventory),
        ("Property, plant and equipment, net", 1, False, False, cur.ppe, pri.ppe),
        ("Goodwill and intangible assets", 1, False, False, cur.intangibles, pri.intangibles),
        ("Operating lease right-of-use assets", 1, False, False,
         cur.lease_liability * 0.94, pri.lease_liability * 0.94),
        ("Total assets", 0, True, True,
         cur.cash + cur.receivables + cur.inventory + cur.ppe + cur.intangibles
         + cur.lease_liability * 0.94,
         pri.cash + pri.receivables + pri.inventory + pri.ppe + pri.intangibles
         + pri.lease_liability * 0.94),
        ("Accounts payable", 1, False, False, cur.payables, pri.payables),
    ]
    if revolver > 0:
        rows.append(("Revolving credit facility", 1, False, False, revolver, revolver))
    rows += [
        ("Current portion of long-term debt", 1, False, False,
         sum(t.amount for t in s.tranches if t.months_to_maturity <= 12), 0.0),
        ("Long-term debt, net of current portion", 1, False, False,
         term - sum(t.amount for t in s.tranches if t.months_to_maturity <= 12), None),
        ("Operating lease liabilities", 1, False, False, cur.lease_liability, pri.lease_liability),
        ("Total liabilities", 0, True, True,
         cur.payables + debt + cur.lease_liability,
         pri.payables + debt + pri.lease_liability),
    ]
    return Table(columns=["At period end", "Prior year"], rows=rows,
                 note="Long-term debt is shown at principal outstanding. See Note 4.")


def _cash_flow(s: Situation) -> Table:
    cols = [(y.label, y) for y in s.years[::-1]]
    rows = []

    def row(label, fn, indent=0, bold=False, rule=False):
        rows.append((label, indent, bold, rule) + tuple(fn(o) for _, o in cols))

    row("Net income (loss)", lambda y: y.net_income)
    row("Depreciation and amortisation", lambda y: y.da, indent=1)
    row("Changes in operating assets and liabilities", lambda y: -y.delta_nwc, indent=1)
    row("Net cash provided by operating activities", lambda y: y.cfo, bold=True, rule=True)
    row("Capital expenditure", lambda y: -y.capex, indent=1)
    row("Net cash used in investing activities", lambda y: -y.capex, bold=True, rule=True)
    row("Free cash flow (non-GAAP)", lambda y: y.fcf, bold=True, rule=True)
    return Table(columns=[c[0] for c in cols], rows=rows)


# --------------------------------------------------------------------------- notes
def _segment_note(s: Situation) -> Table:
    segs, corp = segments(s)
    rows = []
    for x in segs:
        rows.append((x.name, 1, False, False, x.revenue, x.ebitda, x.capex))
    rows.append(("Total reportable segments", 0, True, True,
                 sum(x.revenue for x in segs), sum(x.ebitda for x in segs),
                 sum(x.capex for x in segs)))
    rows.append(("Corporate and unallocated", 1, False, False, 0.0, -corp, 0.0))
    rows.append(("Consolidated", 0, True, True, s.years[-1].revenue, s.years[-1].ebitda,
                 s.years[-1].capex))
    return Table(columns=["Revenue", "Segment EBITDA", "Capital expenditure"], rows=rows,
                 note="Segment EBITDA excludes corporate costs that are not allocated to the "
                      "reportable segments. The chief operating decision maker evaluates "
                      "performance on this basis.")


def _debt_note(s: Situation) -> Table:
    rows = []
    for t in s.tranches:
        rows.append((f"{t.name} ({t.coupon}), due {t.maturity}", 1, False, False, t.amount))
    rows.append(("Total principal outstanding", 0, True, True, s.total_debt))
    rows.append(("Less current portion", 1, False, False,
                 -sum(t.amount for t in s.tranches if t.months_to_maturity <= 12)))
    rows.append(("Long-term debt", 0, True, True,
                 s.total_debt - sum(t.amount for t in s.tranches if t.months_to_maturity <= 12)))
    return Table(columns=["At period end"], rows=rows)


def _lease_note(s: Situation) -> Table:
    y = s.years[-1]
    rows = [("Operating lease cost for the period", 1, False, False, y.rent),
            ("Operating lease liabilities recognised", 1, False, False, y.lease_liability),
            ("Weighted average remaining lease term (years)", 1, False, False,
             round(y.lease_liability / y.rent, 1) if y.rent else 0.0)]
    return Table(columns=["At period end"], rows=rows,
                 note="Lease liabilities are measured at the present value of remaining "
                      "payments. Certain renewal options are not included in the measurement "
                      "where exercise is not reasonably certain.")


# --------------------------------------------------------------------------- prose
def _mdna_overview(s: Situation) -> list[str]:
    cur, pri = s.years[-1], s.years[-2]
    rev_ch = (cur.revenue / pri.revenue - 1) * 100 if pri.revenue else 0.0
    adj_ch = (cur.adjusted_ebitda / pri.adjusted_ebitda - 1) * 100 if pri.adjusted_ebitda else 0.0
    rep_ch = (cur.ebitda / pri.ebitda - 1) * 100 if pri.ebitda else 0.0

    # Management's voice: true statements, chosen and ordered to flatter. Every figure
    # below is the real one from the engine. The spin is in which figure leads.
    direction = "declined" if rev_ch < 0 else "increased"
    lead = (f"Net revenue of ${cur.revenue:,.1f} million {direction} "
            f"{abs(rev_ch):.1f}% compared with the prior year.")
    if adj_ch > rep_ch:
        spin = (f"Adjusted EBITDA of ${cur.adjusted_ebitda:,.1f} million "
                f"{'declined' if adj_ch < 0 else 'improved'} {abs(adj_ch):.1f}%, "
                f"reflecting the benefit of our cost actions and the exclusion of items "
                f"management does not consider indicative of ongoing operating performance.")
    else:
        spin = (f"Adjusted EBITDA was ${cur.adjusted_ebitda:,.1f} million.")
    ni = (f"a net loss of ${abs(cur.net_income):,.1f} million" if cur.net_income < 0
          else f"net income of ${cur.net_income:,.1f} million")
    oi = (f"an operating loss of ${abs(cur.ebit):,.1f} million" if cur.ebit < 0
          else f"operating income of ${cur.ebit:,.1f} million")
    gaap = f"On a GAAP basis we reported {oi} and {ni}."
    return [lead + " " + spin, gaap,
            (f"We continue to evaluate opportunities to strengthen the balance sheet and "
             f"extend our maturity profile, including liability management transactions, "
             f"asset sales and other strategic alternatives. There can be no assurance that "
             f"any such transaction will be completed on acceptable terms or at all.")]


def _liquidity_prose(s: Situation) -> list[str]:
    y = s.years[-1]
    avail = max(0.0, s.abl_commitment - s.abl_drawn)
    near = sorted(s.tranches, key=lambda t: t.months_to_maturity)[0]
    out = [
        (f"At period end we had cash and cash equivalents of ${y.cash:,.1f} million and "
         f"${avail:,.1f} million of availability under our asset-based revolving credit "
         f"facility, for total liquidity of ${y.cash + avail:,.1f} million. "
         f"${s.abl_drawn:,.1f} million was drawn under the facility."),
        (f"Cash provided by operating activities was ${y.cfo:,.1f} million and capital "
         f"expenditure was ${y.capex:,.1f} million, giving free cash flow of "
         f"${y.fcf:,.1f} million."),
        (f"Our nearest maturity is the {near.name}, due {near.maturity}. "
         f"Total principal outstanding was ${s.total_debt:,.1f} million."),
    ]
    if s.docs.maintenance_covenant:
        out.append(f"The credit agreement contains a financial maintenance covenant: "
                   f"{s.docs.maintenance_covenant} We were in compliance at period end.")
    else:
        out.append("The credit agreement does not contain a financial maintenance covenant "
                   "applicable to the term facilities.")
    if y.factoring:
        out.append(f"We sell certain receivables under a programme that qualifies for "
                   f"derecognition. ${y.factoring:,.1f} million of receivables had been sold "
                   f"and remained outstanding at period end. Amounts sold are not reflected "
                   f"in accounts receivable on the balance sheet.")
    return out


def _risk_factors(s: Situation) -> list[str]:
    names = {
        "secular decline": "Demand for our products may continue to decline on a structural "
                           "basis, and our efforts to offset that decline may not succeed.",
        "competitive dynamic": "We face intense competition, including from participants with "
                               "greater financial resources and lower cost structures.",
        "cyclicality": "Our results are sensitive to the economic cycle and to conditions in "
                       "the end markets we serve, which are outside our control.",
        "regulation": "Changes in law or regulation could affect how we operate, what we may "
                      "charge, or the cost of compliance.",
        "customer concentration": "A small number of customers account for a substantial share "
                                  "of revenue. The loss of any of them would be material.",
        "product concentration": "A limited range of products accounts for a substantial share "
                                 "of revenue.",
        "fad or fashion": "Consumer preferences may shift away from our products, and we may "
                          "fail to anticipate that shift.",
        "commodity exposure": "Input costs are volatile and we may be unable to pass increases "
                              "through to customers on a timely basis.",
    }
    out = []
    for key, score in sorted(s.risk_flags.items(), key=lambda kv: -kv[1])[:4]:
        out.append(names.get(key.strip().lower(), f"{key}."))
    out.append("Our substantial indebtedness could adversely affect our financial condition "
               "and prevent us from fulfilling our obligations.")
    out.append("The agreements governing our indebtedness permit us to incur additional "
               "debt and to transfer assets in certain circumstances, which could adversely "
               "affect existing holders.")
    return out


# --------------------------------------------------------------------------- documents
def _fy_label(s: Situation) -> str:
    """The most recent period as a filing would head its column: FY27."""
    lab = s.years[-1].label
    if lab.startswith("LTM"):
        digits = "".join(c for c in lab if c.isdigit())
        return f"FY{digits[-2:]}" if len(digits) >= 2 else "FY"
    return lab


def annual_report(s: Situation) -> Document:
    qs = quarters(s)
    cols = [(y.label if not y.label.startswith("LTM") else _fy_label(s), y)
            for y in s.years[::-1]]
    secs = [
        Section("Item 1. Business", [s.business.strip()] if s.business else []),
        Section("Item 1A. Risk factors", _risk_factors(s)),
        Section("Item 7. Management's discussion and analysis", _mdna_overview(s),
                [_statement_of_operations(cols)]),
        Section("Reconciliation of net income to adjusted EBITDA",
                ["The following table reconciles operating income to EBITDA and adjusted "
                 "EBITDA for the periods presented."],
                [_non_gaap(s.years[-1], _fy_label(s)),
                 _non_gaap(s.years[-2], s.years[-2].label)]),
        Section("Liquidity and capital resources", _liquidity_prose(s)),
        Section("Item 8. Consolidated balance sheets", [], [_balance_sheet(s)]),
        Section("Item 8. Consolidated statements of cash flows", [], [_cash_flow(s)]),
        Section("Note 2. Segment information",
                ["We manage the business through the reportable segments below."],
                [_segment_note(s)]),
        Section("Note 4. Long-term debt", [], [_debt_note(s)]),
        Section("Note 5. Leases", [], [_lease_note(s)]),
        Section("Note 9. Subsequent events", _subsequent(s)),
    ]
    return Document(key="10K", form="10-K",
                    title=f"Annual report for the fiscal year ended {s.years[-1].label.replace('LTM ', '')}",
                    period=_fy_label(s), company=s.name, ticker=s.id, sections=secs)


def quarterly_report(s: Situation, q_index: int) -> Document:
    """A 10-Q for quarter 1, 2 or 3, with the prior-year comparative and year to date."""
    qs = quarters(s)
    cur = [q for q in qs if q.fy == 0]
    pri = [q for q in qs if q.fy == -1]
    q, ql = cur[q_index - 1], pri[q_index - 1]
    ytd = _aggregate(cur[:q_index], f"{q_index * 3} months ended {q.period_end}")
    ytdl = _aggregate(pri[:q_index], f"{q_index * 3} months ended {ql.period_end}")

    cols = [(f"Q{q_index} {q.period_end}", q), (f"Q{q_index} {ql.period_end}", ql),
            (f"YTD {q.period_end}", ytd), (f"YTD {ql.period_end}", ytdl)]
    secs = [
        Section("Item 2. Management's discussion and analysis", _q_prose(s, q, ql, ytd, ytdl),
                [_statement_of_operations(cols, change=False)]),
        Section("Reconciliation to adjusted EBITDA", [],
                [_non_gaap(q, f"Q{q_index} {q.period_end}"),
                 _non_gaap(ytd, f"YTD {q.period_end}")]),
        Section("Liquidity", [
            f"Cash and cash equivalents were ${q.cash:,.1f} million at {q.period_end}. "
            f"Availability under the revolving credit facility was "
            f"${max(0.0, s.abl_commitment - s.abl_drawn):,.1f} million.",
            f"Accounts receivable were ${q.receivables:,.1f} million and inventory was "
            f"${q.inventory:,.1f} million at the end of the quarter."]),
    ]
    return Document(key=f"10Q{q_index}", form="10-Q",
                    title=f"Quarterly report for the quarter ended {q.period_end}",
                    period=q.label, company=s.name, ticker=s.id, sections=secs)


@dataclass
class _Agg:
    """A year-to-date total, shaped like a Quarter so the statement renderer is shared."""
    label: str
    revenue: float
    cogs: float
    sga: float
    da: float
    interest: float
    ebitda: float
    addbacks: list
    cash: float = 0.0

    @property
    def adjusted_ebitda(self) -> float:
        return self.ebitda + sum(a[1] for a in self.addbacks)


def _aggregate(qs: list[Quarter], label: str) -> _Agg:
    merged: dict[str, list[float]] = {}
    for q in qs:
        for name, amt, legit in q.addbacks:
            if name in merged:
                merged[name][0] += amt
            else:
                merged[name] = [amt, legit]
    return _Agg(label=label,
                revenue=sum(q.revenue for q in qs), cogs=sum(q.cogs for q in qs),
                sga=sum(q.sga for q in qs), da=sum(q.da for q in qs),
                interest=sum(q.interest for q in qs),
                ebitda=sum(q.ebitda for q in qs),
                addbacks=[(k, round(v[0], 1), v[1]) for k, v in merged.items()],
                cash=qs[-1].cash if qs else 0.0)


def _q_prose(s: Situation, q: Quarter, ql: Quarter, ytd, ytdl) -> list[str]:
    rev = (q.revenue / ql.revenue - 1) * 100 if ql.revenue else 0.0
    return [
        (f"Net revenue for the quarter was ${q.revenue:,.1f} million, "
         f"{'down' if rev < 0 else 'up'} {abs(rev):.1f}% against the same quarter last "
         f"year. Adjusted EBITDA was ${q.adjusted_ebitda:,.1f} million compared with "
         f"${ql.adjusted_ebitda:,.1f} million."),
        (f"Year to date, net revenue was ${ytd.revenue:,.1f} million and adjusted EBITDA "
         f"was ${ytd.adjusted_ebitda:,.1f} million."),
        ("Management continues to focus on cost discipline and working capital. "
         "The comparisons above exclude items set out in the reconciliation below."),
    ]


def _subsequent(s: Situation) -> list[str]:
    recent = sorted([n for n in s.news if n.day <= 0], key=lambda n: n.day)[-2:]
    out = [f"{n.source}: {n.headline}. {n.body.strip()[:280]}" for n in recent]
    return out or ["None."]


def documents(s: Situation) -> list[Document]:
    """Everything a filer would have on the wire, most recent first."""
    return [annual_report(s)] + [quarterly_report(s, i) for i in (3, 2, 1)]


def document(s: Situation, key: str) -> Document:
    key = key.upper()
    for d in documents(s):
        if d.key == key:
            return d
    return annual_report(s)


# --------------------------------------------------------------------------- text render
def render_text(d: Document, width: int = 96) -> str:
    """The document as plain text, for export and for reading outside the game."""
    out: list[str] = []
    out.append("=" * width)
    out.append(f"{d.form}   {d.company} ({d.ticker})")
    out.append(d.title)
    out.append(UNITS)
    out.append("=" * width)
    for sec in d.sections:
        out.append("")
        out.append(sec.heading.upper())
        out.append("-" * len(sec.heading))
        for p in sec.paragraphs:
            if not p:
                continue
            out.append("")
            out.extend(_wrap(p, width))
        for t in sec.tables:
            out.append("")
            out.extend(_table_text(t, width))
            if t.note:
                out.append("")
                out.extend(_wrap(t.note, width, indent="  "))
    out.append("")
    return "\n".join(out)


def _wrap(text: str, width: int, indent: str = "") -> list[str]:
    words, line, out = text.split(), "", []
    for w in words:
        if len(line) + len(w) + 1 > width - len(indent):
            out.append(indent + line)
            line = w
        else:
            line = f"{line} {w}".strip()
    if line:
        out.append(indent + line)
    return out


def _table_text(t: Table, width: int) -> list[str]:
    label_w = 46
    colw = 14
    out = [" " * label_w + "".join(c[:colw].rjust(colw) for c in t.columns)]
    out.append("-" * min(width, label_w + colw * len(t.columns)))
    for r in t.rows:
        label, indent, bold, rule = r[0], r[1], r[2], r[3]
        vals = r[4:]
        if rule:
            out.append(" " * label_w + "".join("-" * (colw - 2) + "  " for _ in vals))
        txt = ("  " * indent) + label
        cells = "".join((v if isinstance(v, str) else _m(v)).rjust(colw) for v in vals)
        out.append(txt[:label_w].ljust(label_w) + cells)
    return out
