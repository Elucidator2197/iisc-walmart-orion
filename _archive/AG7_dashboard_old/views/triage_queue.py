import altair as alt
import pandas as pd
import streamlit as st

import common as ui
from orion_ew.ticketside import triage as T

ui.require_data()
q, card = ui.triage(), ui.model_card()
fz = T.load_fusion(card)

ui.page_header("Investigate", "Triage Queue",
               "Open tickets ranked by fused risk of a device-health root cause: what the ticket says "
               "(Signal A) combined with what the device's telemetry shows.",
               [f"Fusion: {fz['name']}", "Tuned" if fz.get("tuned") else "Untuned rule"])

ui.kpi_row([
    ("Open tickets", f"{len(q):,}", "Assigned · In progress · Pending", ui.BLUE),
    ("With device telemetry", f"{int(q['has_telemetry'].sum()):,}", "both signals available", "#14B8A6"),
    ("High fused risk", f"{int((q['fused_risk'] >= 0.7).sum()):,}", "fused risk ≥ 70%", ui.TIER_COLORS["High"]),
    ("Likely misrouted", f"{int(q['misrouted'].sum()):,}", "filed as software, signals say hardware",
     ui.TIER_COLORS["Critical"]),
])
st.write("")

with st.container(border=True):
    f1, f2, f3, f4 = st.columns([1.2, 1.6, 1.4, 1], gap="small")
    sig = f1.selectbox("Signals", ["All", "Text + telemetry", "Text only"])
    cats = f2.multiselect("Filed category", sorted(q["category"].dropna().unique()))
    group = f3.text_input("Assignment group", placeholder="contains...")
    min_r = f4.slider("Min fused risk", 0, 100, 50, format="%d%%")
    only_mis = st.toggle("Only likely-misrouted tickets", value=False)

f = q
if sig != "All":
    f = f[f["signals"] == sig]
if cats:
    f = f[f["category"].isin(cats)]
if group:
    f = f[f["assignment_group"].fillna("").str.lower().str.contains(group.strip().lower(), regex=False)]
if only_mis:
    f = f[f["misrouted"]]
f = f[f["fused_risk_pct"] >= min_r]

left, right = st.columns([1.05, 1.6], gap="medium")
with left, st.container(border=True):
    ui.section("Text vs. telemetry", "Tickets with device telemetry. Top-right = both signals point to hardware.")
    sc = q[q["has_telemetry"]].copy()
    sc["flag"] = sc["misrouted"].map({True: "Likely misrouted", False: "Other"})
    pts = alt.Chart(sc).mark_circle(opacity=0.75, stroke="white", strokeWidth=0.6).encode(
        x=alt.X("text_hw:Q", title="Ticket text → P(hardware)", scale=alt.Scale(domain=[0, 1]),
                axis=alt.Axis(format="%")),
        y=alt.Y("telemetry_risk:Q", title="Telemetry risk", scale=alt.Scale(domain=[0, 1]), axis=alt.Axis(format="%")),
        size=alt.Size("fused_risk:Q", legend=None, scale=alt.Scale(range=[20, 220])),
        color=alt.Color("flag:N", title=None, scale=alt.Scale(domain=["Likely misrouted", "Other"],
                                                              range=[ui.TIER_COLORS["Critical"], "#93C5FD"])),
        tooltip=["number", "host", "category", "short_description",
                 alt.Tooltip("text_hw:Q", format=".0%"), alt.Tooltip("telemetry_risk:Q", format=".0%"),
                 alt.Tooltip("fused_risk:Q", format=".0%")])
    rules = alt.Chart(pd.DataFrame({"v": [0.5]})).mark_rule(color="#CBD5E1", strokeDash=[4, 4])
    ui.show(alt.layer(rules.encode(x="v:Q"), rules.encode(y="v:Q"), pts), 330)
with right, st.container(border=True):
    ui.section("Fused risk by filed category", "Mean fused risk and volume of open tickets per category.")
    by = f.groupby("category").agg(tickets=("number", "count"), risk=("fused_risk", "mean")).reset_index()
    by = by.sort_values("tickets", ascending=False).head(10)
    ui.show(alt.Chart(by).mark_bar(cornerRadiusEnd=4).encode(
        y=alt.Y("category:N", sort="-x", title=None), x=alt.X("tickets:Q", title="Open tickets"),
        color=alt.Color("risk:Q", title="Mean fused risk", scale=alt.Scale(scheme="orangered"),
                        legend=alt.Legend(format="%", orient="bottom")),
        tooltip=["category", "tickets", alt.Tooltip("risk:Q", format=".0%")]), 330)

with st.container(border=True):
    ui.section(f"Queue · {len(f):,} tickets", "Select a ticket to see its likely root cause and the past incidents "
                                              "to refer to.")
    cols = ["number", "opened_at", "age_days", "state", "priority", "category", "short_description", "root_cause",
            "root_cause_conf_pct", "text_hw_pct", "telemetry_risk_pct", "fused_risk_pct", "misrouted",
            "dup_group_size", "signals", "host"]
    view = f.assign(root_cause_conf_pct=f["root_cause_conf"] * 100)[cols].head(2000).reset_index(drop=True)
    ev = st.dataframe(view, hide_index=True, use_container_width=True, height=520, on_select="rerun",
                      selection_mode="single-row", key="triage_table", column_config={
                          "number": "Incident",
                          "opened_at": st.column_config.DatetimeColumn("Opened", format="MMM DD"),
                          "age_days": st.column_config.NumberColumn("Age", format="%d d"),
                          "short_description": st.column_config.TextColumn("Ticket", width="large"),
                          "root_cause": st.column_config.TextColumn("Likely root cause", width="medium"),
                          "root_cause_conf_pct": st.column_config.ProgressColumn("Confidence", min_value=0,
                                                                                 max_value=100, format="%.0f%%"),
                          "text_hw_pct": st.column_config.ProgressColumn("Text", min_value=0, max_value=100,
                                                                         format="%.0f%%"),
                          "telemetry_risk_pct": st.column_config.ProgressColumn("Telemetry", min_value=0,
                                                                                max_value=100, format="%.0f%%"),
                          "fused_risk_pct": st.column_config.ProgressColumn("Fused risk", min_value=0,
                                                                            max_value=100, format="%.0f%%"),
                          "misrouted": st.column_config.CheckboxColumn("Misrouted?"),
                          "dup_group_size": st.column_config.NumberColumn(
                              "Group", format="%d", help="Part of a group of N open near-duplicate tickets "
                                                         "(similar text, same team and CI class, within 3 days)"),
                          "host": "Device"})

if ev.selection.rows:
    sel = f.iloc[ev.selection.rows[0]]
    study = ui.tuning("7_root_cause")
    note = ("Ticket text + telemetry" if sel["has_telemetry"] else "Ticket text only (device not monitored)")
    if study:
        b = study["boards"]["B"][0]
        note += (f". On unseen tickets the right cause was the top answer {b['test_acc1']:.0%} of the time and in the "
                 f"top 3 {b['test_acc3']:.0%} of the time.")
    with st.container(border=True):
        ui.section(f"{sel['number']} · root cause", sel["short_description"])
        if sel["dup_group_size"] > 1:
            others = q[(q["dup_group"] == sel["dup_group"]) & (q["number"] != sel["number"])]
            ui.callout(f"<b>Part of a group of {int(sel['dup_group_size'])} open tickets</b> (similar text, same "
                       "team and CI class, opened within 3 days): "
                       + ", ".join(ui.esc(n) for n in others["number"].head(10))
                       + (" ..." if len(others) > 10 else "") + ". See <b>Duplicate Groups</b>.")
        l, r = st.columns([1, 1.25], gap="large")
        with l:
            ui.causes_panel(sel["root_cause_top3"], note)
            if sel["host"] in set(ui.alerts()["host"]):
                st.write("")
                if st.button(f"Open Device 360 for {sel['host']}", icon=":material/devices:"):
                    ui.open_device(sel["host"])
        with r:
            ui.references_panel(sel["references"])

basis = (f"selected from 16 fusion methods by 25-fold device-grouped cross-validation (CV AUC "
         f"{fz['cv_auc']:.3f} vs {fz['previous_cv_auc']:.3f} for the previous AUC-proportional rule) - see "
         "<b>Tuning & Selection</b> for the full comparison" if fz.get("tuned") else
         "the architecture plan's AUC-proportional rule (not yet tuned - run <code>python run_tuning.py</code>)")
ui.callout(f"<b>Method.</b> Fused risk = {ui.esc(fz['description'])}, {basis}. Tickets without telemetry fall "
           "back to text only. A ticket is flagged <b>misrouted</b> when it was filed under a non-hardware "
           "category but text ≥ 60% and telemetry ≥ 50% both point to a device-health cause.")
