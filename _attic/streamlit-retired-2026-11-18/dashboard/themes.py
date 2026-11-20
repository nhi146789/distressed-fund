"""Four design directions for the app.

Pick one by setting `theme:` in config/simulation.yaml, then restart. Streamlit reads
its own colours at startup, so the change needs a restart rather than a rerun.

Each preset carries two things: the Streamlit config block (which drives the native
widgets and the data grids) and the CSS tokens (which drive everything hand-built).
"""
from __future__ import annotations

from dataclasses import dataclass, field


@dataclass(frozen=True)
class Theme:
    key: str
    name: str
    blurb: str
    # Streamlit's own config, written to .streamlit/config.toml
    base: str                   # "dark" | "light"
    primary: str
    background: str
    secondary_background: str
    text: str
    st_font: str                # "sans serif" | "serif" | "monospace"
    # Fonts
    google: str                 # the Google Fonts URL fragment
    f_display: str
    f_body: str
    f_mono: str
    # Palette
    bg: str
    panel: str
    panel2: str
    ink: str
    mut: str
    line: str
    acc: str
    accink: str
    up: str
    dn: str
    warn: str
    # Character
    radius: str = "3px"
    display_weight: str = "600"
    display_transform: str = "none"
    display_spacing: str = ".02em"
    h1_size: str = "2.0rem"
    card_shadow: str = "none"
    rank_colors: tuple = ("#4f8fe8", "#6aa7f0", "#7d8ff0", "#c58be0", "#e08bb8")
    body_size: str = "14px"
    extra_css: str = ""


WAR_ROOM = Theme(
    key="war-room", name="War room",
    blurb="Near-black navy, amber accent, engraved serif headings. Reads like a restructuring "
          "war room at nine in the evening.",
    base="dark", primary="#e3a63a", background="#0e1520", secondary_background="#162131",
    text="#e8ebf0", st_font="sans serif",
    google="family=Cinzel:wght@600;700&family=IBM+Plex+Mono:wght@400;500&family=IBM+Plex+Sans:wght@400;500;600",
    f_display="'Cinzel', Georgia, serif", f_body="'IBM Plex Sans', system-ui, sans-serif",
    f_mono="'IBM Plex Mono', ui-monospace, monospace",
    bg="#0e1520", panel="#162131", panel2="#1b2838", ink="#e8ebf0", mut="#8fa0b5", line="#26364b",
    acc="#e3a63a", accink="#0e1520", up="#3fbf8a", dn="#e5675c", warn="#e9b050",
)

TERMINAL = Theme(
    key="terminal", name="Terminal",
    blurb="Pure black, monospace throughout, uppercase labels, tight rows. What the screens on a "
          "real credit desk actually look like.",
    base="dark", primary="#ffb000", background="#000000", secondary_background="#0b0b0b",
    text="#d8d8d2", st_font="monospace",
    google="family=IBM+Plex+Mono:wght@400;500;600;700",
    f_display="'IBM Plex Mono', ui-monospace, monospace",
    f_body="'IBM Plex Mono', ui-monospace, monospace",
    f_mono="'IBM Plex Mono', ui-monospace, monospace",
    bg="#000000", panel="#0b0b0b", panel2="#141414", ink="#d8d8d2", mut="#7d7d76", line="#2a2a26",
    acc="#ffb000", accink="#000000", up="#33cc66", dn="#ff4d3d", warn="#ffb000",
    radius="0px", display_weight="700", display_transform="uppercase", display_spacing=".10em",
    h1_size="1.5rem", body_size="13px",
    rank_colors=("#ffb000", "#e09500", "#b87800", "#8f5e00", "#6b4600"),
    extra_css="""
    h1,h2,h3{font-family:var(--fd)!important}
    h1::before{content:"▌ ";color:var(--acc)}
    td,th{padding-top:3px!important;padding-bottom:3px!important}
    .card{border-left:2px solid var(--acc)}
    .block-container{padding-top:1.2rem}
    """,
)

RESEARCH = Theme(
    key="research", name="Research note",
    blurb="Cool paper white, navy ink, a single slate-blue accent. Looks like a sell-side credit "
          "note. Quiet, studious, easy on the eyes for long reading.",
    base="light", primary="#2d5673", background="#fbfcfd", secondary_background="#eef2f6",
    text="#16212e", st_font="serif",
    google="family=Libre+Franklin:wght@500;600;700&family=Source+Serif+4:opsz,wght@8..60,400;8..60,600"
           "&family=IBM+Plex+Mono:wght@400;500",
    f_display="'Libre Franklin', system-ui, sans-serif",
    f_body="'Source Serif 4', Georgia, serif",
    f_mono="'IBM Plex Mono', ui-monospace, monospace",
    bg="#fbfcfd", panel="#ffffff", panel2="#eef2f6", ink="#16212e", mut="#5d6b7a", line="#d4dde5",
    acc="#2d5673", accink="#ffffff", up="#1d7a4f", dn="#a8322a", warn="#8a5a08",
    radius="2px", display_weight="700", display_spacing="-.01em", h1_size="1.9rem",
    card_shadow="0 1px 2px rgba(22,33,46,.06)", body_size="15px",
    rank_colors=("#2d5673", "#467291", "#6d8fab", "#9b8bb0", "#b08ba0"),
    extra_css="""
    .story,.item p{font-size:1.02rem;line-height:1.65}
    .docq{background:#f5f0e6;border-left-color:#c9b896}
    h1,h2,h3{letter-spacing:-.01em}
    .card{border-color:#dde5ec}
    """,
)

SLATE = Theme(
    key="slate", name="Slate",
    blurb="Soft charcoal, generous spacing, one indigo accent, no serif anywhere. The calmest of "
          "the four and the most like a modern analytics product.",
    base="dark", primary="#7c8cf8", background="#14161c", secondary_background="#1c1f28",
    text="#e4e6ec", st_font="sans serif",
    google="family=Figtree:wght@400;500;600;700&family=JetBrains+Mono:wght@400;500",
    f_display="'Figtree', system-ui, sans-serif", f_body="'Figtree', system-ui, sans-serif",
    f_mono="'JetBrains Mono', ui-monospace, monospace",
    bg="#14161c", panel="#1c1f28", panel2="#242836", ink="#e4e6ec", mut="#9398a8", line="#2e3342",
    acc="#7c8cf8", accink="#14161c", up="#4ad295", dn="#f2706a", warn="#f0b45e",
    radius="10px", display_weight="700", display_spacing="-.015em", h1_size="2.1rem",
    card_shadow="0 2px 10px rgba(0,0,0,.22)", body_size="14.5px",
    rank_colors=("#7c8cf8", "#8f9cf9", "#a79ef7", "#c39bf0", "#e39ad4"),
    extra_css="""
    .card{padding:18px 20px}
    .block-container{padding-top:2.4rem}
    .lbl{font-size:12px;letter-spacing:.12em}
    td,th{padding-top:9px!important;padding-bottom:9px!important}
    """,
)

THEMES = {t.key: t for t in (WAR_ROOM, TERMINAL, RESEARCH, SLATE)}
DEFAULT = "war-room"


def get(key: str | None) -> Theme:
    return THEMES.get((key or DEFAULT).strip().lower(), THEMES[DEFAULT])


def config_toml(t: Theme) -> str:
    return (f"[theme]\nbase = \"{t.base}\"\nprimaryColor = \"{t.primary}\"\n"
            f"backgroundColor = \"{t.background}\"\nsecondaryBackgroundColor = \"{t.secondary_background}\"\n"
            f"textColor = \"{t.text}\"\nfont = \"{t.st_font}\"\n\n"
            f"[browser]\ngatherUsageStats = false\n")
