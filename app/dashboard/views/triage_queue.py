"""Ticket side: the label and fix classifiers, the issue-type head and similar-ticket retrieval (winners and tables from results/)."""

import streamlit as st

import common as ui

ui.page_header("Investigate", "Ticket side", "Second opinion on the keyword rules, the likely fix, the issue type and similar past tickets.")
for contest, title in (("label_classifier", "Label classifier"), ("fix_classifier", "Fix classifier"), ("issue_type", "Issue-type head"), ("retrieval", "Similar-ticket retrieval")):
    ui.section(title)
    w = ui.winner(contest)
    if not w:
        ui.not_computed(f"{contest} has no winner yet")
        continue
    st.caption(f"scale {w['_scale']}" + (" (smoke: never reported)" if w["_scale"] != "full" else ""))
    t, scale = ui.contest_table(contest)
    if len(t):
        st.dataframe(t.head(15), use_container_width=True, hide_index=True)
