"""Orion Early Warning dashboard: local, view only, four pages. Start it from the project folder with

    streamlit run src/ew/dashboard/app.py

It reads results/dashboard (the cache), reports/ and results/runs/index.csv. It writes nothing, starts no job and has no button that acts on a PC or a ticket. Shows validation weeks only (W32-W36 lists, W22-W36 fleet tables).
"""

from __future__ import annotations

import sys
from pathlib import Path

sys.path.insert(0, str(Path(__file__).resolve().parents[2]))          # src/, so that `ew` imports when Streamlit runs this file as a script

import streamlit as st

st.set_page_config(page_title="Orion Early Warning", page_icon="🛰", layout="wide", initial_sidebar_state="collapsed")

from ew.dashboard import data as D                                      # noqa: E402
from ew.dashboard import ui                                             # noqa: E402
from ew.dashboard.views import fleet, pc, saturday, works               # noqa: E402

PAGES = [{"key": "saturday", "title": "This Saturday"}, {"key": "pc", "title": "One PC"}, {"key": "fleet", "title": "Fleet health"}, {"key": "works", "title": "How well it works"}]


def main() -> None:
    st.markdown(ui.CSS, unsafe_allow_html=True)
    top = st.empty()                                                    # the bar is filled last, so its links carry the Saturday picked on the page
    qp = st.query_params
    page = qp.get("page", "saturday")
    if page not in {p["key"] for p in PAGES}:
        page = "saturday"
    addr = str(st.get_option("server.address") or "")
    if addr not in ("localhost", "127.0.0.1", "::1"):
        st.markdown('<div class="note"><b>This server is not bound to localhost.</b> Start it from the project folder (where .streamlit/config.toml sets the address) or add --server.address localhost; the dashboard must stay on this Mac.</div>', unsafe_allow_html=True)
    keep = ""
    if page in ("saturday", "pc") and not D.cache_ready():
        st.markdown(ui.card("The dashboard cache is not built yet", '<div>Run <span class="mono">python -m ew.dashboard.build_cache</span> from the project folder (light, a few seconds), then reload this page.</div>'), unsafe_allow_html=True)
    else:
        view = {"saturday": saturday, "pc": pc, "fleet": fleet, "works": works}[page]
        keep = view.render(qp) or ""
    top.markdown(ui.navbar(page, PAGES, {"sat": keep}), unsafe_allow_html=True)


main()
