"""Shared dashboard layer: data access, design system (CSS + components) and chart styling."""

import html
import json
import sys
from pathlib import Path

import altair as alt
import pandas as pd
import streamlit as st

ROOT = Path(__file__).resolve().parents[2]   # app/dashboard/common.py -> project root
for _p in (ROOT, ROOT / "src"):
    if str(_p) not in sys.path:
        sys.path.insert(0, str(_p))

from orion_ew.common import config as C  # noqa: E402
from orion_ew.serving import version as _version  # noqa: E402
_SERVING = _version.apply()   # SERVING_VERSION: v5 (models/v5, reports/v5) or v4 (artifacts/)

PAGES = {}

NAVY = "#0B1F3A"
BLUE = "#2563EB"
SLATE = "#64748B"
INK = "#0F172A"
LINE = "#E2E8F0"
TIER_COLORS = {"High": "#EA580C", "Elevated": "#D97706", "Known problem": "#7C3AED", "Normal": "#16A34A",
               "Critical": "#DC2626"}   # "Critical" is no longer a tier (D2); kept as the alarm red used by charts
TIER_TINTS = {"High": "#FFEDD5", "Elevated": "#FEF3C7", "Known problem": "#EDE9FE", "Normal": "#DCFCE7",
              "Critical": "#FEE2E2"}
STATUS_COLORS = {"No ticket": "#2563EB", "Open ticket": "#7C3AED", "Recent ticket": "#64748B",
                 "Earlier ticket": "#94A3B8"}
PALETTE = ["#2563EB", "#0EA5E9", "#14B8A6", "#8B5CF6", "#F59E0B", "#EF4444", "#64748B", "#22C55E",
           "#EC4899", "#A16207"]

CSS = """
<style>
@import url('https://fonts.googleapis.com/css2?family=Inter:wght@400;500;600;700;800&display=swap');
html, body, .stApp, [class*="css"], .stMarkdown, button, input, textarea, select {
  font-family: 'Inter', -apple-system, BlinkMacSystemFont, 'Segoe UI', Roboto, sans-serif; }
.block-container { padding-top: 1.4rem; padding-bottom: 3rem; max-width: 1500px; }
#MainMenu, footer, [data-testid="stDecoration"] { visibility: hidden; height: 0; }
header[data-testid="stHeader"] { background: transparent; }

section[data-testid="stSidebar"] { background: linear-gradient(180deg, #0B1F3A 0%, #102B52 100%); }
section[data-testid="stSidebar"] * { color: #CBD5E1; }
section[data-testid="stSidebar"] a { border-radius: 8px; }
section[data-testid="stSidebar"] a:hover { background: rgba(255,255,255,0.06); }
section[data-testid="stSidebar"] a[aria-current="page"],
section[data-testid="stSidebar"] [data-testid*="NavLink"][aria-current="page"] {
  background: rgba(59,130,246,0.22) !important; }
section[data-testid="stSidebar"] a[aria-current="page"] * { color: #FFFFFF !important; font-weight: 600; }
.brand { display: flex; gap: .7rem; align-items: center; padding: .2rem 0 1.1rem 0;
  border-bottom: 1px solid rgba(255,255,255,.08); margin-bottom: .8rem; }
.brand-mark { width: 38px; height: 38px; border-radius: 10px; display: grid; place-items: center;
  background: linear-gradient(135deg, #3B82F6, #06B6D4); color: #fff !important; font-weight: 800;
  font-size: 1.05rem; box-shadow: 0 6px 16px rgba(37,99,235,.35); }
.brand-name { color: #FFFFFF !important; font-weight: 750; font-size: 1.02rem; letter-spacing: -.01em; }
.brand-tag { color: #94A3B8 !important; font-size: .74rem; }
.nav-section { font-size: .66rem !important; letter-spacing: .12em; text-transform: uppercase;
  color: #64748B !important; font-weight: 700; margin: .9rem 0 .25rem .2rem; }
.side-meta { margin-top: 1.4rem; padding: .8rem .85rem; border-radius: 10px;
  background: rgba(255,255,255,.05); border: 1px solid rgba(255,255,255,.07); font-size: .76rem; }
.side-meta b { color: #E2E8F0 !important; font-weight: 600; }
.side-meta div { display: flex; justify-content: space-between; padding: .16rem 0; }
section[data-testid="stSidebar"] [data-testid="stSidebarContent"] { background: transparent; }
section[data-testid="stSidebar"] button { background: rgba(255,255,255,.06) !important;
  border: 1px solid rgba(255,255,255,.14) !important; }
section[data-testid="stSidebar"] button:hover { background: rgba(255,255,255,.12) !important; }
section[data-testid="stSidebar"] button * { color: #E2E8F0 !important; }

.page-header { display: flex; justify-content: space-between; align-items: flex-end; gap: .8rem 1.5rem;
  flex-wrap: wrap; padding-bottom: .9rem; margin-bottom: 1.1rem; border-bottom: 1px solid #E2E8F0; }
.page-header > div:first-child { flex: 1 1 460px; min-width: 0; }
.page-eyebrow { font-size: .72rem; font-weight: 700; letter-spacing: .12em; text-transform: uppercase;
  color: #2563EB; margin-bottom: .2rem; }
.page-title { font-size: 1.7rem; font-weight: 800; color: #0F172A; letter-spacing: -.025em; margin: 0;
  line-height: 1.15; }
.page-sub { color: #64748B; font-size: .92rem; margin-top: .3rem; }
.chips { display: flex; gap: .45rem; flex-wrap: wrap; justify-content: flex-end; }
.chip { display: inline-flex; align-items: center; gap: .35rem; padding: .3rem .72rem; border-radius: 999px;
  background: #FFFFFF; border: 1px solid #E2E8F0; color: #334155; font-size: .75rem; font-weight: 600;
  white-space: nowrap; }
.chip .dot { width: 7px; height: 7px; border-radius: 50%; background: #22C55E; display: inline-block; }

.kpi { background: #FFFFFF; border: 1px solid #E2E8F0; border-radius: 14px; padding: 1rem 1.1rem .95rem;
  box-shadow: 0 1px 2px rgba(15,23,42,.04), 0 4px 14px rgba(15,23,42,.03); position: relative;
  overflow: hidden; min-height: 118px; }
.kpi::before { content: ""; position: absolute; left: 0; top: 0; bottom: 0; width: 4px; background: var(--accent); }
.kpi-label { font-size: .7rem; font-weight: 700; letter-spacing: .08em; text-transform: uppercase; color: #64748B;
  white-space: nowrap; overflow: hidden; text-overflow: ellipsis; }
.kpi-value { font-size: clamp(1.25rem, 2vw, 1.9rem); font-weight: 800; color: #0F172A; letter-spacing: -.03em;
  margin-top: .3rem; line-height: 1.05; white-space: nowrap; overflow: hidden; text-overflow: ellipsis; }
.kpi-sub { font-size: .79rem; color: #64748B; margin-top: .4rem; }
.kpi-sub b { color: #0F172A; }

.section-title { font-size: 1rem; font-weight: 700; color: #0F172A; margin: 0; letter-spacing: -.01em; }
.section-sub { font-size: .8rem; color: #64748B; margin: .15rem 0 .7rem; }
/* Only containers whose own content starts with a section title are styled as cards. */
div[data-testid="stVerticalBlockBorderWrapper"]:has(> div > div[data-testid="stVerticalBlock"] >
  div[data-testid="stElementContainer"] > div[data-testid="stMarkdown"] .section-title) {
  background: #FFFFFF; border-radius: 14px !important; border: 1px solid #E2E8F0 !important;
  padding: 1rem 1.15rem !important;
  box-shadow: 0 1px 2px rgba(15,23,42,.04), 0 4px 14px rgba(15,23,42,.03); }

.badge { display: inline-block; padding: .2rem .62rem; border-radius: 999px; font-size: .72rem;
  font-weight: 700; letter-spacing: .02em; }
.hero { background: radial-gradient(1200px 300px at 0% 0%, #1D4ED8 0%, #0B1F3A 55%); color: #fff;
  border-radius: 16px; padding: 1.35rem 1.5rem; min-height: 214px; box-shadow: 0 10px 30px rgba(11,31,58,.25); }
.hero * { color: #E2E8F0; }
.hero-host { font-size: 1.6rem; font-weight: 800; color: #FFFFFF !important; letter-spacing: -.02em; }
.hero-meta { font-size: .85rem; color: #93C5FD !important; margin-top: .15rem; }
.hero-grid { display: grid; grid-template-columns: repeat(4, minmax(0, 1fr)); gap: .9rem; margin-top: 1.1rem; }
.hero-k { font-size: .66rem; letter-spacing: .1em; text-transform: uppercase; color: #93C5FD !important; font-weight: 700; }
.hero-v { font-size: 1.02rem; font-weight: 700; color: #FFFFFF !important; margin-top: .15rem; }

.insight { border-radius: 12px; padding: .95rem 1.05rem; background: #F8FAFC; border: 1px solid #E2E8F0;
  margin-bottom: .7rem; }
.insight-k { font-size: .68rem; letter-spacing: .1em; text-transform: uppercase; color: #64748B; font-weight: 700; }
.insight-v { font-size: 1rem; font-weight: 700; color: #0F172A; margin-top: .2rem; }
.insight-s { font-size: .8rem; color: #475569; margin-top: .25rem; line-height: 1.45; }
.action { border-radius: 12px; padding: .9rem 1.05rem; background: linear-gradient(90deg, #EFF6FF, #F0F9FF);
  border: 1px solid #BFDBFE; color: #1E3A8A; font-size: .88rem; font-weight: 600; }
.driver { display: grid; grid-template-columns: 1.4fr 1fr; gap: .6rem; align-items: center;
  padding: .55rem 0; border-bottom: 1px dashed #E2E8F0; }
.driver:last-child { border-bottom: 0; }
.driver-name { font-weight: 650; color: #0F172A; font-size: .88rem; }
.driver-note { color: #64748B; font-size: .76rem; }
.bar { height: 8px; background: #EEF2F7; border-radius: 999px; overflow: hidden; }
.bar > span { display: block; height: 100%; border-radius: 999px; }
.pill { display: inline-block; margin: 0 .3rem .35rem 0; padding: .22rem .6rem; border-radius: 8px;
  background: #F1F5F9; border: 1px solid #E2E8F0; color: #334155; font-size: .76rem; font-weight: 600; }
.muted { color: #64748B; font-size: .8rem; }
.callout { border-left: 3px solid #2563EB; background: #F8FAFC; padding: .7rem .9rem; border-radius: 0 10px 10px 0;
  color: #334155; font-size: .84rem; line-height: 1.5; }
div[data-testid="stTabs"] button p { font-weight: 600; }
div[data-testid="stDataFrame"] { border-radius: 10px; }
.gauge-wrap { display: flex; flex-direction: column; align-items: center; justify-content: center;
  background: #FFFFFF; border: 1px solid #E2E8F0; border-radius: 16px; min-height: 214px; padding: 1rem; }
.gauge { width: 150px; height: 150px; border-radius: 50%; display: grid; place-items: center; }
.gauge-inner { width: 116px; height: 116px; border-radius: 50%; background: #FFFFFF; display: flex;
  flex-direction: column; align-items: center; justify-content: center; box-shadow: inset 0 0 0 1px #EEF2F7; }
.gauge-val { font-size: 2rem; font-weight: 800; letter-spacing: -.03em; color: #0F172A; line-height: 1; }
.gauge-lab { font-size: .66rem; letter-spacing: .08em; text-transform: uppercase; color: #64748B;
  font-weight: 700; margin-top: .3rem; text-align: center; }
.gauge-foot { margin-top: .7rem; font-size: .78rem; color: #475569; text-align: center; }
.cause { display: grid; grid-template-columns: 1.3fr 2fr 52px; gap: .7rem; align-items: center; padding: .42rem 0; }
.cause-name { font-weight: 650; color: #0F172A; font-size: .87rem; }
.cause-pct { font-weight: 700; color: #0F172A; font-size: .85rem; text-align: right; }
.ref { border: 1px solid #E2E8F0; border-radius: 12px; padding: .75rem .9rem; margin-bottom: .55rem; background: #FFFFFF; }
.ref-top { display: flex; justify-content: space-between; gap: .6rem; align-items: baseline; }
.ref-id { font-weight: 750; color: #1D4ED8; font-size: .86rem; letter-spacing: .01em; }
.ref-meta { color: #64748B; font-size: .74rem; }
.ref-title { color: #0F172A; font-size: .84rem; font-weight: 600; margin-top: .25rem; }
.ref-fix { color: #334155; font-size: .8rem; margin-top: .35rem; padding: .45rem .6rem; background: #F0FDF4;
  border-left: 3px solid #16A34A; border-radius: 0 8px 8px 0; line-height: 1.45; }
</style>
"""


# ---------------------------------------------------------------- data access
def _mtime(path):
    return path.stat().st_mtime if path.exists() else 0.0


def artifacts_ready():
    needed = [C.ALERTS, C.MODEL_CARD, C.PATTERNS, C.TRIAGE, C.KG_CASES, C.KG_EDGES, C.POPULATION]
    return all(p.exists() for p in needed)


@st.cache_data(show_spinner=False)
def _alerts(_m):
    df = pd.read_parquet(C.ALERTS)
    df["symptoms"] = df["symptoms"].apply(list)
    df["symptom_ids"] = df["symptom_ids"].apply(list)
    df["risk_pct"] = df["risk"] * 100
    df["risk_any_pct"] = df["risk_any"] * 100
    return df


def alerts():
    return _alerts(_mtime(C.ALERTS))


@st.cache_data(show_spinner=False)
def _triage(_m):
    df = pd.read_parquet(C.TRIAGE)
    for c in ("text_hw", "telemetry_risk", "fused_risk"):
        df[c + "_pct"] = df[c] * 100
    if "dup_group_size" not in df:   # triage file written before B5
        df["dup_group"], df["dup_group_size"] = df["number"], 1
    return df


def triage():
    return _triage(_mtime(C.TRIAGE))


@st.cache_data(show_spinner=False)
def _patterns(_m):
    return pd.read_parquet(C.PATTERNS)


def patterns():
    return _patterns(_mtime(C.PATTERNS))


@st.cache_data(show_spinner=False)
def _json(path_str, _m):
    with open(path_str) as f:
        return json.load(f)


def model_card():
    return _json(str(C.MODEL_CARD), _mtime(C.MODEL_CARD))


def population():
    return _json(str(C.POPULATION), _mtime(C.POPULATION))


def run_log():
    return _json(str(C.RUN_LOG), _mtime(C.RUN_LOG)) if C.RUN_LOG.exists() else {}


def tuning(name):
    path = C.TUNING_OUT / f"{name}_results.json"
    return _json(str(path), _mtime(path)) if path.exists() else None


@st.cache_data(show_spinner=False)
def _kg_edges(_m):
    return pd.read_parquet(C.KG_EDGES)


def kg_edges():
    return _kg_edges(_mtime(C.KG_EDGES))


@st.cache_resource(show_spinner=False)
def _telemetry(_m):
    return pd.read_parquet(C.TELEMETRY)


def device_telemetry(host):
    tel = _telemetry(_mtime(C.TELEMETRY))
    return tel[tel["host"] == host]


@st.cache_resource(show_spinner=False)
def _incidents(_m):
    cols = ["number", "host", "opened_at", "state", "priority", "category", "subcategory",
            "short_description", "issue_type", "resolution", "close_code", "assignment_group"]
    return pd.read_parquet(C.INCIDENTS, columns=cols)


def device_incidents(host):
    inc = _incidents(_mtime(C.INCIDENTS))
    return inc[inc["host"] == host].sort_values("opened_at", ascending=False)


@st.cache_resource(show_spinner=False)
def _explainer(_m):
    from orion_ew.explain import graph as G
    return G.Explainer.load()


def explainer():
    return _explainer(_mtime(C.PATTERNS))


@st.cache_resource(show_spinner=False)
def _graph(_m):
    from orion_ew.explain import graph as G
    return G.load_graph()


def knowledge_graph():
    return _graph(_mtime(C.GRAPH))


def clear_caches():
    st.cache_data.clear()
    st.cache_resource.clear()


# ---------------------------------------------------------------- components
def esc(x):
    return html.escape("" if x is None else str(x))


def inject_css():
    st.markdown(CSS, unsafe_allow_html=True)


def page_header(eyebrow, title, subtitle, chips=()):
    chip_html = "".join(f'<span class="chip">{c}</span>' for c in chips)
    st.markdown(f"""
<div class="page-header">
  <div><div class="page-eyebrow">{esc(eyebrow)}</div><div class="page-title">{esc(title)}</div>
  <div class="page-sub">{esc(subtitle)}</div></div>
  <div class="chips">{chip_html}</div>
</div>""", unsafe_allow_html=True)


def live_chip(text):
    return f'<span class="dot"></span>{esc(text)}'


def kpi(label, value, sub="", accent=BLUE):
    return (f'<div class="kpi" style="--accent:{accent}"><div class="kpi-label">{esc(label)}</div>'
            f'<div class="kpi-value">{esc(value)}</div><div class="kpi-sub">{sub}</div></div>')


def kpi_row(items):
    cols = st.columns(len(items), gap="small")
    for col, item in zip(cols, items):
        col.markdown(kpi(*item), unsafe_allow_html=True)


def section(title, sub=""):
    st.markdown(f'<div class="section-title">{esc(title)}</div>'
                + (f'<div class="section-sub">{esc(sub)}</div>' if sub else '<div style="height:.5rem"></div>'),
                unsafe_allow_html=True)


def badge(tier, text=None):
    color = TIER_COLORS.get(tier, SLATE)
    tint = TIER_TINTS.get(tier, "#F1F5F9")
    return f'<span class="badge" style="background:{tint};color:{color}">{esc(text or tier)}</span>'


def pills(items):
    return "".join(f'<span class="pill">{esc(i)}</span>' for i in items) or '<span class="muted">None</span>'


def callout(text):
    st.markdown(f'<div class="callout">{text}</div>', unsafe_allow_html=True)


def gauge(value, tier, label="health risk", foot=""):
    color = TIER_COLORS.get(tier, BLUE)
    deg = max(0.0, min(1.0, float(value))) * 360
    return (f'<div class="gauge-wrap"><div class="gauge" style="background: conic-gradient({color} 0deg '
            f'{deg:.1f}deg, #EEF2F7 {deg:.1f}deg 360deg)"><div class="gauge-inner"><div class="gauge-val">'
            f'{value * 100:.0f}%</div><div class="gauge-lab">{esc(label)}</div></div></div>'
            f'<div class="gauge-foot">{foot}</div></div>')


def pct(x, digits=0):
    return "-" if x is None or pd.isna(x) else f"{x * 100:.{digits}f}%"


def num(x, digits=0):
    return "-" if x is None or pd.isna(x) else f"{x:,.{digits}f}"


def causes_panel(top3_json, note):
    """Top-3 likely root causes with confidence bars."""
    top3 = json.loads(top3_json or "[]")
    if not top3:
        st.markdown('<span class="muted">Root-cause memory not built yet - run the pipeline.</span>',
                    unsafe_allow_html=True)
        return
    colors = ["#2563EB", "#60A5FA", "#BFDBFE"]
    rows = "".join(f'<div class="cause"><div class="cause-name">{esc(c)}</div><div class="bar"><span style="width:'
                   f'{p * 100:.0f}%;background:{colors[i]}"></span></div><div class="cause-pct">{p * 100:.0f}%</div></div>'
                   for i, (c, p) in enumerate(top3))
    st.markdown(rows, unsafe_allow_html=True)
    if note:
        st.markdown(f'<div class="muted" style="margin-top:.6rem">{note}</div>', unsafe_allow_html=True)


def references_panel(refs_json):
    """Past incidents to refer to, with how each was fixed."""
    refs = json.loads(refs_json or "[]")
    if not refs:
        st.markdown('<span class="muted">No similar past incident found.</span>', unsafe_allow_html=True)
    for r in refs:
        st.markdown(f"""<div class="ref"><div class="ref-top"><span class="ref-id">{esc(r['incident'])}</span>
<span class="ref-meta">{esc(r['date'])} · {esc(r['device'])} · match score {r['similarity']:.2f}</span></div>
<div class="ref-title">{esc(r['title'])}</div>
<div class="ref-fix"><b>Fixed by:</b> {esc(r['fix'] or r['root_cause'])}</div></div>""", unsafe_allow_html=True)


# ---------------------------------------------------------------- charts
def show(chart, height=None):
    if height:
        chart = chart.properties(height=height)
    chart = (chart.configure(font="Inter, -apple-system, Segoe UI, Roboto, sans-serif", background="transparent")
             .configure_view(strokeWidth=0)
             .configure_axis(labelColor="#475569", titleColor="#334155", gridColor="#EEF2F7",
                             domainColor="#CBD5E1", tickColor="#CBD5E1", labelFontSize=11,
                             titleFontSize=11, titleFontWeight=600, labelPadding=6, titlePadding=10)
             .configure_legend(labelColor="#475569", titleColor="#334155", labelFontSize=11,
                               titleFontSize=11, orient="bottom", symbolType="circle")
             .configure_title(color=INK, fontSize=13, fontWeight=700, anchor="start"))
    st.altair_chart(chart, use_container_width=True, theme=None)


def tier_scale():
    return alt.Scale(domain=C.TIER_ORDER, range=[TIER_COLORS[t] for t in C.TIER_ORDER])


def require_data():
    if not artifacts_ready():
        st.error("Pipeline artifacts not found. Run `python run_pipeline.py` from the project root first.")
        st.stop()


def open_device(host):
    st.session_state["device_host"] = host
    st.switch_page(PAGES["device"])
