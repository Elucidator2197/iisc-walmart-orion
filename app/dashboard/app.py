"""Orion Early Warning - engineer dashboard.  Run:  streamlit run app/dashboard/app.py  (add --server.headless true on a server).

Reads results/ and models/ through ew.serving; a view whose data does not exist yet says 'not computed yet'. Nothing is computed or written here."""

import streamlit as st

st.set_page_config(page_title="Orion Early Warning", page_icon=":material/radar:", layout="wide", initial_sidebar_state="expanded")

import sys  # noqa: E402
from pathlib import Path  # noqa: E402

sys.path.insert(0, str(Path(__file__).resolve().parent))   # views and app import the sibling common.py

import common as ui  # noqa: E402

SECTIONS = {
    "Monitor": [
        ("overview", "views/overview.py", "Command Center", ":material/space_dashboard:", True),
        ("alerts", "views/alerts.py", "Early-Warning Alerts", ":material/notifications_active:", False),
        ("device", "views/device.py", "Device 360", ":material/devices:", False),
    ],
    "Investigate": [
        ("triage", "views/triage_queue.py", "Ticket Side", ":material/assignment_late:", False),
        ("groups", "views/groups.py", "Duplicate Groups", ":material/stacks:", False),
        ("knowledge", "views/knowledge.py", "Knowledge Graph", ":material/hub:", False),
    ],
    "Govern": [
        ("performance", "views/performance.py", "Model Performance", ":material/insights:", False),
        ("monitoring", "views/monitoring.py", "Run Monitor", ":material/monitor_heart:", False),
        ("tuning", "views/tuning.py", "Tuning & Selection", ":material/tune:", False),
    ],
}

for items in SECTIONS.values():
    for key, path, title, icon, default in items:
        ui.PAGES[key] = st.Page(path, title=title, icon=icon, default=default, url_path=key)

nav = st.navigation(list(ui.PAGES.values()), position="hidden")
ui.inject_css()

with st.sidebar:
    st.markdown("""
<div class="brand"><div class="brand-mark">O</div>
  <div><div class="brand-name">Orion Early Warning</div>
  <div class="brand-tag">Device-health incident prediction</div></div></div>""", unsafe_allow_html=True)
    for section, items in SECTIONS.items():
        st.markdown(f'<div class="nav-section">{section}</div>', unsafe_allow_html=True)
        for key, _, title, icon, _ in items:
            st.page_link(ui.PAGES[key], label=title, icon=icon)
    st.markdown(f'<div class="side-meta"><div><span>Served variant</span><b>{ui.served_variant()}</b></div></div>', unsafe_allow_html=True)
    st.write("")
    if st.button("Reload data", icon=":material/refresh:", use_container_width=True):
        ui.clear_caches()
        st.rerun()

nav.run()
