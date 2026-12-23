"""Orion Early Warning - engineer dashboard.  Run:  streamlit run app/dashboard/app.py"""

import streamlit as st

st.set_page_config(page_title="Orion Early Warning", page_icon=":material/radar:", layout="wide",
                   initial_sidebar_state="expanded")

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
        ("triage", "views/triage_queue.py", "Triage Queue", ":material/assignment_late:", False),
        ("groups", "views/groups.py", "Duplicate Groups", ":material/stacks:", False),
        ("knowledge", "views/knowledge.py", "Knowledge Graph", ":material/hub:", False),
    ],
    "Govern": [
        ("performance", "views/performance.py", "Model Performance", ":material/insights:", False),
        ("monitoring", "views/monitoring.py", "Monitoring", ":material/monitor_heart:", False),
        ("tuning", "views/tuning.py", "Tuning & Selection", ":material/tune:", False),
        ("feedback", "views/feedback_loop.py", "Feedback & Learning", ":material/model_training:", False),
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

    if ui.artifacts_ready():
        card, a, log = ui.model_card(), ui.alerts(), ui.run_log()
        hw = card["targets"]["hw"]
        st.markdown(f"""
<div class="side-meta">
  <div><span>Data as of</span><b>{a['scored_at'].iloc[0]:%b %d, %Y}</b></div>
  <div><span>Devices scored</span><b>{len(a):,}</b></div>
  <div><span>Model AUC (unseen wk)</span><b>{hw['auc']:.3f}</b></div>
  <div><span>Last pipeline run</span><b>{ui.esc(str(log.get('finished_at', '-'))[:16].replace('T', ' '))}</b></div>
</div>""", unsafe_allow_html=True)
    st.write("")
    if st.button("Reload data", icon=":material/refresh:", use_container_width=True):
        ui.clear_caches()
        st.rerun()

nav.run()
