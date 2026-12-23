import altair as alt
import json
import pandas as pd
import streamlit as st

import common as ui
from orion_ew.common import config as C

ui.require_data()
a, card, tri = ui.alerts(), ui.model_card(), ui.triage()
hw = card["targets"]["hw"]
asof = a["scored_at"].iloc[0]
at_risk = a[a["tier"] != "Normal"]
budget = [n for n, _ in C.ALERT_CAPACITY]
early = a[a["tier"].isin(budget)]
p25 = hw["precision_at_k"].get("25", {})
horizon = int(a["horizon_days"].iloc[0])

ui.page_header("Command Center", "Fleet Early-Warning Overview",
               "Devices likely to raise a device-health incident, predicted from Orion telemetry "
               "trends and learned from SNOW incident history.",
               [ui.live_chip(f"Data as of {asof:%b %d, %Y}"),
                f"Model AUC {hw['auc']:.2f} on unseen week", f"Warns up to {horizon} days ahead"])

bt = hw.get("budget_tiers", {}).get("High", {})
ui.kpi_row([
    ("Devices monitored", f"{len(a):,}", f"with ≥{C.MIN_COVERAGE} days of telemetry", ui.BLUE),
    ("Early warnings", f"{len(early):,}", f"today's budget: top {C.ALERT_CAPACITY[-1][1]} devices with <b>no recent "
                                          "ticket</b>", ui.TIER_COLORS["Critical"]),
    ("High (top 10 a day)", f"{int((a['tier'] == 'High').sum()):,}",
     f"unseen-week precision <b>{ui.pct(bt.get('sample', {}).get('precision'))}</b> in the sample, "
     f"<b>{ui.pct(bt.get('fleet', {}).get('precision'), 1)}</b> fleet-wide", ui.TIER_COLORS["High"]),
    ("Known problems", f"{int((a['tier'] == C.KNOWN_PROBLEM).sum()):,}",
     f"open or recent ticket, risk ≥ budget edge", ui.TIER_COLORS[C.KNOWN_PROBLEM]),
    ("Precision @ top 25", ui.pct(p25.get("precision")),
     f"<b>{p25.get('lift', 0):.1f}×</b> better than random", "#14B8A6"),
    ("Open tickets triaged", f"{len(tri):,}",
     f"<b>{int(tri['misrouted'].sum())}</b> likely misrouted to software", "#8B5CF6"),
])
st.write("")

c1, c2 = st.columns([1.65, 1], gap="medium")
with c1, st.container(border=True):
    ui.section("Where the risk sits", "Flagged devices by tier and ticket status. High / Elevated are today's alert "
               "budget among devices with no recent ticket; Known problem = already ticketed, listed separately.")
    mix = at_risk.groupby(["tier", "status"]).size().reset_index(name="devices")
    mix["order"] = mix["status"].map({s: i for i, s in enumerate(ui.STATUS_COLORS)})
    chart = alt.Chart(mix).mark_bar(cornerRadiusEnd=4, height=26).encode(
        y=alt.Y("tier:N", sort=C.TIER_ORDER[:-1], title=None),
        x=alt.X("devices:Q", title="Devices", stack="zero"),
        color=alt.Color("status:N", title=None, scale=alt.Scale(domain=list(ui.STATUS_COLORS),
                                                               range=list(ui.STATUS_COLORS.values()))),
        order=alt.Order("order:Q", sort="ascending"),
        tooltip=["tier", "status", "devices"])
    ui.show(chart, 210)
with c2, st.container(border=True):
    ui.section("At-risk mix", f"{len(at_risk):,} of {len(a):,} devices ({len(at_risk) / len(a):.1%}) are above Normal.")
    tiers = at_risk["tier"].value_counts().reindex(C.TIER_ORDER[:-1], fill_value=0).reset_index()
    tiers.columns = ["tier", "devices"]
    tiers["share"] = tiers["devices"] / max(tiers["devices"].sum(), 1)
    tiers["order"] = range(len(tiers))
    donut = alt.Chart(tiers).mark_arc(innerRadius=62, outerRadius=96, cornerRadius=3, padAngle=0.015).encode(
        theta="devices:Q",
        color=alt.Color("tier:N", scale=ui.tier_scale(), sort=C.TIER_ORDER[:-1], title=None),
        order=alt.Order("order:Q"),
        tooltip=["tier", "devices", alt.Tooltip("share:Q", format=".1%")])
    center = alt.Chart(pd.DataFrame({"t": [f"{len(at_risk):,}"]})).mark_text(
        fontSize=24, fontWeight=800, color=ui.INK, dy=-6).encode(text="t:N")
    center2 = alt.Chart(pd.DataFrame({"t": ["at risk"]})).mark_text(
        fontSize=11, color=ui.SLATE, dy=14).encode(text="t:N")
    ui.show(alt.layer(donut, center, center2), 210)

c3, c4 = st.columns(2, gap="medium")
with c3, st.container(border=True):
    ui.section("What is likely to break", "Likely issue type for at-risk devices, from Knowledge Graph patterns.")
    iss = at_risk[at_risk["likely_issue"] != "Unknown"]["likely_issue"].value_counts().reset_index()
    iss.columns = ["issue", "devices"]
    ui.show(alt.Chart(iss).mark_bar(cornerRadiusEnd=4, color=ui.BLUE, size=22).encode(
        y=alt.Y("issue:N", sort="-x", title=None), x=alt.X("devices:Q", title="At-risk devices"),
        tooltip=["issue", "devices"]), 240)
with c4, st.container(border=True):
    ui.section("What is driving the risk", "How often each telemetry signal is a top-3 driver for at-risk devices.")
    drv = [d["label"] for s in at_risk["drivers"] for d in json.loads(s)]
    drv = pd.Series(drv).value_counts().head(8).reset_index()
    drv.columns = ["signal", "devices"]
    ui.show(alt.Chart(drv).mark_bar(cornerRadiusEnd=4, color="#0EA5E9", size=18).encode(
        y=alt.Y("signal:N", sort="-x", title=None), x=alt.X("devices:Q", title="At-risk devices"),
        tooltip=["signal", "devices"]), 240)

with st.container(border=True):
    ui.section("Act now: priority early warnings",
               "Highest-risk devices with no recent ticket (today's budget). Select a row to open its Device 360.")
    top = early.head(15)[["host", "tier", "risk_pct", "likely_issue", "pattern", "action", "disk_pct_last",
                          "mem_util_mean", "model"]]
    ev = st.dataframe(
        top, hide_index=True, use_container_width=True, on_select="rerun", selection_mode="single-row",
        key="ov_top", column_config={
            "host": st.column_config.TextColumn("Device", width="medium"),
            "tier": st.column_config.TextColumn("Tier", width="small"),
            "risk_pct": st.column_config.ProgressColumn("Risk", min_value=0, max_value=100, format="%.0f%%"),
            "likely_issue": "Likely issue", "pattern": st.column_config.TextColumn("Matched pattern", width="large"),
            "action": st.column_config.TextColumn("Recommended action", width="large"),
            "disk_pct_last": st.column_config.NumberColumn("Disk used", format="%.0f%%"),
            "mem_util_mean": st.column_config.NumberColumn("Memory", format="%.0f%%"),
            "model": "Hardware model"})
    if ev.selection.rows:
        ui.open_device(top.iloc[ev.selection.rows[0]]["host"])

with st.container(border=True):
    ui.section("Hardware models with the most at-risk devices",
               "Fleet size vs. at-risk share. Models above the line are over-represented.")
    m = a.dropna(subset=["model"]).groupby("model").agg(
        fleet=("host", "count"), at_risk=("tier", lambda t: int((t != "Normal").sum())))
    m = m[m["fleet"] >= 30]
    m["share"] = m["at_risk"] / m["fleet"]
    m = m.sort_values("at_risk", ascending=False).head(12).reset_index()
    base_share = len(at_risk) / len(a)
    bars = alt.Chart(m).mark_bar(cornerRadiusEnd=4, color="#8B5CF6").encode(
        x=alt.X("model:N", sort="-y", title=None, axis=alt.Axis(labelAngle=-30, labelLimit=160)),
        y=alt.Y("share:Q", title="Share of model at risk", axis=alt.Axis(format="%")),
        tooltip=["model", "fleet", "at_risk", alt.Tooltip("share:Q", format=".1%")])
    rule = alt.Chart(pd.DataFrame({"y": [base_share]})).mark_rule(color=ui.TIER_COLORS["Critical"],
                                                                   strokeDash=[5, 4]).encode(y="y:Q")
    ui.show(alt.layer(bars, rule), 280)
