import json

import altair as alt
import pandas as pd
import streamlit as st

import common as ui
from orion_ew.common import config as C
from orion_ew.serving import feedback as FB
from orion_ew.explain import memory as MEM

MEM_CAUSES = MEM.DEVICE_SCOPE | {"Access / account fix", "User guidance / no fault", "Known problem / workaround"}

ui.require_data()
a = ui.alerts()
pop = ui.population()

hosts = a["host"].tolist()
default = st.session_state.get("device_host", hosts[0])
idx = hosts.index(default) if default in hosts else 0
lookup = a.set_index("host")

ui.page_header("Monitor", "Device 360",
               "Full investigation of one device: why it was flagged, what usually happens next, and how "
               "past look-alike devices were fixed.")

sel_col, _ = st.columns([1.3, 2])
host = sel_col.selectbox(
    "Device", hosts, index=idx, key="device_select",
    format_func=lambda h: f"{h}  ·  {lookup.at[h, 'tier']}  ·  {lookup.at[h, 'risk'] * 100:.0f}%")
st.session_state["device_host"] = host
r = lookup.loc[host]
tier = r["tier"]

hero, gauge_col = st.columns([2.6, 1], gap="medium")
with hero:
    hw = " · ".join(str(x) for x in (r["manufacturer"], r["model"], r["operating_system"], r["chassis_type"])
                    if pd.notna(x) and str(x).strip())
    last = "-" if pd.isna(r["last_ticket"]) else f"{pd.Timestamp(r['last_ticket']):%b %d}"
    ticket = r["open_ticket"] if pd.notna(r["open_ticket"]) else r["status"]
    st.markdown(f"""
<div class="hero">
  <div style="display:flex;justify-content:space-between;align-items:flex-start;gap:1rem">
    <div><div class="hero-host">{ui.esc(host)}</div><div class="hero-meta">{ui.esc(hw or 'Hardware details unavailable')}</div></div>
    <div>{ui.badge(tier, f"{tier} risk")}</div>
  </div>
  <div class="hero-grid">
    <div><div class="hero-k">Fleet rank</div><div class="hero-v">#{int(r['rank']):,} of {len(a):,}</div></div>
    <div><div class="hero-k">Ticket status</div><div class="hero-v">{ui.esc(ticket)}</div></div>
    <div><div class="hero-k">Last ticket</div><div class="hero-v">{last}</div></div>
    <div><div class="hero-k">Telemetry window</div><div class="hero-v">{int(r['coverage_days'])} days</div></div>
    <div><div class="hero-k">Likely issue</div><div class="hero-v">{ui.esc(r['likely_issue'])}</div></div>
    <div><div class="hero-k">Pattern</div><div class="hero-v">{ui.esc(r['pattern'] if pd.notna(r['pattern']) else 'none')}</div></div>
    <div><div class="hero-k">Any-ticket risk</div><div class="hero-v">{r['risk_any'] * 100:.0f}%</div></div>
    <div><div class="hero-k">Warning horizon</div><div class="hero-v">up to {int(r['horizon_days'])} days</div></div>
  </div>
</div>""", unsafe_allow_html=True)
with gauge_col:
    st.markdown(ui.gauge(r["risk"], tier, foot=f"{ui.badge(tier)} &nbsp;as of {r['scored_at']:%b %d}"),
                unsafe_allow_html=True)

st.write("")
st.markdown(f'<div class="action">Recommended action &nbsp;→&nbsp; {ui.esc(r["action"])}</div>',
            unsafe_allow_html=True)
if r["in_training"] and r["status"] != "No ticket":
    st.caption("This device's past ticket was part of model training, so its score is in-sample. "
               "The forward-looking value is on devices with no ticket yet.")
st.write("")

t_why, t_rc, t_trend, t_similar, t_hist, t_fb = st.tabs(
    ["Why it was flagged", "Root cause", "Telemetry trends", "Similar symptom cases",
     "Ticket history", "Engineer feedback"])

drivers = json.loads(r["drivers"])
shap = pd.read_parquet(C.SHAP_ALERTS) if C.SHAP_ALERTS.exists() else pd.DataFrame(columns=["host"])
shap = shap[shap["host"] == host]
with t_why:
    left, right = st.columns([1.15, 1], gap="large")
    with left:
        if len(shap):
            s = shap.iloc[0]
            phi = s.drop(["host", "background_risk"]).astype(float).sort_values(ascending=False)
            pos = phi[phi > 0].head(5)
            ui.section("Why the model scored it high", f"Shapley contributions: how much each signal adds to this "
                       f"device's risk compared with a typical healthy device ({s['background_risk']:.0%}).")
            mx = pos.max() if len(pos) else 1
            st.markdown("".join(
                f'<div class="driver"><div><div class="driver-name">{ui.esc(C.METRIC_LABELS.get(k, (k,))[0])}</div>'
                f'<div class="driver-note">+{v * 100:.1f} points of risk</div></div><div class="bar"><span '
                f'style="width:{100 * v / mx:.0f}%;background:{ui.BLUE}"></span></div></div>'
                for k, v in pos.items()), unsafe_allow_html=True)
            st.write("")
        ui.section("Unusual readings", "Signals pushing this device furthest outside the healthy fleet's "
                                       "normal range, weighted by how much the model relies on them.")
        if not drivers:
            st.markdown('<span class="muted">No signal is outside the normal range.</span>', unsafe_allow_html=True)
        mx = max([d["score"] for d in drivers] or [1])
        rows = []
        for d in drivers:
            unit = d["unit"]
            trend = f"{d['slope']:+.2f} {unit}/day" if d["kind"] == "trend" else ""
            note = (f"now {d['value']:.1f}{' ' + unit if unit else ''} · healthy fleet "
                    f"{d['normal_low']:.0f}-{d['normal_high']:.0f}" + (f" · trend {trend}" if trend else ""))
            w = 100 * d["score"] / mx
            color = ui.TIER_COLORS["Critical"] if w > 66 else ui.TIER_COLORS["High"] if w > 33 else ui.TIER_COLORS["Elevated"]
            rows.append(f'<div class="driver"><div><div class="driver-name">{ui.esc(d["label"])}'
                        f'{" (trend)" if d["kind"] == "trend" else ""}</div><div class="driver-note">{ui.esc(note)}'
                        f'</div></div><div class="bar"><span style="width:{w:.0f}%;background:{color}"></span></div></div>')
        st.markdown("".join(rows), unsafe_allow_html=True)
        st.write("")
        ui.section("Active symptoms", f"Named states the Knowledge Graph detected in the scoring window (last "
                                      f"{C.WINDOW_DAYS} days of telemetry).")
        st.markdown(ui.pills(r["symptoms"]), unsafe_allow_html=True)
    with right:
        ui.section("Knowledge Graph context", "What happened to past devices with the same symptoms. Context, not "
                                              "evidence: only patterns that held on an unseen week are shown, and "
                                              "even those lift the ticket rate only modestly.")
        if pd.notna(r["pattern"]):
            st.markdown(f"""
<div class="insight"><div class="insight-k">Matched pattern</div><div class="insight-v">{ui.esc(r['pattern'])}</div>
<div class="insight-s">Seen on <b>{int(r['pattern_support']):,}</b> devices. <b>{r['pattern_rate'] * 100:.0f}%</b> went on to
file a device-health ticket, <b>{r['pattern_lift']:.1f}×</b> the fleet baseline.</div></div>""", unsafe_allow_html=True)
        else:
            st.markdown('<div class="insight"><div class="insight-k">Matched pattern</div><div class="insight-v">'
                        'No replicating pattern</div><div class="insight-s">The risk comes from the model\'s combined '
                        'view of many weak signals rather than a single known pattern.</div></div>',
                        unsafe_allow_html=True)
        st.markdown(f"""
<div class="insight"><div class="insight-k">Likely issue</div><div class="insight-v">{ui.esc(r['likely_issue'])}</div>
<div class="insight-s">Telemetry can only recognise disk problems; other issue types are told apart reliably only
once a ticket is written (see the triage queue).</div></div>""", unsafe_allow_html=True)

with t_rc:
    ui.section("Likely root cause", "Not shown for alerts.")
    st.markdown('<div class="insight"><div class="insight-s">Root causes guessed from telemetry alone matched a '
                'simple baseline on unseen data (no better than "the most common cause"), so no cause is '
                'suggested before a ticket exists. Once the user files a ticket, the triage queue suggests a '
                'root cause and similar past incidents from the ticket text.</div></div>', unsafe_allow_html=True)

with t_trend:
    tel = ui.device_telemetry(host)
    ranked = [d["metric"] for d in drivers]
    default_m = list(dict.fromkeys(ranked + ["disk_pct", "mem_util", "crash_count", "perf_score"]))[:4]
    chosen = st.multiselect("Signals", C.METRICS, default=default_m,
                            format_func=lambda m: C.METRIC_LABELS[m][0])
    end = pd.Timestamp(r["window_end"])
    start = end - pd.Timedelta(days=C.LOOKBACK - C.GAP)
    cols = st.columns(2, gap="medium")
    for i, m in enumerate(chosen):
        label, unit = C.METRIC_LABELS[m]
        d = tel[["date", m]].dropna().rename(columns={m: "value"})
        p10, p50, p90 = pop["metric_daily_quantiles"][m]
        with cols[i % 2], st.container(border=True):
            ui.section(label + (f" ({unit})" if unit else ""), f"Healthy-fleet range {p10:.0f}-{p90:.0f} · "
                                                                f"median {p50:.0f}")
            if d.empty:
                st.markdown('<span class="muted">No data reported.</span>', unsafe_allow_html=True)
                continue
            d["low"], d["high"], d["mid"] = p10, p90, p50
            x = alt.X("date:T", title=None, axis=alt.Axis(format="%b %d", tickCount=6))
            band = alt.Chart(d).mark_area(color="#22C55E", opacity=0.10).encode(x=x, y="low:Q", y2="high:Q")
            mid = alt.Chart(d).mark_line(color="#16A34A", strokeDash=[4, 4], strokeWidth=1).encode(x=x, y="mid:Q")
            win = alt.Chart(pd.DataFrame({"s": [start], "e": [end]})).mark_rect(
                color=ui.BLUE, opacity=0.05).encode(x="s:T", x2="e:T")
            color = ui.TIER_COLORS.get(tier, ui.BLUE)
            line = alt.Chart(d).mark_line(color=color, strokeWidth=2.4,
                                          point=alt.OverlayMarkDef(size=26, filled=True, color=color)).encode(
                x=x, y=alt.Y("value:Q", title=None, scale=alt.Scale(zero=False)),
                tooltip=[alt.Tooltip("date:T", format="%b %d"), alt.Tooltip("value:Q", format=",.1f")])
            ui.show(alt.layer(win, band, mid, line), 200)
    st.caption("Green band = healthy fleet's normal range (10th-90th percentile). Shaded blue = the scoring window.")

with t_similar:
    ui.section("Look-alike devices from history",
               "Past device-health tickets whose pre-incident symptoms best match this device, from the graph.")
    sims = ui.explainer().similar_cases(r["symptom_ids"], k=8)
    if sims:
        st.dataframe(pd.DataFrame(sims)[["incident", "date", "title", "issue_type", "resolution", "similarity",
                                          "host"]],
                     hide_index=True, use_container_width=True, column_config={
                         "incident": "Incident", "date": "Opened", "title": st.column_config.TextColumn(
                             "Ticket", width="large"), "issue_type": "Issue type", "resolution": "How it was fixed",
                         "similarity": st.column_config.ProgressColumn("Symptom match", min_value=0, max_value=1,
                                                                       format="%.2f"), "host": "Device"})
    else:
        st.markdown('<span class="muted">No historical case shares these symptoms.</span>', unsafe_allow_html=True)

with t_hist:
    hist = ui.device_incidents(host)
    ui.section("Ticket history", f"{len(hist)} ticket(s) for this device in the SNOW data window.")
    if len(hist):
        st.dataframe(hist[["number", "opened_at", "state", "priority", "category", "short_description",
                           "issue_type", "resolution"]], hide_index=True, use_container_width=True,
                     column_config={"number": "Incident", "opened_at": st.column_config.DatetimeColumn(
                         "Opened", format="MMM DD, HH:mm"), "short_description": st.column_config.TextColumn(
                         "Ticket", width="large"), "issue_type": "Issue type", "resolution": "Resolution"})

with t_fb:
    ui.section("Was this alert right?", "Your verdict is used to retrain the model and re-weight Knowledge "
                                        "Graph patterns on the next pipeline run.")
    with st.form(f"fb_{host}", clear_on_submit=True, border=False):
        verdict = st.radio("Verdict", FB.VERDICTS, horizontal=True)
        causes = ["(not confirmed)"] + sorted(MEM_CAUSES)
        confirmed = st.selectbox("Confirmed root cause (added to the root-cause memory)", causes,
                                 help="What actually fixed it. Confirmed issues with a root cause become new past "
                                      "incidents the memory can refer to next time.")
        note = st.text_area("Notes (optional)", placeholder="What did you find and what fixed it?", max_chars=500)
        if st.form_submit_button("Submit feedback", type="primary", icon=":material/send:"):
            FB.record(host, verdict, note, r.to_dict(),
                      root_cause=None if confirmed == "(not confirmed)" else confirmed)
            st.toast(f"Feedback saved for {host}", icon=":material/check_circle:")
    past = FB.load()
    past = past[past["host"] == host]
    if len(past):
        st.dataframe(past[["ts", "verdict", "note", "tier", "risk"]].sort_values("ts", ascending=False),
                     hide_index=True, use_container_width=True,
                     column_config={"ts": st.column_config.DatetimeColumn("When", format="MMM DD, HH:mm"),
                                    "risk": st.column_config.NumberColumn("Risk at the time", format="%.2f")})
