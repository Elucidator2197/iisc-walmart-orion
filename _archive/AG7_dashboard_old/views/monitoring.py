import json

import altair as alt
import pandas as pd
import streamlit as st

import common as ui
from orion_ew.common import config as C

OUT = C.OUTPUTS / "monitoring"

ui.page_header("Govern", "Monitoring",
               "Is the model still seeing the world it was trained on? Feature and score drift week over week, alert "
               "volume per day, data freshness and calibration on the latest labelled week.",
               ["python3 -m orion_ew.monitoring.monitoring"])

if not (OUT / "summary.json").exists():
    st.info("No monitoring report yet. Run `python3 -m orion_ew.monitoring.monitoring` from the project root.")
    st.stop()

summary = json.loads((OUT / "summary.json").read_text())
daily = pd.read_csv(OUT / "daily_alerts.csv", parse_dates=["date"])
psi = pd.read_csv(OUT / "feature_psi.csv")
score = pd.read_csv(OUT / "score_drift.csv")
fresh = pd.read_csv(OUT / "freshness.csv")
rel = pd.read_csv(OUT / "calibration_reliability.csv")
cal, st_ = summary["calibration"], summary["status"]
color = {"OK": "#14B8A6", "WATCH": ui.TIER_COLORS["High"], "ACT": ui.TIER_COLORS["Critical"]}[st_["overall"]]
last = score.iloc[-1] if len(score) else None
dev_fresh = fresh[fresh["source"].str.startswith("device")]

ui.kpi_row([
    ("Status", st_["overall"], f"report of {ui.esc(summary['latest_day'])}", color),
    ("Score drift (PSI)", f"{last['score_psi']:.3f}" if last is not None else "-",
     ui.esc(last["pair"]) + " · < 0.1 stable" if last is not None else "", ui.BLUE),
    ("Features shifted", f"{int(last['features_shifted'])}" if last is not None else "-",
     f"of {psi['feature'].nunique()} · PSI > 0.25", ui.TIER_COLORS["High"]),
    ("Data freshness", f"{int(dev_fresh['days_behind_telemetry'].max())} days behind",
     f"lowest device count {dev_fresh['last_day_vs_median'].min():.0%} of usual", "#0EA5E9"),
    ("Calibration ECE", f"{cal['ece']:.3f}", f"{ui.esc(cal['week'])} · mean {ui.pct(cal['mean_predicted'], 1)} vs "
                                             f"{ui.pct(cal['observed_rate'], 1)} observed", "#8B5CF6"),
])
st.write("")
ui.callout(f"<b>{st_['overall']}.</b> " + " · ".join(ui.esc(n) for n in st_["notes"]))
st.write("")

c1, c2 = st.columns([1.3, 1], gap="medium")
with c1, st.container(border=True):
    ui.section("Risk needed to enter the alert budget", "Tiers are fixed budgets (top N new warnings a day), so the "
                                                         "counts never change; the risk at the budget edge does. A "
                                                         "rising edge = more devices look risky.")
    names = [n for n, _ in C.ALERT_CAPACITY]
    long = daily.melt("date", [f"edge_{n}" for n in names], "tier", "risk")
    long["tier"] = long["tier"].str.replace("edge_", "")
    ui.show(alt.Chart(long).mark_line(point=True, strokeWidth=2.4).encode(
        x=alt.X("date:T", title=None), y=alt.Y("risk:Q", title="Risk of the last device in", axis=alt.Axis(format="%")),
        color=alt.Color("tier:N", sort=names, scale=alt.Scale(domain=names, range=[ui.TIER_COLORS[n] for n in names]),
                        legend=alt.Legend(orient="top", title=None)),
        tooltip=["date:T", "tier", alt.Tooltip("risk:Q", format=".1%")]), 300)
with c2, st.container(border=True):
    ui.section("New alerts per day", "Devices entering the alert budget that were not in it the day before.")
    ui.show(alt.Chart(daily.dropna(subset=["new_alerts"])).mark_bar(color=ui.BLUE, cornerRadiusEnd=3).encode(
        x=alt.X("date:T", title=None), y=alt.Y("new_alerts:Q", title="New alerts"),
        tooltip=["date:T", "new_alerts:Q"]), 300)

c3, c4 = st.columns([1.3, 1], gap="medium")
with c3, st.container(border=True):
    ui.section("Feature drift by signal", "Highest PSI among each signal's 9 statistics, week over week. "
                                          "Red = shifted (> 0.25), amber = moderate (0.1-0.25).")
    hm = psi.groupby(["pair", "metric"])["psi"].max().reset_index()
    hm["signal"] = hm["metric"].map(lambda m: C.METRIC_LABELS.get(m, (m,))[0])
    base = alt.Chart(hm).encode(x=alt.X("pair:N", title=None, axis=alt.Axis(labelAngle=0)),
                                y=alt.Y("signal:N", title=None, sort=alt.EncodingSortField("psi", order="descending")))
    ui.show(alt.layer(
        base.mark_rect().encode(color=alt.Color("psi:Q", legend=None, scale=alt.Scale(
            domain=[0, 0.1, 0.25, 1], range=["#E2F5F2", "#FDE68A", "#F87171", "#B91C1C"], clamp=True)),
            tooltip=["signal", "pair", alt.Tooltip("psi:Q", format=".3f")]),
        base.mark_text(fontSize=11).encode(text=alt.Text("psi:Q", format=".2f"))), 420)
with c4, st.container(border=True):
    ui.section("Calibration on the latest labelled week", f"{cal['week']}: predicted risk against the observed "
                                                          "device-health rate (quantile bins).")
    diag = alt.Chart(pd.DataFrame({"x": [0, rel["mean_predicted"].max()]})).mark_line(
        color="#94A3B8", strokeDash=[5, 4]).encode(x="x:Q", y="x:Q")
    pts = alt.Chart(rel).mark_line(color="#8B5CF6", point=alt.OverlayMarkDef(filled=True, size=70)).encode(
        x=alt.X("mean_predicted:Q", title="Mean predicted risk", axis=alt.Axis(format="%")),
        y=alt.Y("observed_rate:Q", title="Observed rate", axis=alt.Axis(format="%")),
        tooltip=["count", alt.Tooltip("mean_predicted:Q", format=".1%"), alt.Tooltip("observed_rate:Q", format=".1%")])
    ui.show(alt.layer(diag, pts), 300)
    st.markdown(f'<div class="muted">Brier {cal["brier"]:.4f} · ECE {cal["ece"]:.4f} · MCE {cal["mce"]:.4f} · '
                f'{cal["n"]:,} devices, {cal["positives"]} positives</div>', unsafe_allow_html=True)

with st.container(border=True):
    ui.section("Data freshness", "Last day with data per source and devices reporting on it.")
    st.dataframe(fresh, hide_index=True, use_container_width=True, column_config={
        "median_devices_per_day_14d": st.column_config.NumberColumn("usual devices/day (14d median)", format="%.0f"),
        "last_day_vs_median": st.column_config.NumberColumn("last day vs usual", format="%.2f")})
