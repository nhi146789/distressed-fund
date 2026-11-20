"""Look and feel.

The design direction is chosen in config/simulation.yaml:

    theme: war-room      # war-room | terminal | research | slate

Streamlit reads its own colours at startup, so switching needs a restart. `run.command`
writes .streamlit/config.toml from the chosen theme before launching, so a restart is
all it takes. The constants below (GOLD, GREEN, LINE and so on) are resolved from the
same theme at import, so every hand-built component follows automatically.
"""
from __future__ import annotations

from pathlib import Path

import streamlit as st
import yaml

from dashboard.themes import THEMES, Theme, config_toml, get

ROOT = Path(__file__).resolve().parents[1]


def _chosen_key() -> str:
    try:
        with open(ROOT / "config" / "simulation.yaml") as f:
            return (yaml.safe_load(f) or {}).get("theme", "war-room")
    except Exception:
        return "war-room"


T: Theme = get(_chosen_key())

# Backwards-compatible names used throughout the pages.
GOLD = T.acc
ACCENT = T.acc
ACCENT_INK = T.accink
GREEN = T.up
AMBER = T.warn
RED = T.dn
MUTED = T.mut
PANEL = T.panel
PANEL2 = T.panel2
LINE = T.line
BG = T.bg
INK = T.ink
STATE_COLOR = {"PERFORMING": GREEN, "WATCHLIST": AMBER, "DISTRESSED": RED}
RANK_COLOR = dict(enumerate(T.rank_colors, start=1))


def css(t: Theme = T) -> str:
    return f"""
<style>
@import url('https://fonts.googleapis.com/css2?{t.google}&display=swap');
:root {{
  --bg:{t.bg}; --panel:{t.panel}; --panel2:{t.panel2}; --ink:{t.ink}; --mut:{t.mut};
  --line:{t.line}; --acc:{t.acc}; --accink:{t.accink}; --up:{t.up}; --dn:{t.dn}; --warn:{t.warn};
  --r:{t.radius};
  --fd:{t.f_display}; --fb:{t.f_body}; --fm:{t.f_mono};
}}
html, body, .stApp {{ font-size:{t.body_size}; }}
body, .stApp {{ font-family: var(--fb); }}
h1, h2, h3, h4 {{
  font-family: var(--fd) !important;
  font-weight: {t.display_weight};
  letter-spacing: {t.display_spacing};
  text-transform: {t.display_transform};
}}
h1 {{ font-size: {t.h1_size} !important; }}
.mono, [data-testid="stMetricValue"] {{ font-family: var(--fm) !important; }}
.block-container {{ padding-top: 2rem; max-width: 1340px; }}

.badge {{ display:inline-block; padding:2px 10px; border-radius:var(--r); font-size:.78rem;
  font-weight:600; letter-spacing:.06em; border:1px solid; }}
.card {{ background:var(--panel); border:1px solid var(--line); border-radius:var(--r);
  padding:14px 16px; box-shadow:{t.card_shadow}; }}
.card h4 {{ margin:0 0 4px 0; font-family:var(--fd); font-size:1.02rem; }}
.muted {{ color:var(--mut); }}
.stars {{ color:var(--acc); letter-spacing:.1em; }}
.bar {{ height:10px; background:var(--bg); border:1px solid var(--line); border-radius:2px;
  overflow:hidden; min-width:80px; }}
.bar > i {{ display:block; height:100%; }}
.weather {{ border-left:4px solid var(--acc); padding:10px 14px; background:var(--panel);
  border-radius:0 var(--r) var(--r) 0; }}
.crier {{ border-bottom:1px solid var(--line); padding:7px 0; font-size:.92rem; }}
.tag {{ font-family:var(--fm); font-size:.72rem; padding:1px 6px; border:1px solid var(--line);
  border-radius:2px; margin-right:8px; color:var(--mut); }}
.story {{ max-width:70ch; line-height:1.6; }}
.locked {{ color:var(--mut); font-size:.9rem; padding:3px 0; }}
.reveal-good {{ border-left:4px solid var(--up); padding:8px 14px; background:var(--panel);
  border-radius:0 var(--r) var(--r) 0; }}
.reveal-bad {{ border-left:4px solid var(--dn); padding:8px 14px; background:var(--panel);
  border-radius:0 var(--r) var(--r) 0; }}
.lbl {{ font-family:var(--fd); font-weight:600; font-size:13px; letter-spacing:.09em;
  text-transform:uppercase; color:var(--mut); }}
.docq {{ font-family:var(--fm); font-size:.82rem; background:var(--panel2); padding:8px 10px;
  border-left:3px solid var(--line); margin:6px 0; max-width:78ch; overflow-wrap:anywhere; }}
.note {{ border-left:3px solid var(--acc); padding:2px 10px; margin:6px 0 4px; max-width:78ch; }}
.item {{ padding:10px 0; border-bottom:1px solid var(--line); }}
.item .src {{ font-family:var(--fm); font-size:12px; color:var(--mut); }}
.item h4 {{ margin:2px 0; font-size:15px; }}

/* ---------- components ---------- */
.sec {{ margin: 22px 0 10px; }}
.sec-eyebrow {{ font-family:var(--fd); font-size:11.5px; letter-spacing:.14em; text-transform:uppercase;
  color:var(--acc); margin-bottom:3px; }}
.sec-row {{ display:flex; align-items:center; gap:14px; }}
.sec-title {{ margin:0 !important; font-size:1.15rem !important; white-space:nowrap; }}
.sec-rule {{ flex:1; height:1px; background:var(--line); }}
.sec-note {{ color:var(--mut); font-size:.88rem; margin-top:5px; max-width:78ch; }}

.chip {{ display:inline-block; font-family:var(--fd); font-weight:600; font-size:11px;
  letter-spacing:.07em; text-transform:uppercase; padding:2px 8px; border:1px solid;
  border-radius:calc(var(--r) - 1px); white-space:nowrap; }}

.kpi-band {{ display:flex; flex-wrap:wrap; gap:0; border:1px solid var(--line);
  border-radius:var(--r); background:var(--panel); overflow:hidden; margin:4px 0 14px; }}
.kpi {{ flex:1 1 0; min-width:150px; padding:13px 18px; border-right:1px solid var(--line); }}
.kpi:last-child {{ border-right:0; }}
.kpi-label {{ font-family:var(--fd); font-size:11px; letter-spacing:.12em; text-transform:uppercase;
  color:var(--mut); margin-bottom:5px; }}
.kpi-value {{ font-family:var(--fm); font-size:1.42rem; line-height:1.15; color:var(--ink);
  font-variant-numeric:tabular-nums; display:flex; align-items:baseline; gap:8px; }}
.kpi-delta {{ font-size:.82rem; font-weight:500; }}
.kpi-note {{ color:var(--mut); font-size:.78rem; margin-top:4px; }}

.meter {{ background:var(--bg); border:1px solid var(--line); border-radius:2px; overflow:hidden; }}
.meter > i {{ display:block; height:100%; }}

.tw {{ overflow-x:auto; border:1px solid var(--line); border-radius:var(--r); background:var(--panel); }}
table.dt {{ width:100%; border-collapse:collapse; font-size:.9rem; }}
table.dt th {{ font-family:var(--fd); font-size:11px; letter-spacing:.1em; text-transform:uppercase;
  color:var(--mut); font-weight:600; padding:10px 14px; border-bottom:1px solid var(--line);
  white-space:nowrap; background:var(--panel2); }}
table.dt td {{ padding:9px 14px; border-bottom:1px solid var(--line); color:var(--ink); }}
table.dt tbody tr:last-child td {{ border-bottom:0; }}
table.dt tbody tr:hover td {{ background:var(--panel2); }}
table.dt td.num {{ font-family:var(--fm); font-variant-numeric:tabular-nums; }}
table.dt.compact td {{ padding:6px 12px; }}
table.dt.compact th {{ padding:7px 12px; }}
table.dt.zebra tbody tr:nth-child(even) td {{ background:var(--panel2); }}

table.statrows {{ width:100%; border-collapse:collapse; }}
table.statrows td {{ padding:6px 0; border-bottom:1px solid var(--line); font-size:.9rem; }}
table.statrows tr:last-child td {{ border-bottom:0; }}
.sr-k {{ color:var(--mut); }}
.sr-v {{ text-align:right; font-variant-numeric:tabular-nums; }}

.co {{ border-left:3px solid; padding:9px 14px; background:var(--panel); margin:8px 0;
  border-radius:0 var(--r) var(--r) 0; }}
.co-title {{ font-family:var(--fd); font-size:11.5px; letter-spacing:.1em; text-transform:uppercase;
  margin-bottom:3px; }}

/* ---------- Streamlit's own widgets ---------- */
[data-testid="stMetric"] {{ background:var(--panel); border:1px solid var(--line);
  border-radius:var(--r); padding:11px 14px; }}
[data-testid="stMetricLabel"] p {{ font-family:var(--fd) !important; font-size:11px !important;
  letter-spacing:.12em; text-transform:uppercase; color:var(--mut) !important; }}
[data-testid="stMetricValue"] {{ font-size:1.32rem !important; font-variant-numeric:tabular-nums; }}
.stTabs [data-baseweb="tab-list"] {{ gap:2px; border-bottom:1px solid var(--line); }}
.stTabs [data-baseweb="tab"] {{ font-family:var(--fd); font-weight:600; letter-spacing:.04em;
  font-size:.88rem; }}
[data-testid="stExpander"] {{ border:1px solid var(--line) !important; border-radius:var(--r) !important;
  background:var(--panel); }}
hr {{ border-color:var(--line) !important; }}
[data-testid="stSidebar"] {{ border-right:1px solid var(--line); }}
.stButton button {{ font-family:var(--fd); font-weight:600; letter-spacing:.03em; }}
{t.extra_css}
</style>
"""


def inject() -> None:
    st.markdown(css(), unsafe_allow_html=True)


def badge(state: str) -> str:
    c = STATE_COLOR.get(state, MUTED)
    return f'<span class="badge" style="color:{c};border-color:{c}">{state}</span>'


def bar(frac: float, color: str) -> str:
    frac = max(0.0, min(1.0, frac))
    return f'<div class="bar"><i style="width:{frac * 100:.0f}%;background:{color}"></i></div>'


def stars(n: int) -> str:
    n = max(1, min(5, n))
    return f'<span class="stars">{"★" * n}{"☆" * (5 - n)}</span>'


def sync_config(key: str | None = None) -> str:
    """Write .streamlit/config.toml for the chosen theme. Called by run.command before launch."""
    t = get(key or _chosen_key())
    p = ROOT / ".streamlit"
    p.mkdir(exist_ok=True)
    (p / "config.toml").write_text(config_toml(t))
    return t.name


def available() -> list[tuple[str, str, str]]:
    return [(t.key, t.name, t.blurb) for t in THEMES.values()]
