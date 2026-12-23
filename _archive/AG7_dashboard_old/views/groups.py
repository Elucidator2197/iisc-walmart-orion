import json

import streamlit as st

import common as ui
from orion_ew.common import config as C

ui.require_data()
q = ui.triage()
choice = C.EVAL / "b5_threshold.json"
thr = json.loads(choice.read_text())["threshold"] if choice.exists() else None

ui.page_header("Investigate", "Duplicate Groups",
               "Open tickets that look like the same problem: similar text, same assignment group, same CI class, "
               "opened within 3 days of each other. Triage one ticket per group instead of each one.",
               [f"Similarity threshold {thr}" if thr else "Default threshold", "Templated tickets excluded"])

g = q[q["dup_group_size"] > 1]
groups = (g.groupby("dup_group")
          .agg(tickets=("number", "count"), team=("assignment_group", "first"), category=("category", "first"),
               first_opened=("opened_at", "min"), last_opened=("opened_at", "max"),
               max_risk=("fused_risk_pct", "max"), example=("short_description", "first"))
          .reset_index().sort_values(["tickets", "max_risk"], ascending=False).reset_index(drop=True))

ui.kpi_row([
    ("Open tickets", f"{len(q):,}", "in the triage queue", ui.BLUE),
    ("In a group", f"{len(g):,}", f"{len(g) / max(len(q), 1):.0%} of open tickets", "#14B8A6"),
    ("Groups", f"{len(groups):,}", "2 or more open tickets", ui.TIER_COLORS["High"]),
    ("Triage steps saved", f"{int((groups['tickets'] - 1).sum()):,}", "tickets that join an existing group",
     ui.TIER_COLORS["Elevated"]),
])
st.write("")

with st.container(border=True):
    team = st.text_input("Assignment group", placeholder="contains...")
    view = groups
    if team:
        view = view[view["team"].fillna("").str.lower().str.contains(team.strip().lower(), regex=False)]
    ui.section(f"Groups · {len(view):,}", "Select a group to list its tickets.")
    ev = st.dataframe(view, hide_index=True, use_container_width=True, height=420, on_select="rerun",
                      selection_mode="single-row", key="groups_table", column_config={
                          "dup_group": "First ticket", "tickets": st.column_config.NumberColumn("Tickets"),
                          "team": "Assignment group", "category": "Category",
                          "first_opened": st.column_config.DatetimeColumn("First opened", format="MMM DD HH:mm"),
                          "last_opened": st.column_config.DatetimeColumn("Last opened", format="MMM DD HH:mm"),
                          "max_risk": st.column_config.ProgressColumn("Max fused risk", min_value=0, max_value=100,
                                                                      format="%.0f%%"),
                          "example": st.column_config.TextColumn("Example ticket", width="large")})

if ev.selection.rows:
    gid = view.iloc[ev.selection.rows[0]]["dup_group"]
    members = q[q["dup_group"] == gid].sort_values("opened_at")
    with st.container(border=True):
        ui.section(f"Group {gid} · {len(members)} open tickets", members["assignment_group"].iloc[0] or "")
        st.dataframe(members[["number", "opened_at", "state", "priority", "host", "short_description",
                              "fused_risk_pct"]], hide_index=True, use_container_width=True, column_config={
            "number": "Incident", "opened_at": st.column_config.DatetimeColumn("Opened", format="MMM DD HH:mm"),
            "short_description": st.column_config.TextColumn("Ticket", width="large"),
            "fused_risk_pct": st.column_config.ProgressColumn("Fused risk", min_value=0, max_value=100,
                                                              format="%.0f%%"), "host": "Device"})

ui.callout("<b>Method.</b> A ticket joins the earliest similar open ticket (cosine similarity of MiniLM text "
           "embeddings at or above the threshold chosen on W35-W36) with the same assignment group and CI class, "
           "opened within the previous 3 days. Titles repeated more than 20 times a day (monitoring / bulk "
           "tickets) are left out. Evaluation: <code>outputs/thesis/results/grouping_duplicates.md</code>.")
