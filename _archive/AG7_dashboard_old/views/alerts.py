import pandas as pd
import streamlit as st

import common as ui
from orion_ew.common import config as C

ui.require_data()
a = ui.alerts()

ui.page_header("Monitor", "Early-Warning Alerts",
               "Every scored device ranked by predicted device-health risk, with the evidence and the "
               "Knowledge Graph pattern behind each alert.",
               [ui.live_chip(f"Scored {a['scored_at'].iloc[0]:%b %d, %Y}"), f"{len(a):,} devices"])

with st.container(border=True):
    f1, f2, f3, f4 = st.columns([1.2, 1.2, 1.4, 1.2], gap="small")
    tiers = f1.multiselect("Risk tier", C.TIER_ORDER, default=[n for n, _ in C.ALERT_CAPACITY],
                           help=f"High / Elevated = the top {C.ALERT_CAPACITY[0][1]} / {C.ALERT_CAPACITY[-1][1]} "
                                "devices a day with no open or recent ticket (the team's review budget). Known "
                                "problem = open or recent ticket, risk at least the budget edge.")
    statuses = f2.multiselect("Ticket status", list(ui.STATUS_COLORS),
                              help="'No ticket' = true early warnings: nothing has been filed yet.")
    issues = sorted(a["likely_issue"].dropna().unique())
    issue_sel = f3.multiselect("Likely issue", issues)
    query = f4.text_input("Search device", placeholder="hostname contains...")
    g1, g2, g3 = st.columns([1.4, 1.4, 1.6], gap="small")
    makers = ["All"] + sorted(a["manufacturer"].dropna().unique())
    maker = g1.selectbox("Manufacturer", makers)
    models = ["All"] + sorted(a.loc[a["manufacturer"] == maker, "model"].dropna().unique()
                              if maker != "All" else a["model"].dropna().unique())
    model = g2.selectbox("Hardware model", models)
    min_risk = g3.slider("Minimum risk", 0, 100, 0, format="%d%%")

f = a
if tiers:
    f = f[f["tier"].isin(tiers)]
if statuses:
    f = f[f["status"].isin(statuses)]
if issue_sel:
    f = f[f["likely_issue"].isin(issue_sel)]
if query:
    f = f[f["host"].str.contains(query.strip().lower(), regex=False)]
if maker != "All":
    f = f[f["manufacturer"] == maker]
if model != "All":
    f = f[f["model"] == model]
f = f[f["risk_pct"] >= min_risk]

top_issue = f.loc[f["likely_issue"] != "Unknown", "likely_issue"].mode()
ui.kpi_row([
    ("Matching devices", f"{len(f):,}", f"of {len(a):,} scored", ui.BLUE),
    ("High", f"{int((f['tier'] == 'High').sum()):,}", "review today", ui.TIER_COLORS["High"]),
    ("Known problems", f"{int((f['tier'] == C.KNOWN_PROBLEM).sum()):,}", "already ticketed",
     ui.TIER_COLORS[C.KNOWN_PROBLEM]),
    ("Median risk", ui.pct(f["risk"].median() if len(f) else None), "device-health incident", "#14B8A6"),
    ("Most likely issue", top_issue.iat[0] if len(top_issue) else "-", "across the selection", "#8B5CF6"),
])
st.write("")

with st.container(border=True):
    ui.section(f"Alert queue · {len(f):,} devices", "Select a row to open the device's full investigation view.")
    cols = ["rank", "host", "tier", "risk_pct", "status", "likely_issue", "pattern", "pattern_lift", "symptoms",
            "disk_pct_last", "disk_free_last", "mem_util_mean", "crash_count_mean", "uptime_last", "model",
            "likely_fix"]
    view = f[cols].reset_index(drop=True)

    styled = view.style.map(lambda t: f"color: {ui.TIER_COLORS.get(t, ui.SLATE)}; font-weight: 700",
                            subset=["tier"])
    ev = st.dataframe(
        styled, hide_index=True, use_container_width=True, height=560, on_select="rerun",
        selection_mode="single-row", key="alerts_table",
        column_config={
            "rank": st.column_config.NumberColumn("#", width="small"),
            "host": st.column_config.TextColumn("Device", width="medium"),
            "tier": st.column_config.TextColumn("Tier", width="small"),
            "risk_pct": st.column_config.ProgressColumn("Risk", min_value=0, max_value=100, format="%.0f%%"),
            "status": "Ticket status",
            "likely_issue": "Likely issue",
            "pattern": st.column_config.TextColumn("Matched KG pattern", width="large"),
            "pattern_lift": st.column_config.NumberColumn("Pattern lift", format="%.1f×",
                                                          help="How many times more often this pattern led "
                                                               "to a device-health ticket than the baseline."),
            "symptoms": st.column_config.ListColumn("Active symptoms", width="large"),
            "disk_pct_last": st.column_config.NumberColumn("Disk used", format="%.0f%%"),
            "disk_free_last": st.column_config.NumberColumn("Disk free", format="%.0f GB"),
            "mem_util_mean": st.column_config.NumberColumn("Memory", format="%.0f%%"),
            "crash_count_mean": st.column_config.NumberColumn("Crashes/day", format="%.1f"),
            "uptime_last": st.column_config.NumberColumn("Uptime", format="%.0f d"),
            "model": "Hardware model",
            "likely_fix": "Usual fix",
        })
    if ev.selection.rows:
        ui.open_device(view.iloc[ev.selection.rows[0]]["host"])
    _, dl = st.columns([4, 1])
    dl.download_button("Export CSV", view.drop(columns=["symptoms"]).assign(
        symptoms=f["symptoms"].str.join("; ").values).to_csv(index=False).encode(),
        file_name="orion_early_warnings.csv", mime="text/csv", icon=":material/download:",
        use_container_width=True)

ui.callout("<b>How to read this.</b> Risk is the model's probability that the device files a device-health "
           "ticket (disk, crash, slowness, boot or hardware fault). Tiers are set where precision on an "
           "<b>unseen future week</b> reached 80% (Critical), 60% (High) and 40% (Elevated). The pattern and "
           "usual fix come from the Knowledge Graph: what happened to past devices with the same symptoms.")
