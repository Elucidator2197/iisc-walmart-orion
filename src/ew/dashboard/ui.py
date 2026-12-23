"""Look of the dashboard: colours, CSS, and small HTML builders (tiles, cards, chips, bars, scrolling tables). Pure functions that return strings; the pages put them in st.markdown(..., unsafe_allow_html=True).

HTML is written without blank lines and without leading spaces, so that Markdown never turns it into a code block."""

from __future__ import annotations

import html
from typing import Dict, Iterable, List, Optional, Sequence

import numpy as np

NAVY, TEAL, ORANGE = "#0B1F3A", "#0E7490", "#C2410C"
INK, MUTED, LINE, PAGE, CARD = "#111827", "#6B7280", "#E5E7EB", "#F3F4F6", "#FFFFFF"
MONO = 'ui-monospace, "SF Mono", Menlo, Consolas, monospace'
NA = "not available"

CHIP = [("#E0F2FE", "#075985"), ("#EDE9FE", "#5B21B6"), ("#FCE7F3", "#9D174D"), ("#E0E7FF", "#3730A3"),
        ("#DCFCE7", "#166534"), ("#FEF9C3", "#713F12"), ("#CFFAFE", "#155E75"), ("#E5E7EB", "#374151")]

GROUP_WORDS = {"cpu_kernel": "CPU and kernel", "memory": "Memory", "disk_space": "Disk space", "disk_health": "Disk health", "restarts_uptime": "Restarts and uptime",
               "app_crash_perf": "App crashes and performance", "orion_winlog": "Orion events and Windows log", "battery": "Battery", "network": "Network",
               "drivers": "Driver errors and changes", "gpu": "Graphics card", "top_processes": "Top processes", "PROFILE": "PC profile (model, role, age)",
               "PRESENCE": "Installed software and drivers", "HISTORY": "Ticket history"}

CSS = f"""
<style>
html, body, [data-testid="stAppViewContainer"], .stApp {{ background: {PAGE}; color: {INK}; }}
[data-testid="stHeader"], [data-testid="stToolbar"], [data-testid="stSidebar"], [data-testid="collapsedControl"], footer, #MainMenu {{ display: none !important; }}
.block-container {{ padding: 0 2rem 3rem 2rem !important; max-width: 1560px; }}
h1, h2, h3, h4 {{ color: {INK}; letter-spacing: -0.01em; }}
.topbar {{ background: {NAVY}; margin: 0 -2rem 1.2rem -2rem; padding: 0 2rem; display: flex; align-items: center; gap: 2rem; height: 54px; }}
.topbar .brand {{ color: #fff; font-weight: 650; font-size: 1.05rem; margin-right: 1rem; white-space: nowrap; }}
.topbar .brand span {{ color: #67E8F9; }}
.topbar a {{ color: #CBD5E1 !important; text-decoration: none !important; font-size: 0.92rem; padding: 0.95rem 0.1rem; border-bottom: 3px solid transparent; white-space: nowrap; }}
.topbar a:hover {{ color: #fff !important; }}
.topbar a.on {{ color: #fff !important; border-bottom-color: #22D3EE; font-weight: 600; }}
.topbar .tag {{ margin-left: auto; color: #94A3B8; font-size: 0.78rem; white-space: nowrap; }}
.card {{ background: {CARD}; border: 1px solid {LINE}; border-radius: 10px; padding: 1rem 1.15rem; margin-bottom: 1rem; }}
.card h4 {{ margin: 0 0 0.65rem 0; font-size: 0.95rem; font-weight: 650; }}
.card .sub {{ color: {MUTED}; font-size: 0.8rem; margin-top: 0.4rem; }}
.tiles {{ display: grid; grid-template-columns: repeat(auto-fit, minmax(190px, 1fr)); gap: 0.8rem; margin-bottom: 1rem; }}
.tile {{ background: {CARD}; border: 1px solid {LINE}; border-radius: 10px; padding: 0.8rem 1rem; border-top: 3px solid {TEAL}; }}
.tile.flag {{ border-top-color: {ORANGE}; }}
.tile .lab {{ color: {MUTED}; font-size: 0.76rem; text-transform: uppercase; letter-spacing: 0.04em; }}
.tile .val {{ font-family: {MONO}; font-size: 1.6rem; font-weight: 600; margin-top: 0.15rem; }}
.tile .sub {{ color: {MUTED}; font-size: 0.78rem; margin-top: 0.1rem; }}
.num, .mono {{ font-family: {MONO}; font-variant-numeric: tabular-nums; }}
.scroll {{ overflow-x: auto; max-width: 100%; }}
table.t {{ border-collapse: collapse; width: 100%; font-size: 0.86rem; }}
table.t th {{ text-align: left; color: {MUTED}; font-weight: 600; font-size: 0.74rem; text-transform: uppercase; letter-spacing: 0.03em; border-bottom: 1px solid {LINE}; padding: 0.45rem 0.7rem; white-space: nowrap; }}
table.t td {{ border-bottom: 1px solid #F1F5F9; padding: 0.42rem 0.7rem; white-space: nowrap; vertical-align: middle; }}
table.t tr:hover td {{ background: #F8FAFC; }}
table.t td.r, table.t th.r {{ text-align: right; }}
.chip {{ display: inline-block; padding: 0.12rem 0.55rem; border-radius: 999px; font-size: 0.78rem; font-weight: 600; }}
.pill {{ display: inline-block; padding: 0.1rem 0.5rem; border-radius: 6px; font-size: 0.74rem; font-weight: 600; background: #E6F4F8; color: {TEAL}; }}
.pill.flag {{ background: #FDEBDD; color: {ORANGE}; }}
.pill.grey {{ background: #EEF0F3; color: #4B5563; }}
.bar {{ display: inline-block; vertical-align: middle; width: 90px; height: 8px; background: #E5E7EB; border-radius: 4px; margin-right: 0.5rem; overflow: hidden; }}
.bar i {{ display: block; height: 100%; background: {TEAL}; }}
.bar.flag i {{ background: {ORANGE}; }}
.bigbar {{ display: flex; align-items: center; gap: 0.7rem; margin: 0.32rem 0; font-size: 0.86rem; }}
.bigbar .n {{ width: 190px; flex: none; }}
.bigbar .b {{ flex: 1; height: 12px; background: #E5E7EB; border-radius: 6px; overflow: hidden; }}
.bigbar .b i {{ display: block; height: 100%; background: #94A3B8; }}
.bigbar.hit .b i {{ background: {TEAL}; }}
.bigbar .v {{ width: 220px; flex: none; text-align: right; }}
a.open {{ color: {TEAL} !important; font-weight: 600; text-decoration: none !important; }}
a.open:hover {{ text-decoration: underline !important; }}
a.lnk {{ color: {TEAL} !important; text-decoration: none !important; }}
.muted {{ color: {MUTED}; }}
.na {{ color: {MUTED}; font-style: italic; }}
.note {{ background: #FFF7ED; border: 1px solid #FED7AA; color: #7C2D12; border-radius: 8px; padding: 0.55rem 0.8rem; font-size: 0.82rem; margin-bottom: 0.8rem; }}
.info {{ background: #ECFEFF; border: 1px solid #A5F3FC; color: #155E75; border-radius: 8px; padding: 0.55rem 0.8rem; font-size: 0.82rem; margin-bottom: 0.8rem; }}
.hdr {{ display: flex; flex-wrap: wrap; gap: 1.6rem; align-items: baseline; }}
.hdr .k {{ color: {MUTED}; font-size: 0.74rem; text-transform: uppercase; letter-spacing: 0.04em; display: block; }}
.hdr .v {{ font-size: 1.05rem; font-weight: 600; }}
[data-testid="stTabs"] button[role="tab"] {{ font-weight: 600; }}
[data-testid="stTabs"] [aria-selected="true"] {{ color: {TEAL}; }}
div[data-baseweb="select"] > div, .stNumberInput input {{ background: #fff; }}
</style>
"""


def esc(x) -> str:
    return html.escape("" if x is None else str(x), quote=True)


def num(x, d: int = 0) -> str:
    if x is None or (isinstance(x, float) and np.isnan(x)):
        return f'<span class="na">{NA}</span>'
    return f'<span class="num">{x:,.{d}f}</span>'


def n_(x, d: int = 0) -> str:
    """Plain text number with thousands separators (no HTML)."""
    if x is None or (isinstance(x, float) and np.isnan(x)):
        return NA
    return f"{x:,.{d}f}"


def pct(p, signif: bool = True) -> str:
    """A chance or share as text: more digits for small values."""
    if p is None or (isinstance(p, float) and np.isnan(p)):
        return NA
    v = float(p) * 100
    if v >= 10:
        return f"{v:.0f}%"
    if v >= 1:
        return f"{v:.1f}%"
    if v >= 0.01:
        return f"{v:.2f}%"
    return "<0.01%" if v > 0 else "0%"


def chip(i: int, labels: Sequence[str]) -> str:
    if i is None or i < 0:
        return '<span class="na">none</span>'
    bg, fg = CHIP[i % len(CHIP)]
    return f'<span class="chip" style="background:{bg};color:{fg}">{esc(labels[i])}</span>'


def bar(p: float, hi: float = 1.0, flag: bool = False) -> str:
    w = 0 if hi <= 0 or p is None or np.isnan(p) else max(0.0, min(1.0, p / hi)) * 100
    return f'<span class="bar{" flag" if flag else ""}"><i style="width:{w:.1f}%"></i></span>'


def tile(label: str, value: str, sub: str = "", flag: bool = False) -> str:
    return f'<div class="tile{" flag" if flag else ""}"><div class="lab">{esc(label)}</div><div class="val">{value}</div><div class="sub">{sub}</div></div>'


def tiles(items: Iterable[str]) -> str:
    return f'<div class="tiles">{"".join(items)}</div>'


def card(title: str, body: str, sub: str = "") -> str:
    s = f'<div class="sub">{sub}</div>' if sub else ""
    t = f"<h4>{esc(title)}</h4>" if title else ""
    return f'<div class="card">{t}{body}{s}</div>'


def table(headers: Sequence[str], rows: Sequence[Sequence[str]], right: Sequence[int] = ()) -> str:
    """Rows are lists of ready HTML cells. Wide tables scroll inside their card."""
    right = set(right)
    th = "".join(f'<th class="{"r" if j in right else ""}">{esc(h)}</th>' for j, h in enumerate(headers))
    body = "".join("<tr>" + "".join(f'<td class="{"r" if j in right else ""}">{c}</td>' for j, c in enumerate(r)) + "</tr>" for r in rows)
    return f'<div class="scroll"><table class="t"><thead><tr>{th}</tr></thead><tbody>{body}</tbody></table></div>'


def hbars(items: Sequence[Dict], hi: Optional[float] = None) -> str:
    """Horizontal bars: items = [{name, value, text, hit(bool)}]."""
    hi = hi if hi else max([i["value"] for i in items if i["value"] is not None and not np.isnan(i["value"])] + [1e-12])
    out = []
    for it in items:
        v = it["value"]
        w = 0 if v is None or np.isnan(v) else max(0, min(1, v / hi)) * 100
        out.append(f'<div class="bigbar{" hit" if it.get("hit") else ""}"><div class="n">{it["name"]}</div><div class="b"><i style="width:{w:.1f}%"></i></div><div class="v mono">{it["text"]}</div></div>')
    return "".join(out)


def link(text: str, **params) -> str:
    q = "&".join(f"{k}={esc(v)}" for k, v in params.items())
    return f'<a class="open" href="?{q}" target="_self">{text}</a>'


def navbar(page: str, pages: Sequence[Dict], keep: Dict[str, str]) -> str:
    q = "".join(f"&{k}={esc(v)}" for k, v in keep.items() if v)
    links = "".join(f'<a class="{"on" if p["key"] == page else ""}" href="?page={p["key"]}{q}" target="_self">{esc(p["title"])}</a>' for p in pages)
    return f'<div class="topbar"><div class="brand">Orion <span>Early Warning</span></div>{links}<div class="tag">local · view only · validation weeks W22-W36</div></div>'


def plain_reason(meaning: str, value, fleet, yes_no: bool, inp: str = "") -> str:
    """One reason in plain words: what it is, this PC's value, and the typical (fleet median) value."""
    try:
        v, f = float(value), float(fleet)
    except (TypeError, ValueError):
        return esc(meaning)
    if yes_no:
        if v >= 0.5:
            return f"{esc(meaning)} — this PC has it; {f:.0%} of PCs do"
        return f"{esc(meaning)} — this PC does not; {f:.0%} of PCs do"
    if inp.startswith("hx_days_since") and f >= 365:
        return f"{esc(meaning)}: {v:,.0f} days (typical PC: no ticket in the past year)"
    return f"{esc(meaning)}: {v:,.4g} (typical PC: {f:,.4g})"
