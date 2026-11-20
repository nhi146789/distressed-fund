"""Shared components.

Streamlit's own widgets are fine for input and poor for display: the data grid cannot
be styled, and metrics are plain. Everything here is hand-built HTML or Plotly, which
is where the control is. One rule throughout: numbers are monospaced, right-aligned and
tabular, so columns line up and the eye can scan down them.
"""
from __future__ import annotations

import html as _html
from typing import Callable, Iterable, Sequence

import pandas as pd
import plotly.graph_objects as go
import streamlit as st

from dashboard import theme as th

PLOT = {"displayModeBar": False}


def esc(s) -> str:
    return _html.escape(str(s))


# --------------------------------------------------------------------- headings
def section(title: str, eyebrow: str | None = None, note: str | None = None) -> None:
    bits = [f'<div class="sec">']
    if eyebrow:
        bits.append(f'<div class="sec-eyebrow">{esc(eyebrow)}</div>')
    bits.append(f'<div class="sec-row"><h3 class="sec-title">{esc(title)}</h3><span class="sec-rule"></span></div>')
    if note:
        bits.append(f'<div class="sec-note">{note}</div>')
    bits.append("</div>")
    st.markdown("".join(bits), unsafe_allow_html=True)


def chip(text: str, kind: str = "neutral") -> str:
    colour = {"good": th.GREEN, "bad": th.RED, "warn": th.AMBER,
              "accent": th.ACCENT, "neutral": th.MUTED}.get(kind, th.MUTED)
    return (f'<span class="chip" style="color:{colour};border-color:{colour}33;'
            f'background:{colour}14">{esc(text)}</span>')


# --------------------------------------------------------------------- KPI band
def kpi_band(items: Sequence[dict]) -> None:
    """A strip of headline figures. Each item: label, value, optional delta, kind, note."""
    cells = []
    for it in items:
        delta = ""
        if it.get("delta") is not None:
            k = it.get("kind", "neutral")
            c = {"good": th.GREEN, "bad": th.RED, "warn": th.AMBER}.get(k, th.MUTED)
            delta = f'<span class="kpi-delta" style="color:{c}">{esc(it["delta"])}</span>'
        note = f'<div class="kpi-note">{esc(it["note"])}</div>' if it.get("note") else ""
        cells.append(
            f'<div class="kpi"><div class="kpi-label">{esc(it["label"])}</div>'
            f'<div class="kpi-value">{esc(it["value"])}{delta}</div>{note}</div>')
    st.markdown(f'<div class="kpi-band">{"".join(cells)}</div>', unsafe_allow_html=True)


def meter(frac: float, colour: str, height: int = 10) -> str:
    frac = max(0.0, min(1.0, frac))
    return (f'<div class="meter" style="height:{height}px">'
            f'<i style="width:{frac * 100:.1f}%;background:{colour}"></i></div>')


# --------------------------------------------------------------------- tables
def table(rows: Iterable[dict], columns: Sequence[dict], zebra: bool = False,
          compact: bool = False) -> None:
    """A styled table with full control.

    Each column: {key, label, align ('l'|'r'|'c'), fmt (callable or format string),
    mono (bool), colour (callable returning a css colour), width}.
    """
    head = []
    for c in columns:
        a = {"l": "left", "r": "right", "c": "center"}[c.get("align", "l")]
        w = f'width:{c["width"]};' if c.get("width") else ""
        head.append(f'<th style="text-align:{a};{w}">{esc(c["label"])}</th>')
    body = []
    for r in rows:
        tds = []
        for c in columns:
            v = r.get(c["key"])
            f = c.get("fmt")
            if callable(f):
                txt = f(v, r) if f.__code__.co_argcount >= 2 else f(v)
            elif isinstance(f, str) and v is not None:
                txt = format(v, f)
            else:
                txt = "" if v is None else str(v)
            a = {"l": "left", "r": "right", "c": "center"}[c.get("align", "l")]
            cls = "num" if c.get("mono", c.get("align") == "r") else ""
            col = c.get("colour")
            style = f"color:{col(v, r)};" if callable(col) else ""
            raw = c.get("html", False)
            if c.get("nowrap"):
                style += "white-space:nowrap;"
            tds.append(f'<td class="{cls}" style="text-align:{a};{style}">'
                       f'{txt if raw else esc(txt)}</td>')
        body.append(f"<tr>{''.join(tds)}</tr>")
    st.markdown(
        f'<div class="tw"><table class="dt{" zebra" if zebra else ""}{" compact" if compact else ""}">'
        f'<thead><tr>{"".join(head)}</tr></thead><tbody>{"".join(body)}</tbody></table></div>',
        unsafe_allow_html=True)


def df_table(df: pd.DataFrame, fmts: dict[str, str] | None = None,
             colours: dict[str, Callable] | None = None, compact: bool = False) -> None:
    """Render a DataFrame through `table`, inferring alignment from dtype."""
    fmts, colours = fmts or {}, colours or {}
    cols = []
    for name in df.columns:
        numeric = pd.api.types.is_numeric_dtype(df[name])
        cols.append({"key": name, "label": name, "align": "r" if numeric else "l",
                     "fmt": fmts.get(name, ",.1f" if numeric else None),
                     "colour": colours.get(name)})
    table(df.to_dict("records"), cols, compact=compact)


# --------------------------------------------------------------------- charts
def style_fig(fig: go.Figure, height: int = 260, title: str | None = None,
              legend: bool = False, margin: tuple = (8, 12, 34, 8)) -> go.Figure:
    l, r, t, b = margin
    fig.update_layout(
        height=height, margin=dict(l=l, r=r, t=t if title else 10, b=b),
        template="plotly_dark" if th.T.base == "dark" else "plotly_white",
        paper_bgcolor="rgba(0,0,0,0)", plot_bgcolor="rgba(0,0,0,0)",
        font=dict(family=th.T.f_body.split(",")[0].strip("'"), size=12, color=th.MUTED),
        title=dict(text=title or "", font=dict(size=13, color=th.INK), x=0, xanchor="left"),
        showlegend=legend,
        legend=dict(orientation="h", y=-0.22, font=dict(size=11)),
        hoverlabel=dict(bgcolor=th.PANEL, bordercolor=th.LINE,
                        font=dict(family=th.T.f_mono.split(",")[0].strip("'"), size=11)))
    fig.update_xaxes(gridcolor=th.LINE, zerolinecolor=th.LINE, linecolor=th.LINE,
                     tickfont=dict(size=11))
    fig.update_yaxes(gridcolor=th.LINE, zerolinecolor=th.LINE, linecolor=th.LINE,
                     tickfont=dict(size=11))
    return fig


def _rgba(hex_colour: str, alpha: float) -> str:
    h = hex_colour.lstrip("#")
    r, g, b = int(h[0:2], 16), int(h[2:4], 16), int(h[4:6], 16)
    return f"rgba({r},{g},{b},{alpha})"


def area_line(x, y, colour: str | None = None, name: str = "", fill: bool = True,
              endpoint: bool = True, endpoint_label: str | None = None) -> list:
    """A line with a soft fill underneath and an emphasised last point."""
    colour = colour or th.ACCENT
    traces = [go.Scatter(x=list(x), y=list(y), name=name, mode="lines",
                         line=dict(color=colour, width=2.4, shape="spline", smoothing=0.4),
                         fill="tozeroy" if fill else None,
                         fillcolor=_rgba(colour, 0.14) if fill else None,
                         hovertemplate="%{x}: %{y:,.1f}<extra></extra>")]
    if endpoint and len(list(x)):
        traces.append(go.Scatter(
            x=[list(x)[-1]], y=[list(y)[-1]], mode="markers+text",
            marker=dict(size=9, color=colour, line=dict(width=2, color=th.BG)),
            text=[endpoint_label or f"{list(y)[-1]:,.0f}"], textposition="middle right",
            textfont=dict(color=colour, size=11), cliponaxis=False,
            showlegend=False, hoverinfo="skip"))
    return traces


def bar_recovery(wf: pd.DataFrame, height: int | None = None) -> go.Figure:
    body = wf[wf["claim"] != "Equity"]
    colours = [th.RED if f else (th.GREEN if r > 99.5 else th.AMBER)
               for f, r in zip(body["fulcrum"], body["recovery_pct"])]
    fig = go.Figure(go.Bar(x=body["recovery_pct"], y=body["claim"], orientation="h",
                           marker=dict(color=colours, line=dict(width=0)),
                           text=[f"{r:.0f}%" for r in body["recovery_pct"]],
                           textposition="outside", textfont=dict(size=11),
                           hovertemplate="%{y}: %{x:.1f}% recovery<extra></extra>"))
    style_fig(fig, height=height or (46 + 40 * len(body)), margin=(8, 44, 8, 8))
    fig.update_xaxes(range=[0, 118], title="Recovery, % of claim")
    fig.update_yaxes(autorange="reversed")
    return fig


def sankey(labels: list[str], colours: list[str], src: list[int], dst: list[int],
           val: list[float], link_colours: list[str] | None = None,
           height: int = 340, title: str | None = None) -> go.Figure:
    fig = go.Figure(go.Sankey(
        arrangement="snap",
        node=dict(label=labels, color=colours, pad=22, thickness=14,
                  line=dict(color=th.BG, width=1.0)),
        link=dict(source=src, target=dst, value=val,
                  color=link_colours or [_rgba(th.ACCENT, 0.22)] * len(val),
                  hovertemplate="%{source.label} → %{target.label}<br>$%{value:,.0f}M<extra></extra>")))
    style_fig(fig, height=height, title=title)
    fig.update_layout(font=dict(size=12, color=th.INK, family=th.T.f_body.split(",")[0].strip("'")))
    return fig


# --------------------------------------------------------------------- misc
def stat_rows(pairs: Sequence[tuple[str, str]], colour: Callable | None = None) -> None:
    rows = "".join(
        f'<tr><td class="sr-k">{esc(k)}</td>'
        f'<td class="sr-v num" style="color:{colour(k, v) if colour else "inherit"}">{esc(v)}</td></tr>'
        for k, v in pairs)
    st.markdown(f'<table class="statrows">{rows}</table>', unsafe_allow_html=True)


def callout(text: str, kind: str = "neutral", title: str | None = None) -> None:
    c = {"good": th.GREEN, "bad": th.RED, "warn": th.AMBER,
         "accent": th.ACCENT, "neutral": th.MUTED}.get(kind, th.MUTED)
    t = f'<div class="co-title" style="color:{c}">{esc(title)}</div>' if title else ""
    st.markdown(f'<div class="co" style="border-left-color:{c}">{t}<div>{text}</div></div>',
                unsafe_allow_html=True)
