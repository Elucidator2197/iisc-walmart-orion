"""Tuning and selection: every setting of a contest with its mean metric, tier and fold count."""

import streamlit as st

import common as ui

ui.page_header("Govern", "Tuning and selection", "The grid of a contest, ranked by the contest's metric (stored rows only).")
contest = st.selectbox("Contest", ui.run_order(), key="tuning_contest")
t, scale = ui.contest_table(contest)
if t.empty:
    ui.not_computed(f"{contest} has no ok rows")
else:
    st.caption(f"scale {scale}; {len(t)} settings")
    cands = st.multiselect("Candidates", sorted(t["candidate"].unique()), default=sorted(t["candidate"].unique())[:5])
    st.dataframe(t[t["candidate"].isin(cands)], use_container_width=True, hide_index=True)
